#!/usr/bin/env python3
"""Provisionnement des identités des agents Multica : Authentik, Vault, environnement (HOM-846, ADR-0171).

Sous-commandes :

  rights            [--only NOM ...]   # tous : contrôle en lecture seule des droits de l'acteur courant
  accounts          [--dry-run] [--only NOM ...] [--exclude NOM ...]   # Tech Lead ou humain : comptes Authentik + App Password (clé jamais lue)
  onboard           [--dry-run] --only NOM   # Tech Lead ou humain : ajout d'un agent en une passe (accounts, puis vault-identities, puis rappels)
  vault-identities  [--dry-run] [--only NOM ...] [--exclude NOM ...]   # Tech Lead ou humain : entité, alias, groupe
  provision         [--dry-run] [--only NOM ...] [--exclude NOM ...]   # humain : comptes, App Password, environnement
  setup             [--dry-run]        # humain : une seule fois, groupe, provider, application (provider dédié)

Qui peut lancer quoi : `accounts` et `vault-identities` peuvent être lancés par un Tech Lead (agent ou
humain) qui a les droits ; chacun contrôle ses droits AVANT toute écriture et, s'il en manque, s'arrête
sans rien écrire et liste la demande à adresser à l'humain (ajout au groupe de provisionnement, à détacher
ensuite par l'humain, les groupes n'étant pas supprimés). `provision` et `setup` restent humains :
l'environnement d'un agent (dont l'App Password) n'est jamais écrit par un agent (HTTP 403).
Chaque commande d'écriture se termine par un rappel : configurer l'environnement de l'agent et renseigner
l'App Password à la main.

Pour chaque agent lu par `multica agent list` :
  1. compte de service Authentik `agent-<prénom sans accent>` (nom affiché = nom de l'agent,
     chemin `goauthentik.io/service-accounts/agents`) ;
  2. ajout au groupe `gaston-agents` (créé s'il manque) ;
  3. app password avec date d'expiration ;
  4. dépôt de VAULT_ADDR, AGENT_OIDC_TOKEN_URL, AGENT_OIDC_CLIENT_ID, AGENT_OIDC_USERNAME et
     AGENT_OIDC_APP_PASSWORD dans l'environnement de l'agent (`multica agent env set`).

Environnement : AUTHENTIK_URL (https) ; AUTHENTIK_API_TOKEN pour `setup` et `provision`
(`provision` exige un jeton de superutilisateur) ; AUTHENTIK_PROVISION_TOKEN pour `accounts`, sans
repli sur AUTHENTIK_API_TOKEN. Un jeton n'est jamais passé en argument.

Aucun mot de passe ni jeton n'est affiché, journalisé, passé en argument ou écrit sur disque :
l'app password va de la réponse d'Authentik à l'entrée standard de `multica agent env set`.

Python >= 3.9, bibliothèque standard. Code retour : 0 ; 1 si un agent est en échec ou demande une
action ; 2 si le script ne peut pas démarrer (configuration, API injoignable).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

DEFAULT_PATH = "goauthentik.io/service-accounts/agents"
DEFAULT_GROUP = "gaston-agents"
DEFAULT_PROVIDER = "vault"
DEFAULT_FLOW = "default-provider-authorization-implicit-consent"
DEFAULT_SIGNING_KEY = "authentik Self-signed Certificate"
DEFAULT_EXPIRES_DAYS = 180
USER_TYPE = "service_account"
TOKEN_EXPIRING_ATTR = "goauthentik.io/user/token-expires"  # nosec - nom d'attribut, pas un secret
MASK = "****"

KEY_VAULT_ADDR = "VAULT_ADDR"
KEY_TOKEN_URL = "AGENT_OIDC_TOKEN_URL"
KEY_CLIENT_ID = "AGENT_OIDC_CLIENT_ID"
KEY_USERNAME = "AGENT_OIDC_USERNAME"
KEY_APP_PASSWORD = "AGENT_OIDC_APP_PASSWORD"  # nosec - nom de variable, pas un secret
# Le montage JWT (agent-jwt) et le rôle ne sont pas dans l'environnement : valeurs par défaut de la skill.
ENV_KEYS = (KEY_VAULT_ADDR, KEY_TOKEN_URL, KEY_CLIENT_ID, KEY_USERNAME, KEY_APP_PASSWORD)

DEFAULT_AUTH_MOUNT = "agent-jwt"
DEFAULT_RIGHTS_GROUP = "gaston-agent-manager"


class Fatal(Exception):
    """Le script ne peut pas continuer (code retour 2)."""


class ApiError(Exception):
    """Erreur d'API. Le message ne contient jamais le corps de la réponse (il peut porter un secret)."""

    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


def say(msg: str = "") -> None:
    print(msg, flush=True)


# --------------------------------------------------------------------------------------
# Noms
# --------------------------------------------------------------------------------------

def fold(text: str) -> str:
    """Minuscules sans accents."""
    nfkd = unicodedata.normalize("NFKD", text)
    return "".join(c for c in nfkd if not unicodedata.combining(c)).casefold().strip()


def derive_slug(name: str) -> str:
    """`Stuart - Tech Lead Homelab` -> stuart ; `Spécialiste Kestra` -> kestra.

    Avec un séparateur « - » (ou « – »), le premier mot de la partie gauche ; sinon le dernier mot.
    """
    parts = re.split(r"\s+[-–—]\s+", name.strip(), maxsplit=1)
    words = parts[0].split()
    word = words[0] if len(parts) > 1 else (words[-1] if words else "")
    slug = re.sub(r"[^a-z0-9]+", "-", fold(word)).strip("-")
    if not slug:
        raise Fatal(f"impossible de dériver un nom de compte de « {name} » : utiliser --name-map")
    return slug


def parse_name_map(items: list[str]) -> dict[str, str]:
    out: dict[str, str] = {}
    for item in items or []:
        if "=" not in item:
            raise Fatal(f"--name-map attend NOM=slug, reçu : {item!r}")
        key, slug = item.rsplit("=", 1)
        slug = slug.strip()
        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", slug):
            raise Fatal(f"slug invalide dans --name-map : {slug!r} (a-z, 0-9, tirets)")
        out[fold(key)] = slug
    return out


class Agent:
    def __init__(self, ident: str, name: str, slug: str):
        self.id = ident
        self.name = name
        self.slug = slug

    @property
    def username(self) -> str:
        return f"agent-{self.slug}"


def build_agents(rows: list[dict], name_map: dict[str, str]) -> list[Agent]:
    agents: list[Agent] = []
    for row in rows:
        if row.get("archived_at"):
            continue
        name = (row.get("name") or "").strip()
        ident = row.get("id") or ""
        if not name or not ident:
            continue
        slug = name_map.get(fold(name)) or name_map.get(ident) or derive_slug(name)
        agents.append(Agent(ident, name, slug))
    seen: dict[str, Agent] = {}
    for agent in agents:
        if agent.slug in seen:
            raise Fatal(f"« {agent.name} » et « {seen[agent.slug].name} » donnent le même compte "
                        f"agent-{agent.slug} : utiliser --name-map")
        seen[agent.slug] = agent
    return agents


def matches(agent: Agent, token: str) -> bool:
    t = fold(token)
    full = fold(agent.name)
    return t in (agent.id.casefold(), agent.slug, f"agent-{agent.slug}", full) or full.startswith(t + " ")


def select_agents(agents: list[Agent], only: list[str], exclude: list[str]) -> list[Agent]:
    for token in only:
        if not any(matches(a, token) for a in agents):
            raise Fatal(f"--only {token!r} ne correspond à aucun agent")
    chosen = [a for a in agents if not only or any(matches(a, t) for t in only)]
    return [a for a in chosen if not any(matches(a, t) for t in exclude)]


# --------------------------------------------------------------------------------------
# API Authentik
# --------------------------------------------------------------------------------------

class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):  # le jeton ne suit jamais une redirection
        return None


def http_transport(base: str, token: str, prefix: str = "api/v3", header: str = "Authorization",
                   scheme: str = "Bearer "):
    opener = urllib.request.build_opener(_NoRedirect)

    def call(method: str, path: str, params: dict | None, body: dict | None):
        url = f"{base.rstrip('/')}/{prefix}/{path}"
        if params:
            url += "?" + urllib.parse.urlencode(params)
        headers = {header: f"{scheme}{token}", "Accept": "application/json"}
        data = None
        if body is not None:
            data = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(url, data=data, method=method, headers=headers)
        try:
            with opener.open(req, timeout=30) as resp:
                status, raw = resp.status, resp.read()
        except urllib.error.HTTPError as err:
            status, raw = err.code, err.read()
        except (urllib.error.URLError, OSError) as err:
            raise ApiError(f"{method} {path} : réseau ({type(err).__name__})") from None
        try:
            parsed = json.loads(raw) if raw else None
        except ValueError:
            parsed = None
        return status, parsed

    return call


class Authentik:
    """Client minimal. En --dry-run, toute écriture lève une erreur (filet de sécurité)."""

    def __init__(self, transport, dry_run: bool = False, allowed_writes: set | None = None):  # {(méthode, motif de chemin), ...}
        self._t = transport
        self.dry_run = dry_run
        self.allowed_writes = allowed_writes  # None : toutes ; sinon {(méthode, chemin), ...}

    def _call(self, method: str, path: str, params=None, body=None):
        if method != "GET" and self.dry_run:
            raise RuntimeError(f"écriture {method} {path} refusée en --dry-run")
        if method != "GET" and self.allowed_writes is not None and not any(
                m == method and re.fullmatch(pattern, path) for m, pattern in self.allowed_writes):
            raise RuntimeError(f"écriture {method} {path} non autorisée dans ce mode")
        status, data = self._t(method, path, params, body)
        if status == 404 and method == "GET":
            return None
        if status >= 400:
            detail = ""
            if isinstance(data, dict):
                fields = sorted(k for k in data if isinstance(k, str))
                if fields:
                    detail = " (champs : " + ", ".join(fields[:6]) + ")"
            raise ApiError(f"{method} {path} : HTTP {status}{detail}", status)
        return data

    def get(self, path: str, **params):
        return self._call("GET", path, params or None)

    def list(self, path: str, **params) -> list:
        out: list = []
        page = 1
        while True:
            data = self._call("GET", path, {**params, "page_size": 100, "page": page})
            if data is None:
                raise ApiError(f"GET {path} : HTTP 404", 404)
            out.extend(data.get("results", []))
            nxt = (data.get("pagination") or {}).get("next") or 0
            if not nxt or nxt == page:
                return out
            page = nxt

    def post(self, path: str, body: dict):
        return self._call("POST", path, None, body)

    def patch(self, path: str, body: dict):
        return self._call("PATCH", path, None, body)

    def delete(self, path: str):
        return self._call("DELETE", path)

    # -- lectures ciblées -------------------------------------------------------------
    def find_group(self, name: str):
        found = [g for g in self.list("core/groups/", name=name) if g.get("name") == name]
        return found[0] if found else None

    def find_user(self, username: str):
        found = [u for u in self.list("core/users/", username=username) if u.get("username") == username]
        return found[0] if found else None

    def app_passwords(self, username: str) -> list:
        return [t for t in self.list("core/tokens/", user__username=username, intent="app_password")
                if (t.get("user_obj") or {}).get("username", username) == username]


# --------------------------------------------------------------------------------------
# CLI Multica
# --------------------------------------------------------------------------------------

class Multica:
    def __init__(self, cli: str, secrets: list | None = None):
        self.cli = cli
        self.secrets = secrets if secrets is not None else []

    def _run(self, args: list[str], stdin: str | None = None) -> str:
        try:
            proc = subprocess.run([self.cli, *args], input=stdin, capture_output=True, text=True, timeout=120)
        except (OSError, subprocess.SubprocessError) as err:
            raise ApiError(f"multica {' '.join(args[:2])} : {type(err).__name__}") from None
        if proc.returncode != 0:
            err = redact(proc.stderr.strip().splitlines()[0] if proc.stderr.strip() else "", self.secrets)
            raise ApiError(f"multica {' '.join(args[:2])} : code {proc.returncode} {err[:200]}".rstrip())
        return proc.stdout

    def list_agents(self) -> list[dict]:
        data = json.loads(self._run(["agent", "list", "--output", "json"]))
        if not isinstance(data, list):
            raise ApiError("multica agent list : réponse inattendue")
        return data

    def get_env(self, agent_id: str) -> dict:
        """Environnement de l'agent, valeurs masquées (`****`). Jamais --show-values."""
        data = json.loads(self._run(["agent", "env", "get", agent_id, "--output", "json"]) or "{}")
        if isinstance(data, dict) and isinstance(data.get("custom_env"), dict):
            data = data["custom_env"]
        if data is None:
            data = {}
        if not isinstance(data, dict):
            raise ApiError("multica agent env get : réponse inattendue")
        return data

    def set_env(self, agent_id: str, env: dict) -> None:
        """Remplace tout l'environnement : `env` reprend les valeurs masquées existantes."""
        self._run(["agent", "env", "set", agent_id, "--custom-env-stdin", "--output", "json"],
                  stdin=json.dumps(env))


def redact(text: str, secrets: list) -> str:
    for s in secrets:
        if s:
            text = text.replace(s, MASK)
    return text


# --------------------------------------------------------------------------------------
# setup (une seule fois)
# --------------------------------------------------------------------------------------

def ensure_group(ak: Authentik, name: str, dry: bool):
    """Retourne (pk | None, action)."""
    group = ak.find_group(name)
    if group:
        return group["pk"], "présent"
    if dry:
        return None, "à créer"
    created = ak.post("core/groups/", {"name": name})
    return created["pk"], "créé"


def run_setup(ak: Authentik, cfg) -> int:
    dry = cfg.dry_run
    say(f"== setup{' (dry-run)' if dry else ''} : groupe, provider OAuth2, application ==")
    group_pk, g_state = ensure_group(ak, cfg.group, dry)
    say(f"groupe {cfg.group} : {g_state}")

    provider = next((p for p in ak.list("providers/oauth2/", name=cfg.provider_name)
                     if p.get("name") == cfg.provider_name), None)
    scope = next((m for m in ak.list("propertymappings/provider/scope/", scope_name="profile")
                  if m.get("scope_name") == "profile"), None)
    if provider:
        problems = []
        if provider.get("client_type") != "confidential":
            problems.append("client_type n'est pas « confidential »")
        if not provider.get("signing_key"):
            problems.append("aucune clé de signature")
        if provider.get("include_claims_in_id_token") is not True:
            problems.append("« Include claims in id_token » désactivé")
        if scope and scope["pk"] not in (provider.get("property_mappings") or []):
            problems.append("scope « profile » non sélectionné")
        say(f"provider {cfg.provider_name} : présent, non modifié"
            + (" ; À CORRIGER à la main : " + "; ".join(problems) if problems else ""))
        client_id = provider.get("client_id")
        provider_pk = provider["pk"]
    else:
        if scope is None:
            raise Fatal("scope mapping « profile » introuvable dans Authentik")
        key = next((k for k in ak.list("crypto/certificatekeypairs/", name=cfg.signing_key, has_key="true")
                    if k.get("name") == cfg.signing_key), None)
        if key is None:
            raise Fatal(f"clé de signature « {cfg.signing_key} » introuvable (--signing-key)")
        flow = ak.get(f"flows/instances/{cfg.authorization_flow}/")
        if flow is None:
            raise Fatal(f"flux d'autorisation « {cfg.authorization_flow} » introuvable (--authorization-flow)")
        body = {
            "name": cfg.provider_name,
            "authorization_flow": flow["pk"],
            "client_type": "confidential",
            "grant_types": ["client_credentials"],
            "signing_key": key["pk"],
            "include_claims_in_id_token": True,
            "property_mappings": [scope["pk"]],
            "redirect_uris": [],
        }
        if dry:
            say(f"provider {cfg.provider_name} : à créer (confidentiel, clé « {cfg.signing_key} », scope profile)")
            client_id, provider_pk = None, None
        else:
            created = ak.post("providers/oauth2/", body)
            client_id, provider_pk = created.get("client_id"), created["pk"]
            say(f"provider {cfg.provider_name} : créé")

    app = ak.get(f"core/applications/{cfg.provider_name}/")
    if app:
        say(f"application {cfg.provider_name} : présente, non modifiée")
        app_pk = app["pk"]
    elif dry or provider_pk is None:
        say(f"application {cfg.provider_name} : à créer")
        app_pk = None
    else:
        app_pk = ak.post("core/applications/", {"name": cfg.provider_name, "slug": cfg.provider_name,
                                               "provider": provider_pk})["pk"]
        say(f"application {cfg.provider_name} : créée")

    bound = False
    if app_pk and group_pk:
        bound = any((b.get("group") == group_pk) for b in ak.list("policies/bindings/", target=app_pk))
    if bound:
        say(f"liaison groupe {cfg.group} -> application : présente")
    elif dry or not (app_pk and group_pk):
        say(f"liaison groupe {cfg.group} -> application : à créer")
    else:
        ak.post("policies/bindings/", {"target": app_pk, "group": group_pk, "order": 0, "enabled": True,
                                      "negate": False, "timeout": 30})
        say(f"liaison groupe {cfg.group} -> application : créée")

    base = cfg.authentik_url.rstrip("/")
    say("")
    say("Valeurs non secrètes à reporter côté Vault (voir le mode d'emploi) :")
    say(f"  client_id        : {client_id or '<connu après création>'}")
    say(f"  URL de jeton     : {cfg.token_url or base + '/application/o/token/'}")
    say(f"  issuer / discovery : {base}/application/o/{cfg.provider_name}/")
    return 0


# --------------------------------------------------------------------------------------
# accounts : comptes seulement (add_user, view_user, view_group)
# --------------------------------------------------------------------------------------

# Création d'un compte de service avec son App Password (la réponse porte la clé : elle est écartée sans
# être lue), ajout au groupe, nom et chemin. Rien d'autre.
ACCOUNTS_WRITES = {
    ("POST", r"core/users/service_account/"),
    ("POST", r"core/groups/[^/]+/add_user/"),
    ("PATCH", r"core/users/\d+/"),
}


def run_accounts(ak: Authentik, mc: Multica, cfg, reminder: bool = True) -> int:
    """Crée les comptes `agent-<nom>` et leur App Password (clé jamais lue). Ni environnement d'agent, ni groupe créé."""
    dry = cfg.dry_run
    agents = select_agents(build_agents(mc.list_agents(), parse_name_map(cfg.name_map)), cfg.only, cfg.exclude)
    if not agents:
        raise Fatal("aucun agent à traiter")
    group = ak.find_group(cfg.group)
    if group is None:
        raise Fatal(f"groupe « {cfg.group} » introuvable : il doit exister (il n'est pas créé par `accounts`)")
    if group.get("is_superuser"):
        raise Fatal(f"le groupe « {cfg.group} » donne le statut de superutilisateur : arrêt")
    say(f"== accounts{' (dry-run)' if dry else ''} : {len(agents)} agent(s) ; groupe {cfg.group} présent ==")
    failed = 0
    for agent in agents:
        status, notes = "ok", []
        try:
            user = ak.find_user(agent.username)
            if user is None:
                if dry:
                    notes.append(f"créerait le compte (chemin {cfg.path}, groupe {cfg.group}) et son App Password "
                                 f"(expire dans {cfg.expires_days} jours)")
                else:
                    created = ak.post("core/users/service_account/", {
                        "name": agent.username, "create_group": False, "expiring": True,
                        "expires": expiry_iso(cfg.expires_days)}) or {}
                    pk = created.get("user_pk")
                    created = None  # la clé de l'App Password n'est ni lue ni conservée
                    if not isinstance(pk, int):
                        raise ApiError(f"création de {agent.username} : réponse sans identifiant d'utilisateur")
                    notes.append(f"compte créé, App Password créé (expire dans {cfg.expires_days} jours ; "
                                 "clé ni lue ni affichée)")
                    ak.post(f"core/groups/{group['pk']}/add_user/", {"pk": pk})
                    ak.patch(f"core/users/{pk}/", {"path": cfg.path, "name": agent.name})
                    notes.append(f"groupe {cfg.group}, chemin et nom renseignés")
            else:
                status = "skip"
                drift = []
                if user.get("type") != USER_TYPE:
                    drift.append(f"type {user.get('type')}")
                if user.get("path") != cfg.path:
                    drift.append(f"chemin {user.get('path')!r}")
                if group["pk"] not in (user.get("groups") or []):
                    drift.append(f"hors du groupe {cfg.group}")
                notes.append("compte présent, non modifié ; App Password non créé (à créer à la main s'il n'existe pas)")
                if drift:
                    status = "attention"
                    notes.append("à corriger à la main : " + ", ".join(drift))
        except ApiError as err:
            status = "échec"
            notes.append(str(err))
        failed += status in ("échec", "attention")
        say(f"[{status}] {agent.name} -> {agent.username}")
        for n in notes:
            say(f"    {n}")
    say("")
    say(f"Bilan : {failed} à revoir.")
    if reminder:
        final_reminder(agents, cfg)
    return 1 if failed else 0


# --------------------------------------------------------------------------------------
# Vault : identités des agents (entité, alias, groupe) — Tech Lead ou humain
# --------------------------------------------------------------------------------------

def vault_transport(base: str, token: str):
    return http_transport(base, token, prefix="v1", header="X-Vault-Token", scheme="")


class Vault:
    """Client Vault minimal. Écritures limitées à l'entité, l'alias et la liste des membres du groupe."""

    READ_ONLY_POSTS = {"sys/capabilities-self", "auth/approle/login", "auth/token/revoke-self"}

    def __init__(self, transport, group: str = DEFAULT_GROUP, dry_run: bool = False):
        self._t = transport
        self.group_name = group
        self.dry_run = dry_run
        self.allowed_writes = {("POST", "identity/entity"), ("POST", "identity/entity-alias"),
                               ("POST", f"identity/group/name/{group}")}

    def _call(self, method: str, path: str, body=None):
        if method != "GET" and path not in self.READ_ONLY_POSTS:
            if self.dry_run:
                raise RuntimeError(f"écriture {method} {path} refusée en --dry-run")
            if (method, path) not in self.allowed_writes:
                raise RuntimeError(f"écriture {method} {path} non autorisée dans ce mode")
        status, data = self._t(method, path, None, body)
        if status == 404 and method == "GET":
            return None
        if status >= 400:
            raise ApiError(f"vault {method} {path} : HTTP {status}", status)
        return data

    def lookup_self(self) -> dict:
        return (self._call("GET", "auth/token/lookup-self") or {}).get("data") or {}

    def capabilities(self, paths: list[str]) -> dict:
        data = self._call("POST", "sys/capabilities-self", {"paths": paths}) or {}
        data = data.get("data", data)
        return {p: list(data.get(p) or []) for p in paths}

    def entity(self, name: str):
        return (self._call("GET", f"identity/entity/name/{name}") or {}).get("data") or None

    def entity_by_id(self, ident: str):
        return (self._call("GET", f"identity/entity/id/{ident}") or {}).get("data") or None

    def group(self, name: str):
        return (self._call("GET", f"identity/group/name/{name}") or {}).get("data") or None

    def accessor(self, mount: str):
        try:
            return ((self._call("GET", f"sys/auth/{mount}") or {}).get("data") or {}).get("accessor")
        except ApiError:
            return None

    def create_entity(self, name: str) -> str:
        return ((self._call("POST", "identity/entity", {"name": name}) or {}).get("data") or {}).get("id") or ""

    def create_alias(self, name: str, entity_id: str, accessor: str) -> None:
        self._call("POST", "identity/entity-alias",
                   {"name": name, "canonical_id": entity_id, "mount_accessor": accessor})

    def set_members(self, members: list[str]) -> None:
        self._call("POST", f"identity/group/name/{self.group_name}", {"member_entity_ids": sorted(set(members))})


def vault_connect(cfg, factory=None):
    """Retourne (Vault, revoke). Jeton : VAULT_TOKEN, sinon AppRole d'écriture (VAULT_WRITE_APPROLE_*).
    Aucun identifiant n'est passé en argument ni affiché."""
    if not cfg.vault_addr:
        raise Fatal("VAULT_ADDR manquant (variable d'environnement ou --vault-addr)")
    if not cfg.vault_addr.startswith("https://"):
        raise Fatal("VAULT_ADDR doit commencer par https://")
    make = factory or vault_transport
    token = os.environ.get("VAULT_TOKEN", "")
    revoke = False
    if not token:
        role = os.environ.get("VAULT_WRITE_APPROLE_ROLE_ID", "")
        secret = os.environ.get("VAULT_WRITE_APPROLE_SECRET_ID", "")
        if not (role and secret):
            raise Fatal("identifiants Vault absents : définir VAULT_TOKEN, ou VAULT_WRITE_APPROLE_ROLE_ID et "
                        "VAULT_WRITE_APPROLE_SECRET_ID")
        boot = Vault(make(cfg.vault_addr, ""), cfg.group)
        data = boot._call("POST", "auth/approle/login", {"role_id": role, "secret_id": secret}) or {}
        token = (data.get("auth") or {}).get("client_token") or ""
        if not token:
            raise Fatal("connexion AppRole à Vault refusée")
        revoke = True
    vault = Vault(make(cfg.vault_addr, token), cfg.group, cfg.dry_run)
    return vault, revoke


def vault_revoke(vault: Vault) -> None:
    try:
        vault._call("POST", "auth/token/revoke-self")
    except (ApiError, RuntimeError):
        pass


def _has(caps: list[str], any_of: set) -> bool:
    return "root" in caps or bool(set(caps) & any_of)


def check_vault_rights(vault: Vault, cfg, agents: list[Agent]) -> list[str]:
    """Droits de l'acteur courant sur Vault : lecture seule (sys/capabilities-self). Liste des manques."""
    checks: dict[str, set] = {
        "identity/entity": {"create", "update"},
        "identity/entity-alias": {"create", "update"},
        f"identity/group/name/{cfg.group}": {"read"},
    }
    write_group = f"identity/group/name/{cfg.group}"
    for a in agents:
        checks[f"identity/entity/name/{a.username}"] = {"read"}
    paths = list(checks) + [write_group]
    caps = vault.capabilities(paths)
    missing = []
    for path, any_of in checks.items():
        if not _has(caps.get(path, []), any_of):
            missing.append(f"Vault : droit {'/'.join(sorted(any_of))} manquant sur {path}")
    if not _has(caps.get(write_group, []), {"update"}):
        missing.append(f"Vault : droit update manquant sur {write_group} (ajout au groupe)")
    if not cfg.auth_accessor and not vault.accessor(cfg.auth_mount):
        missing.append(f"Vault : accessor du montage « {cfg.auth_mount} » illisible (droit read sur "
                       f"sys/auth/{cfg.auth_mount}) : fournir --auth-accessor")
    return missing


def check_multica_env_right(mc: "Multica", agents: list[Agent]) -> list[str]:
    """Écrire l'environnement d'un agent est réservé à son propriétaire humain ou à un administrateur."""
    try:
        mc.get_env(agents[0].id)
    except ApiError as err:
        if "403" in str(err):
            return ["Multica : lecture/écriture de l'environnement des agents refusée (HTTP 403) : réservée au "
                    "propriétaire de l'agent ou à un administrateur du workspace ; jamais possible pour un agent"]
        return [f"Multica : environnement de {agents[0].name} illisible ({err})"]
    return []


def identify_actor(vault: "Vault", cfg) -> tuple[str, "bool | None"]:
    """Nom de l'entité de l'acteur et son appartenance au groupe de provisionnement (None : inconnu)."""
    try:
        me = vault.lookup_self()
    except ApiError:
        return "", None
    ent = None
    if me.get("entity_id"):
        try:
            ent = vault.entity_by_id(me["entity_id"])
        except ApiError:
            ent = None
    try:
        grp = vault.group(cfg.rights_group)
    except ApiError:
        grp = None
    member = None
    if grp and ent:
        member = grp.get("id") in (ent.get("group_ids") or []) or ent.get("id") in (grp.get("member_entity_ids") or [])
    return (ent or {}).get("name", ""), member


def request_rights(missing: list[str], cfg, actor: str = "", agents: list[Agent] | None = None,
                   member: "bool | None" = None) -> None:
    who = f" ({actor})" if actor else ""
    say("")
    say(f"Droits manquants pour l'acteur courant{who} — aucune écriture n'a été faite :")
    for m in missing:
        say(f"  - {m}")
    say("")
    say("Demande à adresser à l'humain :")
    if member:
        say(f"  1. L'acteur est DÉJÀ membre de « {cfg.rights_group} » : c'est la policy du groupe qui ne couvre pas ces droits.")
        say("     L'humain ajoute à cette policy les droits manquants ci-dessus (pour l'accessor, lecture seule et non secrète :")
        say(f'     path "sys/auth/{cfg.auth_mount}" {{ capabilities = ["read"] }}), ou fournit --auth-accessor <accessor>.')
    else:
        say(f"  1. Ajouter l'entité Vault de l'acteur au groupe « {cfg.rights_group} » (policy identity_policies),")
        say("     ou lui accorder directement les droits ci-dessus.")
    say("  2. Dans Authentik (rôle de provisionnement) : add_user et add_token (globaux) ; view_group et "
        f"add_user_to_group sur le groupe « {cfg.group} » ; view_user et change_user sur les comptes créés.")
    say("  3. Après l'opération, l'humain détache l'acteur de ces groupes. Les groupes ne sont pas supprimés.")
    say("  4. Pour l'environnement des agents et l'App Password : étape humaine uniquement (voir le rappel ci-dessous).")
    if agents:
        final_reminder(agents, cfg)


def final_reminder(agents: list[Agent], cfg, client_id: str = "") -> None:
    """Rappel affiché en fin de commande : l'App Password est renseigné à la main par l'humain."""
    cid = client_id or cfg.client_id or "<Client ID du provider de l'application vault>"
    say("")
    say("== RAPPEL — à faire par l'humain pour chaque agent ==")
    say("1. App Password : pour un compte créé par ce script, il existe déjà dans Authentik (Directory > Tokens and")
    say("   App passwords, identifiant service-account-agent-<nom>-password) ; il n'a été ni lu ni affiché : le copier")
    say("   depuis Authentik. Pour un compte qui existait déjà, le créer (Intent « App password », utilisateur")
    say("   agent-<nom>, expiration).")
    say("2. Renseigner MANUELLEMENT cet App Password dans l'environnement de l'agent (Multica), clé")
    say(f"   {KEY_APP_PASSWORD} : un agent ne peut pas écrire cet environnement ; jamais dans une issue, un")
    say("   commentaire ni un fichier.")
    say("3. Configurer aussi, dans l'environnement de chaque agent, les valeurs non secrètes :")
    say(f"     {KEY_VAULT_ADDR}={cfg.vault_addr or '<adresse de Vault>'}")
    say(f"     {KEY_TOKEN_URL}={cfg.token_url}")
    say(f"     {KEY_CLIENT_ID}={cid}")
    say(f"     {KEY_USERNAME}=<agent-nom>   ({', '.join(a.username for a in agents)})")
    say("   `multica agent env set` REMPLACE tout l'environnement : relire d'abord avec `multica agent env get`")
    say("   (valeurs masquées, conservées) et ajouter ces clés. Ne jamais utiliser --show-values.")
    say("4. Le secret de l'agent est créé à la main dans Vault : agents_secrets/<workflow>/agent-<nom>.")
    say(f"   Le montage Vault ({cfg.auth_mount}) et le rôle ne se configurent pas dans l'agent : ils sont portés par la skill.")
    say("5. Ces variables sont OBLIGATOIRES pour que l'agent lise ses secrets : si l'une manque, la lecture s'arrête")
    say("   et demande à l'humain (halt-and-ask), sans repli sur une autre identité.")
    say(f"6. Détacher l'acteur de « {cfg.rights_group} » et de son rôle de provisionnement Authentik.")


def warn_if_still_member(vault: Vault, cfg) -> None:
    """Rappelle de détacher les droits si l'acteur est encore membre du groupe de provisionnement."""
    actor, member = identify_actor(vault, cfg)
    if member:
        say("")
        say(f"ATTENTION : l'acteur ({actor}) est encore membre de « {cfg.rights_group} » : "
            "demander à l'humain de le détacher.")


def run_vault_identities(vault: Vault, mc: "Multica", cfg, reminder: bool = True) -> int:
    """Pour chaque agent : entité `agent-<nom>`, alias sur le montage JWT, appartenance au groupe.
    Création seule : rien d'existant n'est modifié ni supprimé."""
    dry = cfg.dry_run
    agents = select_agents(build_agents(mc.list_agents(), parse_name_map(cfg.name_map)), cfg.only, cfg.exclude)
    if not agents:
        raise Fatal("aucun agent à traiter")
    actor, member = identify_actor(vault, cfg)
    missing = check_vault_rights(vault, cfg, agents)
    if missing:
        request_rights(missing, cfg, actor, agents, member)
        return 1
    group = vault.group(cfg.group)
    if group is None:
        raise Fatal(f"groupe Vault « {cfg.group} » introuvable : il doit exister (il n'est pas créé ici)")
    accessor = cfg.auth_accessor or vault.accessor(cfg.auth_mount)
    members = list(group.get("member_entity_ids") or [])
    policies = ", ".join(group.get("policies") or []) or "aucune"
    say(f"Policies portées par le groupe {cfg.group}, reçues par chaque membre : {policies}")
    say(f"== vault-identities{' (dry-run)' if dry else ''} : {len(agents)} agent(s) ; "
        f"montage {cfg.auth_mount} ({accessor}) ; groupe {cfg.group} ==")
    failed = 0
    new_members: list[str] = []
    linked: list[tuple] = []
    for agent in agents:
        status, notes = "ok", []
        try:
            ent = vault.entity(agent.username)
            ent_id = (ent or {}).get("id", "")
            if ent is None:
                if dry:
                    notes.append("créerait l'entité")
                else:
                    ent_id = vault.create_entity(agent.username)
                    if not ent_id:
                        raise ApiError(f"entité {agent.username} : identifiant non renvoyé")
                    notes.append("entité créée")
            else:
                notes.append("entité présente, non modifiée")
            aliases = (ent or {}).get("aliases") or []
            if any(a.get("mount_accessor") == accessor for a in aliases):
                notes.append("alias présent sur le montage, non modifié")
            elif dry or not ent_id:
                notes.append(f"créerait l'alias {agent.username} sur {cfg.auth_mount}")
            else:
                vault.create_alias(agent.username, ent_id, accessor)
                notes.append(f"alias {agent.username} créé sur {cfg.auth_mount}")
            if ent_id and ent_id in members:
                notes.append(f"déjà membre de {cfg.group}")
            elif dry or not ent_id:
                notes.append(f"ajouterait l'entité à {cfg.group}")
            else:
                new_members.append(ent_id)
            if ent_id:
                linked.append((agent, ent_id))
        except ApiError as err:
            status = "échec"
            notes.append(str(err))
        failed += status == "échec"
        say(f"[{status}] {agent.name} -> {agent.username}")
        for n in notes:
            say(f"    {n}")
    if new_members and not dry:
        try:
            vault.set_members(members + new_members)
            after = set((vault.group(cfg.group) or {}).get("member_entity_ids") or [])
            lost = [m for m in members if m not in after]
            absent = [m for m in new_members if m not in after]
            if lost or absent:
                raise ApiError(f"vérification du groupe échouée ({len(lost)} perdu(s), {len(absent)} absent(s))")
            say(f"groupe {cfg.group} : {len(new_members)} membre(s) ajouté(s), {len(members)} conservé(s)")
        except ApiError as err:
            failed += 1
            say(f"[échec] groupe {cfg.group} : {err}")
    if linked and not dry:
        # Contrôle du lien côté entité : l'entité doit porter le groupe dans ses group_ids.
        say("")
        say(f"Lien au groupe {cfg.group} (relu sur chaque entité) :")
        gid = group.get("id")
        for agent, _ in linked:
            try:
                ent = vault.entity(agent.username)
            except ApiError as err:
                ent, gid_ok = None, False
                say(f"[échec] {agent.username} : entité illisible ({err})")
                failed += 1
                continue
            gid_ok = bool(ent) and gid in (ent.get("group_ids") or [])
            say(f"[{'ok' if gid_ok else 'échec'}] {agent.username} -> groupe {cfg.group} : "
                f"{'lié' if gid_ok else 'LIEN ABSENT, à corriger'}")
            failed += not gid_ok
    say("")
    say(f"Bilan : {failed} à revoir.")
    if reminder:
        final_reminder(agents, cfg)
        warn_if_still_member(vault, cfg)
    return 1 if failed else 0


def run_onboard(ak: Authentik, vault: Vault, mc: "Multica", cfg) -> int:
    """Ajout d'un agent, en une passe : 1. compte Authentik, 2. identités Vault, 3. rappels et étapes manuelles.
    Tous les droits sont contrôlés AVANT la première écriture. Au premier échec, arrêt (halt-and-ask) :
    les étapes suivantes ne sont pas lancées."""
    agents = select_agents(build_agents(mc.list_agents(), parse_name_map(cfg.name_map)), cfg.only, cfg.exclude)
    if not agents:
        raise Fatal("aucun agent à traiter")
    say(f"== onboard{' (dry-run)' if cfg.dry_run else ''} : {', '.join(a.username for a in agents)} ==")
    missing = check_vault_rights(vault, cfg, agents)
    if missing:
        actor, member = identify_actor(vault, cfg)
        request_rights(missing, cfg, actor, agents, member)
        return 1
    say("Droits Vault contrôlés : présents. Étape 1/3 : comptes Authentik.")
    if run_accounts(ak, mc, cfg, reminder=False) != 0:
        say("")
        say("ARRÊT : l'étape Authentik demande une décision humaine ; les identités Vault ne sont pas créées.")
        return 1
    say("")
    say("Étape 2/3 : identités Vault.")
    if run_vault_identities(vault, mc, cfg, reminder=False) != 0:
        say("")
        say("ARRÊT : l'étape Vault demande une décision humaine ; le rappel ci-dessous reste à faire.")
        final_reminder(agents, cfg)
        return 1
    say("")
    say("Étape 3/3 : rappels de sécurité et étapes manuelles.")
    final_reminder(agents, cfg)
    warn_if_still_member(vault, cfg)
    return 0


def run_rights(ak: "Authentik | None", vault: "Vault | None", mc: "Multica", cfg) -> int:
    """Contrôle seul, sans écriture : ce que l'acteur courant peut faire."""
    agents = select_agents(build_agents(mc.list_agents(), parse_name_map(cfg.name_map)), cfg.only, cfg.exclude)
    if not agents:
        raise Fatal("aucun agent à traiter")
    missing: list[str] = []
    say("== rights : contrôle en lecture seule ==")
    if ak is not None:
        me = (ak.get("core/users/me/") or {}).get("user") or {}
        say(f"Authentik : jeton valide pour {me.get('username', '?')} (superutilisateur : {me.get('is_superuser') is True})")
        group = ak.find_group(cfg.group)
        if group is None:
            missing.append(f"Authentik : groupe « {cfg.group} » invisible ou absent (droit view_group)")
        else:
            say(f"Authentik : groupe {cfg.group} visible (is_superuser : {bool(group.get('is_superuser'))})")
        say("Authentik : les droits add_user / add_token ne se testent pas sans écrire ; ils sont vérifiés par la première écriture.")
    else:
        say("Authentik : jeton absent, non contrôlé")
    if vault is not None:
        missing += check_vault_rights(vault, cfg, agents)
    else:
        say("Vault : identifiants absents, non contrôlé")
    missing += check_multica_env_right(mc, agents)
    if missing:
        request_rights(missing, cfg, agents=agents)
        return 1
    say("Tous les droits contrôlés sont présents.")
    return 0


# --------------------------------------------------------------------------------------
# provision
# --------------------------------------------------------------------------------------

def require_superuser(ak: Authentik) -> None:
    """POST core/tokens/ crée le jeton pour le porteur du jeton API s'il n'est pas superutilisateur
    (`perform_create`, core/api/tokens.py) : l'app password serait celui du mauvais compte."""
    me = ak.get("core/users/me/") or {}
    if (me.get("user") or {}).get("is_superuser") is not True:
        raise Fatal("le jeton API n'est pas celui d'un superutilisateur : Authentik créerait l'app password "
                    "sur le compte du porteur du jeton, pas sur agent-<nom>. Aucune écriture n'a été faite. "
                    "Utiliser le jeton d'un superutilisateur (`accounts` suffit pour les seuls comptes).")

class Result:
    def __init__(self, agent: Agent):
        self.agent = agent
        self.status = "ok"  # ok | skip | attention | échec
        self.notes: list[str] = []

    def note(self, text: str) -> None:
        self.notes.append(text)


def expiry_iso(days: int) -> str:
    return (datetime.now(timezone.utc) + timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")


def token_identifier(username: str) -> str:
    return re.sub(r"[^a-z0-9_-]+", "-", f"service-account-{username}-password".lower()).strip("-")


def provision_agent(ak: Authentik, mc: Multica, cfg, agent: Agent, group_pk, client_id) -> Result:
    res = Result(agent)
    dry = cfg.dry_run
    user = ak.find_user(agent.username)
    env = mc.get_env(agent.id)
    env_complete = all(k in env for k in ENV_KEYS)

    # 1-2. compte et groupe
    created_user = False
    if user is None:
        if dry:
            res.note(f"créerait le compte {agent.username} (chemin {cfg.path}, groupe {cfg.group})")
        else:
            user = ak.post("core/users/", {
                "username": agent.username, "name": agent.name, "type": USER_TYPE, "is_active": True,
                "path": cfg.path, "groups": [group_pk] if group_pk else [],
                "attributes": {TOKEN_EXPIRING_ATTR: True},
            })
            created_user = True
            res.note(f"compte {agent.username} créé")
    else:
        if user.get("type") != USER_TYPE:
            res.status = "échec"
            res.note(f"{agent.username} existe mais n'est pas un compte de service (type {user.get('type')}) : rien n'est modifié")
            return res
        drift = []
        if user.get("path") != cfg.path:
            drift.append(f"chemin {user.get('path')!r}")
        if group_pk and group_pk not in (user.get("groups") or []):
            drift.append(f"hors du groupe {cfg.group}")
        if drift and cfg.repair_account:
            if dry:
                res.note(f"corrigerait le compte existant ({', '.join(drift)})")
            else:
                groups = sorted(set(user.get("groups") or []) | ({group_pk} if group_pk else set()))
                ak.patch(f"core/users/{user['pk']}/", {"path": cfg.path, "groups": groups})
                res.note(f"compte existant corrigé ({', '.join(drift)})")
        elif drift:
            res.status = "attention"
            res.note(f"compte existant non conforme ({', '.join(drift)}) : relancer avec --repair-account")
        else:
            res.note("compte présent, non modifié")

    # 3. app password
    tokens = ak.app_passwords(agent.username) if user is not None else []
    rotate = cfg.rotate_token and bool(tokens)
    new_token = not tokens or rotate
    password = None
    new_identifier = token_identifier(agent.username)
    if tokens and not rotate:
        exp = tokens[0].get("expires") or "sans expiration"
        res.note(f"app password existant (expire : {exp}), non modifié")
    if new_token:
        if dry:
            res.note(f"{'remplacerait' if rotate else 'créerait'} l'app password (expire dans {cfg.expires_days} jours)")
        else:
            if rotate:
                for t in tokens:
                    ak.delete(f"core/tokens/{t['identifier']}/")
                res.note("ancien app password supprimé")
            expires = expiry_iso(cfg.expires_days)
            created = ak.post("core/tokens/", {
                "identifier": new_identifier, "intent": "app_password", "user": user["pk"],
                "description": f"Accès Vault de l'agent {agent.name}", "expiring": True, "expires": expires,
            }) or {}
            owner = (created.get("user_obj") or {}).get("username")
            if created.get("user") != user["pk"] or owner != agent.username:
                ak.delete(f"core/tokens/{new_identifier}/")
                raise ApiError(f"le jeton créé n'appartient pas à {agent.username} : supprimé, clé non lue")
            key = (ak.get(f"core/tokens/{new_identifier}/view_key/") or {}).get("key")
            if not key:
                ak.delete(f"core/tokens/{new_identifier}/")
                raise ApiError(f"clé de l'app password de {agent.username} illisible : jeton supprimé")
            password = key
            mc.secrets.append(password)
            res.note(f"app password créé (expire le {expires})")

    # 4. environnement de l'agent
    if tokens and not rotate and KEY_APP_PASSWORD not in env:
        res.status = "attention"
        res.note("l'app password existe mais l'agent ne l'a pas dans son environnement : "
                 "il n'est pas relisible ici, relancer avec --rotate-token")
        return res
    wanted = {KEY_VAULT_ADDR: cfg.vault_addr, KEY_TOKEN_URL: cfg.token_url,
              KEY_CLIENT_ID: client_id, KEY_USERNAME: agent.username}
    merged = dict(env)  # valeurs masquées `****` : conservées par `agent env set`
    changed = []
    for key, value in wanted.items():
        if key not in env or cfg.force_env:
            merged[key] = value
            changed.append(key)
    if password is not None:
        merged[KEY_APP_PASSWORD] = password
        changed.append(KEY_APP_PASSWORD)
    if not changed:
        if res.status == "ok" and not created_user and not new_token and env_complete:
            res.status = "skip"
            res.note("environnement déjà complet")
        return res
    if dry:
        res.note("écrirait dans l'environnement : " + ", ".join(sorted(changed)))
        return res
    try:
        mc.set_env(agent.id, merged)
        after = mc.get_env(agent.id)
        lost = [k for k in env if k not in after]
        missing = [k for k in changed if k not in after]
        if lost or missing:
            raise ApiError("vérification de l'environnement échouée (clés perdues : "
                           + ", ".join(sorted(lost + missing)) + ")")
    except Exception:
        if password is not None:
            try:
                ak.delete(f"core/tokens/{new_identifier}/")
            except ApiError:
                pass
        raise
    finally:
        password = None
        merged.pop(KEY_APP_PASSWORD, None)
    res.note("environnement mis à jour : " + ", ".join(sorted(changed)))
    return res


def run_provision(ak: Authentik, mc: Multica, cfg) -> int:
    dry = cfg.dry_run
    require_superuser(ak)
    if not cfg.vault_addr:
        raise Fatal("VAULT_ADDR manquant (variable d'environnement ou --vault-addr)")
    if not cfg.vault_addr.startswith("https://"):
        raise Fatal("VAULT_ADDR doit commencer par https://")
    agents = select_agents(build_agents(mc.list_agents(), parse_name_map(cfg.name_map)), cfg.only, cfg.exclude)
    if not agents:
        raise Fatal("aucun agent à traiter")
    missing = check_multica_env_right(mc, agents)
    if missing:
        request_rights(missing, cfg, agents=agents)
        raise Fatal("`provision` écrit l'environnement des agents : à lancer par le propriétaire de l'agent ou un "
                    "administrateur. Un Tech Lead agent utilise `accounts` et `vault-identities`. Aucune écriture faite.")

    client_id = cfg.client_id
    if not client_id:
        provider = next((p for p in ak.list("providers/oauth2/", name=cfg.provider_name)
                         if p.get("name") == cfg.provider_name), None)
        client_id = (provider or {}).get("client_id")
    if not client_id:
        if dry:
            client_id = "<client_id du provider>"
        else:
            raise Fatal(f"client_id inconnu : provider « {cfg.provider_name} » absent (lancer `setup`) ou --client-id")

    group_pk, g_state = ensure_group(ak, cfg.group, dry)
    say(f"== provision{' (dry-run)' if dry else ''} : {len(agents)} agent(s) ; groupe {cfg.group} {g_state} ==")
    results: list[Result] = []
    for agent in agents:
        try:
            res = provision_agent(ak, mc, cfg, agent, group_pk, client_id)
        except (ApiError, ValueError) as err:
            res = Result(agent)
            res.status = "échec"
            res.note(redact(str(err), mc.secrets))
        results.append(res)
        say(f"[{res.status}] {agent.name} -> {agent.username}")
        for n in res.notes:
            say(f"    {n}")
    bad = [r for r in results if r.status in ("échec", "attention")]
    say("")
    say(f"Bilan : {sum(r.status == 'ok' for r in results)} traité(s), "
        f"{sum(r.status == 'skip' for r in results)} déjà conforme(s), {len(bad)} à revoir.")
    say("")
    say("== RAPPEL — à vérifier par l'humain ==")
    say("Contrôler l'environnement de chaque agent avec `multica agent env get <id>` : les cinq clés doivent être")
    say("présentes. Le secret de l'agent est créé à la main dans Vault : agents_secrets/<workflow>/agent-<nom>.")
    return 1 if bad else 0


# --------------------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = p.add_subparsers(dest="command", required=True)
    cli_default = os.environ.get("MULTICA_CLI_PATH") or shutil.which("multica") or "multica"

    def common(sp):
        sp.add_argument("--dry-run", action="store_true", help="ne fait aucune écriture (Authentik, Vault ni Multica)")
        sp.add_argument("--authentik-url", default=os.environ.get("AUTHENTIK_URL", ""))
        sp.add_argument("--group", default=DEFAULT_GROUP)
        sp.add_argument("--provider-name", default=DEFAULT_PROVIDER)
        sp.add_argument("--token-url", default="", help="défaut : <authentik>/application/o/token/")
        sp.add_argument("--expires-days", type=int, default=DEFAULT_EXPIRES_DAYS, help="durée de l'App Password")
        sp.add_argument("--vault-addr", default=os.environ.get("VAULT_ADDR", ""))
        sp.add_argument("--client-id", default="", help="Client ID du provider de l'application vault")
        sp.add_argument("--auth-mount", default=DEFAULT_AUTH_MOUNT, help="montage JWT de Vault pour les agents")
        sp.add_argument("--auth-accessor", default=os.environ.get("VAULT_JWT_ACCESSOR") or os.environ.get("VAULT_JWT_ROLE", ""),
                        help="accessor du montage (défaut : VAULT_JWT_ACCESSOR, sinon VAULT_JWT_ROLE, sinon lu sur "
                             "sys/auth/<montage>)")
        sp.add_argument("--rights-group", default=DEFAULT_RIGHTS_GROUP,
                        help="groupe Vault qui porte les droits de provisionnement (texte de la demande de droits)")

    def agents(sp):
        sp.add_argument("--only", action="append", default=[], metavar="NOM", help="un seul agent (répétable)")
        sp.add_argument("--all", action="store_true",
                        help="tous les agents du workspace (humain) ; les commandes de création exigent --only ou --all")
        sp.add_argument("--exclude", action="append", default=[], metavar="NOM", help="exclut un agent (répétable)")
        sp.add_argument("--name-map", action="append", default=[], metavar="NOM=slug",
                        help="impose le slug d'un agent (ex. 'Spécialiste Kestra=kestra')")
        sp.add_argument("--multica-cli", default=cli_default)

    s = sub.add_parser("setup", help="groupe, provider OAuth2 et application s'ils manquent (humain)")
    common(s)
    s.add_argument("--signing-key", default=DEFAULT_SIGNING_KEY, help="nom du certificat de signature (avec clé privée)")
    s.add_argument("--authorization-flow", default=DEFAULT_FLOW, help="slug du flux d'autorisation")

    r = sub.add_parser("rights", help="contrôle en lecture seule des droits de l'acteur courant (aucune écriture)")
    common(r)
    agents(r)

    a = sub.add_parser("accounts", help="crée seulement les comptes agent-<nom> (jeton AUTHENTIK_PROVISION_TOKEN)")
    common(a)
    agents(a)
    a.add_argument("--path", default=DEFAULT_PATH)

    vi = sub.add_parser("vault-identities",
                        help="entité, alias sur le montage JWT et appartenance au groupe, dans Vault (Tech Lead ou humain)")
    common(vi)
    agents(vi)

    ob = sub.add_parser("onboard", help="ajout d'un agent en une passe : compte Authentik, identités Vault, rappels (Tech Lead ou humain)")
    common(ob)
    agents(ob)
    ob.add_argument("--path", default=DEFAULT_PATH)

    v = sub.add_parser("provision", help="comptes, app passwords et environnement des agents (humain)")
    common(v)
    agents(v)
    v.add_argument("--path", default=DEFAULT_PATH)
    v.add_argument("--rotate-token", action="store_true", help="remplace l'app password existant")
    v.add_argument("--force-env", action="store_true", help="réécrit aussi les variables non secrètes déjà présentes")
    v.add_argument("--repair-account", action="store_true", help="corrige chemin et groupe d'un compte existant")
    return p


def main(argv: list[str] | None = None, transport=None, multica: Multica | None = None,
         vault: "Vault | None" = None) -> int:
    cfg = build_parser().parse_args(argv)
    revoke = False
    try:
        if cfg.command in ("accounts", "vault-identities", "onboard", "provision"):
            if not cfg.only and not cfg.all:
                raise Fatal("aucun agent nommé : utiliser --only <Nom> (répétable), ou --all pour traiter tous les "
                            "agents (décision humaine)")
            if cfg.only and cfg.all:
                raise Fatal("--only et --all sont exclusifs")
        if cfg.command in ("provision", "accounts", "onboard") and cfg.expires_days < 1:
            raise Fatal("--expires-days doit être >= 1")
        base = cfg.authentik_url.rstrip("/")
        if cfg.command != "vault-identities" and not base.startswith("https://"):
            raise Fatal("AUTHENTIK_URL (ou --authentik-url) doit commencer par https://")
        if cfg.auth_accessor and not re.fullmatch(r"auth_[a-z0-9]+_[a-z0-9]+", cfg.auth_accessor):
            raise Fatal("accessor du montage invalide (attendu : auth_<type>_<identifiant>) : vérifier --auth-accessor "
                        "ou la variable VAULT_JWT_ACCESSOR / VAULT_JWT_ROLE")
        cfg.authentik_url = base
        cfg.token_url = cfg.token_url or (f"{base}/application/o/token/" if base else "")

        if cfg.command == "vault-identities":
            vault_obj = vault
            if vault_obj is None:
                vault_obj, revoke = vault_connect(cfg)
            else:
                vault_obj.dry_run = cfg.dry_run
            try:
                return run_vault_identities(vault_obj, multica or Multica(cfg.multica_cli), cfg)
            finally:
                if revoke:
                    vault_revoke(vault_obj)

        if cfg.command == "rights":
            ak = None
            if transport is None:
                token = os.environ.get("AUTHENTIK_PROVISION_TOKEN", "") or os.environ.get("AUTHENTIK_API_TOKEN", "")
                transport = http_transport(base, token) if token else None
            if transport is not None:
                ak = Authentik(transport, dry_run=True)
            vault_obj = vault
            try:
                if vault_obj is None and cfg.vault_addr and (os.environ.get("VAULT_TOKEN")
                                                             or os.environ.get("VAULT_WRITE_APPROLE_SECRET_ID")):
                    vault_obj, revoke = vault_connect(cfg)
                return run_rights(ak, vault_obj, multica or Multica(cfg.multica_cli), cfg)
            finally:
                if revoke and vault_obj is not None:
                    vault_revoke(vault_obj)

        if transport is None:
            var = "AUTHENTIK_PROVISION_TOKEN" if cfg.command in ("accounts", "onboard") else "AUTHENTIK_API_TOKEN"
            token = os.environ.get(var, "")
            if not token:
                raise Fatal(f"{var} manquant")
            transport = http_transport(base, token)
        ak = Authentik(transport, dry_run=cfg.dry_run,
                       allowed_writes=ACCOUNTS_WRITES if cfg.command in ("accounts", "onboard") else None)
        if cfg.command == "onboard":
            vault_obj = vault
            if vault_obj is None:
                vault_obj, revoke = vault_connect(cfg)
            else:
                vault_obj.dry_run = cfg.dry_run
            try:
                return run_onboard(ak, vault_obj, multica or Multica(cfg.multica_cli), cfg)
            finally:
                if revoke:
                    vault_revoke(vault_obj)
        if cfg.command == "setup":
            return run_setup(ak, cfg)
        if cfg.command == "accounts":
            return run_accounts(ak, multica or Multica(cfg.multica_cli), cfg)
        mc = multica or Multica(cfg.multica_cli)
        return run_provision(ak, mc, cfg)
    except Fatal as err:
        print(f"Erreur : {err}", file=sys.stderr)
        return 2
    except (ApiError, ValueError, RuntimeError) as err:
        print(f"Erreur : {err}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
