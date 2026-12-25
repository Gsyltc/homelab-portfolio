"""Utilitaires partagés (stdlib uniquement) pour la skill `pfsense-apex-aliases`.

Conventions de verdict reprises des sensors du dépôt :
- `✅` conforme ;
- `⚠️` écart (le contrôle a tourné, l'état ne respecte pas le contrat) ;
- `⛔` indisponible (environnement ou API inaccessible) — jamais lu comme un vert.

Sécurité : aucun secret (`PFSENSE_JWT`, jeton Bearer, cookie, mot de passe) n'est
jamais affiché, journalisé ou écrit dans un fichier de sauvegarde.
"""

from __future__ import annotations

import base64
import contextlib
import fcntl
import hashlib
import json
import os
import re
import ssl
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from http.cookiejar import CookieJar
from pathlib import Path
from typing import Any

OK, GAP, UNAVAILABLE = "✅", "⚠️", "⛔"

NEXUS_URL_ENV = "PFSENSE_NEXUS_URL"
JWT_ENV = "PFSENSE_JWT"
DEVICE_ID_ENV = "PFSENSE_DEVICE_ID"
APEX_DOMAIN_ENV = "PFSENSE_APEX_DOMAIN"
TLS_CA_ENV = "PFSENSE_TLS_CA"
TLS_INSECURE_ENV = "PFSENSE_TLS_INSECURE"
LOCK_FILE_ENV = "PFSENSE_LOCK_FILE"
DNS_SERVER_ENV = "PFSENSE_DNS_SERVER"

BACKUP_SCHEMA = "pfsense-apex-aliases/1"
HOST_LABEL_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")
DEFAULT_TIMEOUT = 15


class NexusError(Exception):
    """Erreur d'appel Nexus ou de contrat de configuration (message sans secret)."""

    def __init__(self, message: str, http_status: int | None = None, errcode: int | None = None):
        super().__init__(message)
        self.http_status = http_status
        self.errcode = errcode


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def canonical_sha256(obj: Any) -> str:
    payload = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def config_hash(config: dict[str, Any]) -> str:
    return canonical_sha256(config)


def ssl_context() -> ssl.SSLContext:
    ca = os.environ.get(TLS_CA_ENV, "").strip()
    insecure = os.environ.get(TLS_INSECURE_ENV, "").strip() == "1"
    if ca:
        path = Path(ca).expanduser()
        if not path.is_file():
            raise NexusError(f"{TLS_CA_ENV} : fichier CA introuvable")
        return ssl.create_default_context(cafile=str(path))
    if insecure:
        return ssl._create_unverified_context()
    return ssl.create_default_context()


def base_url() -> str:
    url = os.environ.get(NEXUS_URL_ENV, "").strip().rstrip("/")
    if not url:
        raise NexusError(f"variable {NEXUS_URL_ENV} absente ou vide")
    if not url.startswith(("https://", "http://")):
        raise NexusError(f"{NEXUS_URL_ENV} doit commencer par https:// (ou http://)")
    return url


def device_id() -> str:
    return os.environ.get(DEVICE_ID_ENV, "localhost").strip() or "localhost"


def dnsresolver_path(dev: str | None = None) -> str:
    return f"/api/device/pfsense/{dev or device_id()}/api/services/dnsresolver"


def dirty_path(dev: str | None = None) -> str:
    return f"/api/device/pfsense/{dev or device_id()}/api/system/config/dirty"


def _clean_errmsg(text: str) -> str:
    """Ne jamais laisser passer une valeur d'en-tête ou un secret dans un message."""
    sanitized = re.sub(r"(?i)authorization\s*[:=]\s*\S+", "Authorization: <redacted>", text)
    sanitized = re.sub(r"(?i)basic\s+[A-Za-z0-9+/=]+", "Basic <redacted>", sanitized)
    return sanitized[:300]


def _request(
    url: str,
    method: str,
    payload: dict[str, Any] | None,
    opener: urllib.request.OpenerDirector,
    token: str | None,
    timeout: int = DEFAULT_TIMEOUT,
) -> dict[str, Any]:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with opener.open(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            status = resp.status
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        status = exc.code
    except urllib.error.URLError as exc:
        raise NexusError(f"Nexus injoignable : {_clean_errmsg(str(exc.reason))}") from None

    try:
        body = json.loads(raw) if raw.strip() else {}
    except json.JSONDecodeError:
        body = {}
    if not isinstance(body, dict):
        body = {}
    if status >= 400:
        errcode = body.get("errcode") if isinstance(body.get("errcode"), int) else None
        errmsg = _clean_errmsg(str(body.get("errmsg") or raw[:200]))
        raise NexusError(f"HTTP {status} sur {method} {path_only(url)} : {errmsg}", status, errcode)
    return body


def path_only(url: str) -> str:
    """Chemin seul : évite d'afficher l'hôte ou des paramètres dans les messages."""
    return urllib.parse.urlsplit(url).path


def make_opener() -> urllib.request.OpenerDirector:
    return urllib.request.build_opener(
        urllib.request.HTTPCookieProcessor(CookieJar()),
        urllib.request.HTTPSHandler(context=ssl_context()),
    )


def authenticate(opener: urllib.request.OpenerDirector, base: str) -> str:
    """Retourne un jeton Bearer à partir de `PFSENSE_JWT`.

    `PFSENSE_JWT` contient dans le homelab un base64 de `utilisateur:motdepasse` :
    on appelle alors `POST /api/login` avec username et password encodés séparément.
    Si la valeur est déjà un JWT (`eyJ...`), elle est utilisée directement.
    """
    raw = os.environ.get(JWT_ENV, "").strip()
    if not raw:
        raise NexusError(f"variable {JWT_ENV} absente ou vide")

    if raw.startswith("eyJ"):
        return raw

    try:
        decoded = base64.b64decode(raw + "=" * (-len(raw) % 4), validate=True).decode("utf-8")
    except (ValueError, UnicodeDecodeError):
        raise NexusError(f"{JWT_ENV} : format attendu base64('user:password') ou JWT") from None
    if ":" not in decoded:
        raise NexusError(f"{JWT_ENV} : format attendu base64('user:password') ou JWT")
    user, _, password = decoded.partition(":")
    if not user or not password:
        raise NexusError(f"{JWT_ENV} : utilisateur ou mot de passe vide après décodage")

    body = _request(
        base + "/api/login",
        "POST",
        {
            "username": base64.b64encode(user.encode("utf-8")).decode("ascii"),
            "password": base64.b64encode(password.encode("utf-8")).decode("ascii"),
        },
        opener,
        None,
    )
    token = body.get("token") or body.get("access_token")
    if not isinstance(token, str) or not token:
        raise NexusError("POST /api/login : aucun jeton retourné (identifiants refusés ou droits insuffisants)")
    return token


class NexusClient:
    """Client minimal pour lire/écrire la config DNS Resolver et appliquer."""

    def __init__(self, base: str | None = None, dev: str | None = None, token: str | None = None, opener=None):
        self.base = (base or base_url()).rstrip("/")
        self.dev = dev or device_id()
        self.opener = opener or make_opener()
        self.token = token or authenticate(self.opener, self.base)

    def get_dnsresolver(self) -> dict[str, Any]:
        body = _request(self.base + dnsresolver_path(self.dev), "GET", None, self.opener, self.token)
        config = body.get("config")
        if not isinstance(config, dict) or not isinstance(config.get("hosts"), list):
            raise NexusError("GET services/dnsresolver : champ `config.hosts` absent ou invalide")
        return config

    def post_dnsresolver(self, config: dict[str, Any]) -> dict[str, Any]:
        return _request(self.base + dnsresolver_path(self.dev), "POST", {"config": config}, self.opener, self.token)

    def get_dirty(self) -> dict[str, Any]:
        return _request(self.base + dirty_path(self.dev), "GET", None, self.opener, self.token)

    def apply(self) -> dict[str, Any]:
        return _request(self.base + dirty_path(self.dev), "POST", {"apply": True}, self.opener, self.token)


def find_apex(config: dict[str, Any], domain: str | None = None) -> dict[str, Any]:
    """Repère l'unique entrée apex (`host == ""`), sans jamais la supprimer."""
    wanted = (domain or os.environ.get(APEX_DOMAIN_ENV, "")).strip().lower()
    candidates = [
        h for h in config.get("hosts", [])
        if isinstance(h, dict) and str(h.get("host", "")) == ""
        and (not wanted or str(h.get("domain", "")).lower() == wanted)
    ]
    if len(candidates) != 1:
        raise NexusError(f"entrée apex (`host: \"\"`) attendue unique, trouvée {len(candidates)} fois")
    return candidates[0]


def alias_key(alias: dict[str, Any]) -> tuple[str, str]:
    return (str(alias.get("host", "")).lower(), str(alias.get("domain", "")).lower())


def validate_host_label(host: str) -> str:
    label = host.strip().lower()
    if not HOST_LABEL_RE.match(label):
        raise NexusError("nom d'alias invalide : attendu une étiquette DNS (lettres, chiffres, tirets, sans point)")
    return label


def write_backup(path: Path, payload: dict[str, Any]) -> None:
    """Écrit la sauvegarde en 0600, hors dépôt, sans aucun secret."""
    path = path.expanduser()
    path.parent.mkdir(parents=True, exist_ok=True)
    data = json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True).encode("utf-8")
    fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as handle:
        handle.write(data)
    os.chmod(path, 0o600)


def read_backup(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(path.expanduser().read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise NexusError(f"sauvegarde illisible : {_clean_errmsg(str(exc))}") from None
    if not isinstance(payload, dict) or payload.get("schema") != BACKUP_SCHEMA:
        raise NexusError("sauvegarde : schéma invalide")
    config = payload.get("config")
    if not isinstance(config, dict) or not isinstance(config.get("hosts"), list):
        raise NexusError("sauvegarde : champ `config.hosts` absent ou invalide")
    if payload.get("config_sha256") != config_hash(config):
        raise NexusError("sauvegarde : empreinte `config_sha256` incohérente avec `config`")
    return payload


@contextlib.contextmanager
def write_lock():
    """Sérialise les cycles GET → POST → apply → sensors → rollback."""
    lock = os.environ.get(LOCK_FILE_ENV, "").strip()
    if not lock:
        lock = str(Path(os.environ.get("TMPDIR", "/tmp")) / "pfsense-apex-aliases.lock")
    path = Path(lock).expanduser()
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(str(path), os.O_CREAT | os.O_RDWR, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)


def resultat(sensor: str, cible: str, verdict: str, message: str, details: list[str] | None = None) -> dict[str, Any]:
    return {"sensor": sensor, "cible": cible, "verdict": verdict, "message": message, "details": details or []}


def afficher(res: dict[str, Any], fmt: str = "text") -> None:
    if fmt == "json":
        print(json.dumps({"sensors_resultats": [res]}, ensure_ascii=False, indent=2))
        return
    print(f"Sensor {res['sensor']} — {res['cible']}")
    print(f"- verdict : {res['verdict']} {res['message']}")
    for detail in res["details"]:
        print(f"  - {detail}")


def code_sortie(res: dict[str, Any], strict: bool, bloquant: bool) -> int:
    return 1 if res["verdict"] in (GAP, UNAVAILABLE) and (strict or bloquant) else 0


def add_common_args(parser) -> None:
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument("--strict", action="store_true", help="code retour 1 en cas d'écart")


def run_sensor(res_fn, sensor: str) -> int:
    """Exécute un sensor et rend son verdict en texte/JSON, sans jamais fuir de secret."""
    import argparse

    parser = argparse.ArgumentParser(description=sensor)
    add_common_args(parser)
    args = parser.parse_args()
    try:
        res = res_fn()
    except NexusError as exc:
        res = resultat(sensor, "nexus", UNAVAILABLE, str(exc))
    afficher(res, args.format)
    return 1 if res["verdict"] == UNAVAILABLE else code_sortie(res, args.strict, False)
