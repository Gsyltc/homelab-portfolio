#!/usr/bin/env python3
"""Sensor `required-parameters` — applique `homelab/sensors/sensors/required-parameters.md`.

Vérifie que le fichier `parametres.json` produit par le stage `required-parameters-collection`
contient tous les paramètres requis et que chaque valeur est valide. Les valeurs de référence
(domaine du Homelab, serveur NFS, réseaux Traefik) sont lues dans leurs sources uniques du dépôt.

Parsing **statique** (SG-4). Aucune valeur de secret n'est lue ni affichée : une clé ressemblant
à un secret est signalée par son nom seul.

Exécution seule : `python3 homelab/scripts/sensors/required_parameters.py --root <projet> [--path <fichier>...]`
(advisory : code retour 0 ; `--strict` renvoie 1 en cas d'écart ou de ⛔, usage CI).
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sensorlib.common import UNAVAILABLE, Result  # noqa: E402
from sensorlib.context import Ctx, no_scope, res  # noqa: E402
from sensorlib.environnement import ENV_NAME, traefik_networks  # noqa: E402
from sensorlib.groups import D8_NAME, authentik_groups  # noqa: E402
from sensorlib.parametres import (
    STORAGE_KEYS, VAULT_ENTRY_KEYS, VAULT_KEYS, VERSION_NAME_RE, check_fqdn, check_storage, check_vault)  # noqa: E402
from sensorlib.secrets import secret_gaps  # noqa: E402

ID = "required-parameters"


KEYS = {"stack_name", "cible", "auth_type", "fqdn", "oidc", "storage", "traefik_network",
        "valkey_enabled", "database_service", "terraform", "vault", "auth_source"}
OIDC_KEYS = {"idp", "client_name", "redirect_uri", "scopes"}
DECLARED_KEYS = {"kuma_level", "kuma_enabled", "cloudflare_dns_nb", "authentik_mandatory"}  # Swarm et Proxmox
TERRAFORM_KEYS = DECLARED_KEYS | {"main_group", "oauth_additionnal_mapping", "icons", "publisher"}
KUMA_LEVELS = {"FATAL", "ERROR", "WARN", "INFO"}
AUTHENTIK_AUTH = {"forwardauth", "oidc"}  # types qui passent par Authentik : main_group requis
ICON_RE = re.compile(r"^[a-z0-9][a-z0-9._-]*$")
RESERVED_RE = re.compile(r"to_change", re.I)
CIBLES = {"swarm", "proxmox"}
AUTH_TYPES = {"none", "local", "forwardauth", "oidc"}
DATABASES = {"postgres", "mysql", "mariadb", "mongodb", "none"}

KNOWN_KEYS = KEYS | OIDC_KEYS | STORAGE_KEYS | TERRAFORM_KEYS | VAULT_KEYS | VAULT_ENTRY_KEYS

STACK_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SECRET_KEY_RE = re.compile(r"(?:password|passwd|secret|token|api[_-]?key|private[_-]?key)", re.I)
PLACEHOLDER_RE = re.compile(r"<[^>]*>|\$\{(?!ENVIRONMENT\})[^}]*\}|\bTODO\b|\bxxx+\b|\bTBD\b", re.I)


# --------------------------------------------------------------------------- #
# Sources uniques (None = source illisible => ⛔, jamais un vert)
# --------------------------------------------------------------------------- #


# --------------------------------------------------------------------------- #
# Contrôles
# --------------------------------------------------------------------------- #


def _walk(node, path: str, gaps: list[str]) -> None:
    """Clés de secret (nom seul, jamais la valeur) et valeurs non résolues/réservées."""
    if isinstance(node, dict):
        for k, v in node.items():
            sub = f"{path}.{k}" if path else k
            if k not in KNOWN_KEYS and SECRET_KEY_RE.search(k):
                gaps.append(f"{sub} : clé de secret interdite (les secrets relèvent de Vault ; valeur non affichée)")
                continue
            _walk(v, sub, gaps)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            _walk(v, f"{path}[{i}]", gaps)
    elif isinstance(node, str):
        stripped = node.strip()
        if stripped == "-" or RESERVED_RE.search(node):
            gaps.append(f"{path} : valeur réservée interdite (- ou to_change)")
        elif PLACEHOLDER_RE.search(node):
            gaps.append(f"{path} : valeur non résolue (gabarit ou espace réservé)")


def _unknown(obj: dict, allowed: set[str], where: str, gaps: list[str]) -> None:
    for k in sorted(set(obj) - allowed):
        gaps.append(f"{where}{k} : clé inconnue (attendues : {', '.join(sorted(allowed))})")


def _nonempty_str(v) -> bool:
    return isinstance(v, str) and v.strip() != ""


def check(params: dict, scope: str | None = None) -> tuple[list[str], list[str]]:
    """Retourne (écarts, sources indisponibles)."""
    gaps: list[str] = []
    missing_src: list[str] = []
    _unknown(params, KEYS, "", gaps)
    _walk(params, "", gaps)
    gaps.extend(secret_gaps(params))

    stack = params.get("stack_name")
    if not _nonempty_str(stack):
        gaps.append("stack_name : requis")
    elif not STACK_RE.fullmatch(stack):
        gaps.append("stack_name : minuscules, chiffres et tirets uniquement")

    cible = params.get("cible")
    if cible not in CIBLES:
        gaps.append(f"cible : requis, valeurs {sorted(CIBLES)} (cible choisie au gate léger)")

    auth = params.get("auth_type")
    if auth is not None and auth not in AUTH_TYPES:
        gaps.append(f"auth_type : valeurs {sorted(AUTH_TYPES)}")

    if auth == "local":
        if not _nonempty_str(params.get("auth_source")):
            gaps.append("auth_source : requis si auth_type = local (documentation ou route en place)")
    elif "auth_source" in params:
        gaps.append("auth_source : sans objet si auth_type ≠ local")

    fqdn = params.get("fqdn")
    check_fqdn(fqdn, gaps, missing_src)

    oidc = params.get("oidc")
    if auth == "oidc":
        if not isinstance(oidc, dict):
            gaps.append("oidc : requis si auth_type = oidc")
        else:
            _unknown(oidc, OIDC_KEYS, "oidc.", gaps)
            if oidc.get("idp") != "authentik":
                gaps.append("oidc.idp : doit valoir « authentik » (seul IdP OIDC du Homelab)")
            if not _nonempty_str(oidc.get("client_name")):
                gaps.append("oidc.client_name : requis")
            uri = oidc.get("redirect_uri")
            if not _nonempty_str(uri):
                gaps.append("oidc.redirect_uri : requis (chemin de callback de la documentation officielle)")
            elif _nonempty_str(fqdn) and not uri.startswith(f"https://{fqdn}/"):
                gaps.append("oidc.redirect_uri : doit commencer par https://<fqdn>/")
            scopes = oidc.get("scopes")
            if not (isinstance(scopes, list) and scopes and all(_nonempty_str(s) for s in scopes)):
                gaps.append("oidc.scopes : liste non vide requise")
            elif "openid" not in scopes:
                gaps.append("oidc.scopes : « openid » requis")
    elif oidc is not None:
        gaps.append("oidc : sans objet si auth_type ≠ oidc")

    if cible == "swarm":
        _check_swarm(params, stack, gaps, missing_src)
    if cible in CIBLES:
        if not isinstance(params.get("valkey_enabled"), bool):
            gaps.append("valkey_enabled : booléen requis (Docker Swarm et Proxmox)")
        _check_terraform(params, cible, auth, gaps, missing_src)

    db = params.get("database_service")
    if db is not None and db not in DATABASES:
        gaps.append(f"database_service : valeurs {sorted(DATABASES)}")

    check_vault(params.get("vault"), gaps, allow_version_value=True)
    _check_induced_keys(params.get("vault"), cible, auth, scope, gaps)
    return gaps, missing_src


def _check_induced_keys(vault, cible, auth, scope: str | None, gaps: list[str]) -> None:
    """Clés que les paramètres induisent : version (Swarm, compose produit) et secret du client OIDC."""
    if not isinstance(vault, dict):
        return
    names = [e.get("nom") for e in vault.get("variables") or [] if isinstance(e, dict)]
    if cible == "swarm" and scope != "infra-terraform" \
            and not any(isinstance(n, str) and VERSION_NAME_RE.fullmatch(n) for n in names):
        gaps.append("vault.variables : clé de version requise sur Docker Swarm (VERSION ou VERSION_<SERVICE>)")
    if auth == "oidc" and vault.get("secrets") == []:
        gaps.append("vault.secrets : au moins un secret requis si auth_type = oidc (secret du client)")


def _check_swarm(params: dict, stack, gaps: list[str], missing_src: list[str]) -> None:
    check_storage(params.get("storage"), stack, gaps, missing_src)

    net = params.get("traefik_network")
    nets = traefik_networks()
    if not _nonempty_str(net):
        gaps.append("traefik_network : requis sur Docker Swarm")
    elif nets is None:
        missing_src.append(f"liste des réseaux Traefik illisible ({ENV_NAME})")
    elif net not in nets:
        gaps.append(f"traefik_network : réseau inconnu (attendus : {', '.join(sorted(nets))})")


def _flag(tf: dict, key: str, gaps: list[str]) -> bool:
    """Booléen, vrai par défaut ; toute autre valeur est un écart et vaut vrai (le plus strict)."""
    value = tf.get(key, True)
    if isinstance(value, bool):
        return value
    gaps.append(f"terraform.{key} : booléen attendu (true ou false)")
    return True


def _check_kuma(tf: dict, gaps: list[str]) -> None:
    """Supervision active par défaut : `kuma_level` requis, sauf `kuma_enabled = false`."""
    if _flag(tf, "kuma_enabled", gaps):
        if tf.get("kuma_level") not in KUMA_LEVELS:
            gaps.append(f"terraform.kuma_level : requis, valeurs {sorted(KUMA_LEVELS)}")
    elif "kuma_level" in tf:
        gaps.append("terraform.kuma_level : sans objet si kuma_enabled = false")


def _check_exposure(tf: dict, auth, gaps: list[str]) -> None:
    """Authentification locale : `authentik_mandatory = false` ; exposé sans Authentik : authentification locale."""
    mandatory = _flag(tf, "authentik_mandatory", gaps)
    if auth in AUTHENTIK_AUTH and not mandatory:
        gaps.append("terraform.authentik_mandatory : false refusé si auth_type = forwardauth ou oidc")
    if auth == "local" and mandatory:
        gaps.append("terraform.authentik_mandatory : false requis si auth_type = local")
    dns = tf.get("cloudflare_dns_nb")
    if type(dns) is not int or dns < 0:
        gaps.append("terraform.cloudflare_dns_nb : requis, entier positif ou nul (0 = non exposé)")
        return
    if dns == 0 or auth in AUTHENTIK_AUTH:
        return
    if auth != "local":
        gaps.append("terraform.cloudflare_dns_nb : 0 requis sans authentification (auth_type absent ou none)")


def _check_terraform(params: dict, cible: str, auth, gaps: list[str], missing_src: list[str]) -> None:
    """Paramètres de `config.tfvars` collectés au Cadrage (mêmes noms que les variables Terraform)."""
    tf = params.get("terraform")
    if not isinstance(tf, dict):
        gaps.append("terraform : requis (cloudflare_dns_nb, kuma_level ; sur Docker Swarm aussi icons, + main_group / publisher selon auth_type)")
        return
    _unknown(tf, TERRAFORM_KEYS if cible == "swarm" else DECLARED_KEYS, "terraform.", gaps)
    _check_kuma(tf, gaps)
    _check_exposure(tf, auth, gaps)
    if cible != "swarm":
        return  # icons, groupes et publisher : Docker Swarm seulement
    icons = tf.get("icons")
    if not (isinstance(icons, str) and ICON_RE.fullmatch(icons)):
        gaps.append("terraform.icons : requis, nom d'icône de dashboard-icons (minuscules, chiffres, . _ -)")
    group, extra = tf.get("main_group"), tf.get("oauth_additionnal_mapping")
    groups = authentik_groups() if (group is not None or extra is not None) else set()
    if groups is None:
        missing_src.append(f"groupes Authentik illisibles ({D8_NAME})")
        groups = set()
    if auth in AUTHENTIK_AUTH:
        if not _nonempty_str(group):
            gaps.append("terraform.main_group : requis si auth_type = forwardauth ou oidc")
        elif groups and group not in groups:
            gaps.append(f"terraform.main_group : groupe inconnu (attendus : {', '.join(sorted(groups))})")
    elif "main_group" in tf:
        gaps.append("terraform.main_group : sans objet si auth_type ∉ {forwardauth, oidc}")
    if auth == "oidc":
        if extra is not None:
            if not _nonempty_str(extra):
                gaps.append("terraform.oauth_additionnal_mapping : groupe non vide attendu (ou clé absente)")
            elif groups and extra not in groups:
                gaps.append(f"terraform.oauth_additionnal_mapping : groupe inconnu (attendus : {', '.join(sorted(groups))})")
            elif extra == group:
                gaps.append("terraform.oauth_additionnal_mapping : doit différer de main_group")
    elif "oauth_additionnal_mapping" in tf:
        gaps.append("terraform.oauth_additionnal_mapping : sans objet si auth_type ≠ oidc")
    pub = tf.get("publisher")
    if auth == "oidc":
        if not (isinstance(pub, list) and len(pub) == 1 and _nonempty_str(pub[0])):
            gaps.append("terraform.publisher : liste d'une entrée requise si auth_type = oidc (éditeur de l'application)")
    elif "publisher" in tf:
        gaps.append("terraform.publisher : sans objet si auth_type ≠ oidc")


def _check_proposed_exposure(ctx: Ctx, rel: str, params: dict, gaps: list[str]) -> None:
    """L'exposition retenue est `0` ou une valeur proposée par `preselection.json` (même répertoire)."""
    tf = params.get("terraform")
    dns = tf.get("cloudflare_dns_nb") if isinstance(tf, dict) else None
    sibling = str(Path(rel).with_name("preselection.json"))
    if type(dns) is not int or dns <= 0 or not (ctx.root / sibling).is_file():
        return
    try:
        section = json.loads(ctx.text(sibling))["exposition"]
        proposed = [section["recommande"], *section.get("alternatives", [])]
    except (ValueError, KeyError, TypeError):
        proposed = []
    if str(dns) not in proposed:
        gaps.append("terraform.cloudflare_dns_nb : valeur non proposée par preselection.json (section exposition)")


def _check_disabled_trace(ctx: Ctx, rel: str, params: dict, gaps: list[str]) -> None:
    """`kuma_enabled = false` : `preselection.json` (même répertoire) trace la désactivation."""
    tf = params.get("terraform")
    sibling = str(Path(rel).with_name("preselection.json"))
    if not (isinstance(tf, dict) and tf.get("kuma_enabled") is False) or not (ctx.root / sibling).is_file():
        return
    try:
        traced = "sans_objet" in json.loads(ctx.text(sibling))["kuma"]
    except (ValueError, KeyError, TypeError):
        traced = False
    if not traced:
        gaps.append("terraform.kuma_enabled : false non tracé dans preselection.json (kuma.sans_objet)")


def run(ctx: Ctx) -> list[Result]:
    results: list[Result] = []
    for rel in ctx.targets:
        try:
            params = json.loads(ctx.text(rel))
        except json.JSONDecodeError as exc:
            results.append(Result(ID, rel, UNAVAILABLE, f"indisponible : JSON invalide (ligne {exc.lineno})"))
            continue
        if not isinstance(params, dict):
            results.append(Result(ID, rel, UNAVAILABLE, "indisponible : objet JSON attendu"))
            continue
        gaps, missing_src = check(params, ctx.scope)
        _check_proposed_exposure(ctx, rel, params, gaps)
        _check_disabled_trace(ctx, rel, params, gaps)
        if missing_src:
            results.append(Result(ID, rel, UNAVAILABLE, "indisponible : source de référence illisible",
                                  missing_src + gaps))
            continue
        results.append(res(ID, rel, gaps, "paramètres requis complets et valides", "paramètres manquants ou invalides"))
    return results or no_scope(ID, "aucun parametres.json sous .a-valider/<id-tâche>/<stack>/")


if __name__ == "__main__":
    from sensorlib.standalone import main

    sys.exit(main(ID))
