#!/usr/bin/env python3
"""Sensor `vault-placeholder-absent` — applique `homelab/sensors/sensors/vault-placeholder-absent.md`.

Contrôle que chaque clé attendue d'une stack porte une valeur réelle. Les clés attendues viennent de
`parametres.json` (parcours standard) ou de `cles-version.json` (parcours `service-version-update`,
clés de version seules). Les valeurs sont lues pour
comparaison sans émission : seules le nom de clé et un motif énuméré sortent. Jamais de valeur,
jamais de longueur, jamais de hash, jamais d'extrait.

Exécution seule : `python3 homelab/scripts/sensors/vault_placeholder_absent.py --root <projet> [--path <fichier>...]`
"""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sensorlib.common import GAP, OK, UNAVAILABLE, Result  # noqa: E402
from sensorlib.context import Ctx, VAULT_REF, no_scope, res  # noqa: E402

ID = "vault-placeholder-absent"

# Motifs énumérés (sortie uniquement parmi ces valeurs).
M_ABSENTE = "absente"
M_VIDE = "vide"
M_TIRET = "tiret"
M_TO_CHANGE = "to_change"
M_INDISPONIBLE = "indisponible"

MOUNTS = ("services", "env_variables")
VERSION_FILE = "cles-version.json"
VERSION_KEY_RE = re.compile(r"^VERSION(?:_[A-Za-z0-9_.-]+)?$")


def _is_placeholder(value: object) -> str | None:
    """Retourne le motif si la valeur est non conforme, sinon None. Ne jamais émettre la valeur."""
    if value is None:
        return M_ABSENTE
    if not isinstance(value, str):
        return M_ABSENTE  # null / non-chaîne
    if value.strip() == "":
        return M_VIDE
    if value == "-":
        return M_TIRET
    if "to_change" in value.lower():
        return M_TO_CHANGE
    return None


def _load_parametres(text: str, name: str = "parametres.json") -> tuple[dict | None, str | None]:
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return None, f"{name} illisible"
    if not isinstance(data, dict):
        return None, f"{name} illisible"
    return data, None


def _stack_name(params: dict) -> str | None:
    name = params.get("stack_name")
    if isinstance(name, str) and re.fullmatch(r"^[a-z0-9][a-z0-9_-]*$", name):
        return name
    return None


def _expected_keys(params: dict) -> tuple[dict[str, set[str]], list[str]]:
    """Retourne ({mount: {noms}} , erreurs_structure)."""
    expected: dict[str, set[str]] = {m: set() for m in MOUNTS}
    errors: list[str] = []
    vault = params.get("vault")
    if not isinstance(vault, dict):
        return expected, ["vault absent ou illisible"]
    mapping = {"secrets": "services", "variables": "env_variables"}
    for section, mount in mapping.items():
        entries = vault.get(section)
        if not isinstance(entries, list):
            errors.append(f"vault.{section} illisible")
            continue
        for i, entry in enumerate(entries):
            if not isinstance(entry, dict):
                errors.append(f"vault.{section}[{i}] illisible")
                continue
            nom = entry.get("nom")
            if isinstance(nom, str) and re.fullmatch(r"^[A-Za-z_][A-Za-z0-9_.-]{0,127}$", nom):
                expected[mount].add(nom)
            else:
                errors.append(f"vault.{section}[{i}].nom illisible")
    return expected, errors


def _expected_version_keys(data: dict) -> tuple[dict[str, set[str]], list[str]]:
    """Clés de version attendues (`cles-version.json`) : montage `env_variables` seul."""
    expected: dict[str, set[str]] = {m: set() for m in MOUNTS}
    cles = data.get("cles")
    if not isinstance(cles, list) or not cles:
        return expected, ["cles illisible ou vide"]
    errors: list[str] = []
    for i, nom in enumerate(cles):
        if isinstance(nom, str) and VERSION_KEY_RE.fullmatch(nom):
            expected["env_variables"].add(nom)
        else:
            errors.append(f"cles[{i}] illisible (VERSION ou VERSION_<SERVICE> attendu)")
    return expected, errors


def _extract_compose_keys(text: str, stack: str) -> dict[str, set[str]]:
    """Extrait les clés attendues depuis les références Vault du compose (même stack)."""
    found: dict[str, set[str]] = {m: set() for m in MOUNTS}
    for ref in VAULT_REF.findall(text):
        # formes attendues : vault:kv/<mount>/<stack>/<key> ou vault:<mount>/data/<stack>/<key>
        m = re.match(
            r"^vault:(?:kv/)?(?P<mount>services|env_variables)/(?:data/)?(?P<stack>[A-Za-z0-9_.-]+)/(?P<key>[A-Za-z0-9_.-]+)$",
            ref,
            re.I,
        )
        if not m:
            continue
        if m.group("stack") != stack:
            continue
        mount = m.group("mount").lower()
        found[mount].add(m.group("key"))
    return found


def _compose_texts(ctx: Ctx, param_rel: str, stack: str) -> list[str]:
    """Textes des compose de la stack : répertoire de relecture (avant dépôt) puis compose déposé.

    Après `file-deposit`, le compose n'est plus à côté de `parametres.json` : il vit sous
    `docker/stacks/<domaine>/<stack>.yml`.
    """
    parent = ctx.root.joinpath(Path(param_rel).parent)
    paths: list[Path] = []
    if parent.is_dir():
        paths += sorted(p for p in parent.glob("*") if p.suffix.lower() in {".yml", ".yaml"})
    for suffix in (".yml", ".yaml"):
        paths += sorted(ctx.root.glob(f"docker/stacks/*/{stack}{suffix}"))
    return [ctx.text(p.relative_to(ctx.root).as_posix()) for p in paths]


class VaultUnavailable(Exception):
    def __init__(self, motif: str):
        self.motif = motif
        super().__init__(motif)


def _vault_addr() -> str:
    addr = os.environ.get("VAULT_ADDR", "").strip().rstrip("/")
    if not addr:
        raise VaultUnavailable("VAULT_ADDR absente")
    return addr


def _read_creds() -> tuple[str, str]:
    role = os.environ.get("VAULT_APPROLE_ROLE_ID") or os.environ.get("VAULT_ROLE_ID") or ""
    secret = os.environ.get("VAULT_APPROLE_SECRET_ID") or os.environ.get("VAULT_SECRET_ID") or ""
    if not role or not secret:
        raise VaultUnavailable("identifiants de lecture absents")
    return role, secret


def _http_json(method: str, url: str, token: str | None, payload: dict | None, timeout: float = 10.0) -> tuple[int, dict | None]:
    data = None
    headers = {}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    if token is not None:
        if any(c in token for c in ('"', "\\", "\n", "\r")):
            raise VaultUnavailable("token invalide")
        headers["X-Vault-Token"] = token
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310
            body = resp.read()
            status = resp.status
    except urllib.error.HTTPError as exc:
        body = exc.read()
        status = exc.code
    except Exception:
        return 0, None
    try:
        parsed = json.loads(body.decode("utf-8"))
    except Exception:
        parsed = None
    return status, parsed if isinstance(parsed, dict) else None


def vault_login() -> str:
    """Authentification AppRole (identité de lecture). Ne jamais émettre le token."""
    role, secret = _read_creds()
    status, body = _http_json("POST", f"{_vault_addr()}/v1/auth/approle/login", None,
                              {"role_id": role, "secret_id": secret})
    if status == 0:
        raise VaultUnavailable("vault injoignable")
    if status != 200 or not isinstance(body, dict):
        raise VaultUnavailable("authentification refusée")
    auth = body.get("auth")
    token = auth.get("client_token") if isinstance(auth, dict) else None
    if not isinstance(token, str) or not token:
        raise VaultUnavailable("authentification refusée")
    return token


def vault_read_mount(token: str, mount: str, stack: str) -> tuple[int, dict | None]:
    """Lecture stricte KV v2. Retourne (status, data_dict). Sans repli vers secret/."""
    status, body = _http_json("GET", f"{_vault_addr()}/v1/{mount}/data/{stack}", token, None)
    if status == 0:
        return 0, None
    if status == 200:
        if not isinstance(body, dict):
            return status, None
        data = body.get("data")
        if not isinstance(data, dict):
            return status, None
        inner = data.get("data")
        if not isinstance(inner, dict):
            return status, None  # lecture partielle / structure inattendue
        return status, inner
    return status, None


def _revoke(token: str) -> None:
    try:
        _http_json("POST", f"{_vault_addr()}/v1/auth/token/revoke-self", token, {})
    except Exception:
        pass


def _check_mount(token: str, mount: str, stack: str, keys: set[str]) -> list[str]:
    """Retourne les écarts (nom de clé + motif), jamais de valeur."""
    gaps: list[str] = []
    status, data = vault_read_mount(token, mount, stack)
    if status == 0:
        for k in sorted(keys):
            gaps.append(f"{k} : {M_INDISPONIBLE}")
        return gaps
    if status == 404:
        # 404 sur un montage portant au moins une clé attendue => ⛔ (indisponible).
        for k in sorted(keys):
            gaps.append(f"{k} : {M_INDISPONIBLE}")
        return gaps
    if status == 403:
        for k in sorted(keys):
            gaps.append(f"{k} : {M_INDISPONIBLE}")
        return gaps
    if status != 200 or data is None:
        # 5xx, structure inattendue, lecture partielle => ⛔.
        for k in sorted(keys):
            gaps.append(f"{k} : {M_INDISPONIBLE}")
        return gaps
    for k in sorted(keys):
        if k not in data:
            gaps.append(f"{k} : {M_ABSENTE}")
            continue
        motif = _is_placeholder(data[k])
        if motif is not None:
            gaps.append(f"{k} : {motif}")
    return gaps


def run(ctx: Ctx) -> list[Result]:
    results: list[Result] = []
    for rel in ctx.targets:
        version_lane = Path(rel).name == VERSION_FILE
        params, err = _load_parametres(ctx.text(rel), Path(rel).name)
        if err or params is None:
            results.append(Result(ID, rel, UNAVAILABLE, f"indisponible : {err}"))
            continue
        stack = _stack_name(params)
        if not stack:
            results.append(Result(ID, rel, UNAVAILABLE, "indisponible : stack_name absent ou invalide"))
            continue
        if version_lane:
            # Parcours version : aucun compose déposé, seules les clés de version sont attendues.
            expected, struct_errors = _expected_version_keys(params)
        else:
            expected, struct_errors = _expected_keys(params)
            # Ajouter les références du compose (répertoire de relecture ou compose déposé).
            for text in _compose_texts(ctx, rel, stack):
                for mount, names in _extract_compose_keys(text, stack).items():
                    expected[mount].update(names)
        total = sum(len(v) for v in expected.values())
        if struct_errors or total == 0:
            motif = "ensemble attendu vide ou illisible"
            results.append(Result(ID, rel, UNAVAILABLE, f"indisponible : {motif}", struct_errors))
            continue
        # Authentification lecture.
        try:
            token = vault_login()
        except VaultUnavailable as exc:
            results.append(Result(ID, rel, UNAVAILABLE, f"indisponible : {exc.motif}"))
            continue
        gaps: list[str] = []
        try:
            for mount in MOUNTS:
                keys = expected[mount]
                if not keys:
                    # Montage sans clé attendue : ne pas lire, 404 non bloquant.
                    continue
                gaps.extend(_check_mount(token, mount, stack, keys))
        finally:
            _revoke(token)
        if gaps:
            # Toute indisponibilité (motif indisponible/absent sur 403/404/timeout) => ⛔ ;
            # valeurs non conformes => ⛔ aussi (ce capteur est bloquant par nature).
            has_unavail = any(g.endswith(f" : {M_INDISPONIBLE}") for g in gaps)
            verdict = UNAVAILABLE if has_unavail else GAP
            # Le capteur est bloquant : les écarts de valeur sont aussi bloquants.
            # On utilise GAP (⚠️) pour valeurs non conformes et UNAVAILABLE (⛔) pour infra.
            # Mais l'issue dit "⛔ bloquant, jamais conforme (SG-2)" pour les cas d'indispo,
            # et le sensor est bloquant sur scopes de déploiement. Un GAP sera rendu bloquant par
            # la sévérité résolue ; pour être explicite on garde GAP pour valeurs, UNAVAILABLE pour infra.
            results.append(Result(ID, rel, verdict,
                                  f"valeurs provisoires ou indisponibles : {len(gaps)} point(s)", gaps))
        else:
            results.append(Result(ID, rel, OK, "aucune valeur provisoire"))
    return results or no_scope(ID, "aucun parametres.json ni cles-version.json sous .a-valider/<id-tâche>/<stack>/")


if __name__ == "__main__":
    from sensorlib.standalone import main

    sys.exit(main(ID))
