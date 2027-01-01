#!/usr/bin/env python3
"""Valeurs de pré-sélection d'une stack existante, lues dans sa configuration en place.

  existing_config.py --work-dir D --stack S --cible <docker-swarm|proxmox>

Lit `config.tfvars` (criticité Uptime Kuma et `kuma_enabled`, exposition, groupes Authentik, FQDN) et, sur Docker Swarm, le compose
(réseau Traefik, Valkey). L'authentification et la base de données ne sont pas lues ici.

Sortie JSON : `sections` (prêtes à recopier dans `preselection.json`) et `non_lues` (section -> motif).
Valeur absente, multiple ou hors des valeurs admises : aucune proposition. Seules des valeurs admises
sont émises, aucune autre variable n'est affichée. Code retour : 0 ; 2 si la stack est introuvable.

Parsing statique. Python >= 3.9, bibliothèque standard.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "sensors"))

from sensorlib.decisions import contract_values  # noqa: E402
from sensorlib.environnement import DOMAIN_VAR, homelab_domain, traefik_networks  # noqa: E402
from sensorlib.groups import authentik_groups  # noqa: E402
from sensorlib.parametres import check_fqdn  # noqa: E402
from sensorlib.yamlmini import _strip_inline_comment  # noqa: E402
from stack_detection import SERVICE_RE, locate  # noqa: E402

SWARM, PROXMOX = "docker-swarm", "proxmox"
TFVARS_DIRS = {SWARM: "terraform/swarm", PROXMOX: "terraform/services"}
NETWORK_RE = re.compile(r"traefik\.swarm\.network\s*[=:]\s*[\"']?([^\s\"',\]]+)")
# Connexion à Valkey ou Redis : image, URL, hôte ou nom de service. Les variables sont lues ligne par ligne :
# aucun motif ne recule sur une longue entrée.
VALKEY_RE = re.compile(
    r"(?im)^[ \t]*image[ \t]*:[ \t]*[\"']?(?:[^\s\"']*/)?(?:redis|valkey)(?:[:@][^\s\"']*)?[\"']?[ \t]*$"
    r"|\b(?:redis|valkey)s?://"
    r"|[:=][ \t]*[\"']?(?:redis|valkey)[\"']?[ \t]*$"
    r"|^  (?:redis|valkey)[ \t]*:[ \t]*$")
VARIABLE_RE = re.compile(r"(?i)[ \t]*(?:-[ \t]*)?[\"']?([A-Z0-9_]+)[\"']?[ \t]*[:=](.*)")
NEGATION_RE = re.compile(r"(?i)(?<![A-Z0-9])(?:NO|SKIP|WITHOUT)_|DISABLE")
FALSE_VALUES = {"", "false", "0", "no", "n", "off", "disabled", "none", "null", "~"}
# Chaîne ou bloc non fermé : consommé d'un seul tenant, sinon le temps croît avec le carré de la longueur.
HCL_RE = re.compile(r'("(?:\\.|[^"\\\n])*"?)|/\*(?:.*?\*/|(.*))|(?:#|//)[^\n]*', re.S)
MAX_BYTES = 1_000_000  # au-delà : fichier non lu
SERVICE_URL_RE = re.compile(r"^[ \t]*service_url\s*=\s*\[", re.M)
URL_HOST_RE = re.compile(r"https?://([^/\"'\s:]+)")


def _read(work: Path, rel: str) -> str | None:
    """Texte sans commentaires ; None si absent, illisible, hors de `work` ou commentaire non fermé."""
    path = (work / rel).resolve()
    if work.resolve() not in path.parents or not path.is_file() or path.stat().st_size > MAX_BYTES:
        return None
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    if not rel.endswith(".tfvars"):
        return "\n".join(_strip_inline_comment(ln) for ln in text.splitlines())
    unclosed = []

    def clean(match: re.Match) -> str:
        unclosed.extend([True] if match.group(2) is not None else [])
        return match.group(1) or ""

    text = HCL_RE.sub(clean, text)
    return None if unclosed else text


def uses_valkey(text: str) -> bool:
    """Connexion reconnue ; une variable niée, vide ou fausse ne compte pas."""
    if VALKEY_RE.search(text):
        return True
    for line in text.splitlines():
        m = VARIABLE_RE.match(line)
        if not m:
            continue
        name, value = m.group(1), m.group(2).strip().strip("\"'").strip()
        upper = name.upper()
        if ("REDIS" in upper or "VALKEY" in upper) and not NEGATION_RE.search(name) and value.lower() not in FALSE_VALUES:
            return True
    return False


def _single(values: list[str], allowed: set[str] | None) -> tuple[str | None, str]:
    found = set(values)
    if not found:
        return None, "valeur absente"
    if len(found) > 1:
        return None, "plusieurs valeurs"
    value = found.pop()
    if allowed is None or value not in allowed:
        return None, "valeur hors des valeurs admises"
    return value, ""


def _scalar(text: str, key: str) -> list[str]:
    return re.findall(rf'^[ \t]*{key}[ \t]*=[ \t]*"([^"\n]*)"', text, re.M)


def _number(text: str, key: str) -> list[str]:
    return re.findall(rf'^[ \t]*{key}[ \t]*=[ \t]*([0-9]{{1,2}})[ \t]*$', text, re.M)


def _declared(text: str, key: str) -> bool:
    return re.search(rf'^[ \t]*{key}[ \t]*=', text, re.M) is not None


def _fqdns(text: str) -> list[str]:
    start = SERVICE_URL_RE.search(text)
    end = text.find("]", start.end()) if start else -1
    return URL_HOST_RE.findall(text[start.end():end]) if end >= 0 else []


def _valid_fqdn(value: str) -> bool:
    gaps: list[str] = []
    missing: list[str] = []
    check_fqdn(value, gaps, missing)
    return not gaps and not missing


def read(work: Path, stack: str, target: str) -> dict | None:
    found = [rel for rel, _ in locate(work, stack)]
    tf_dir = f"{TFVARS_DIRS[target]}/{stack}"
    composes = [rel for rel in found if rel.startswith("docker/stacks/")] if target == SWARM else []
    if tf_dir not in found and not composes:
        return None
    sections: dict[str, dict] = {}
    unread: dict[str, str] = {}

    def keep(name: str, value: str | None, reason: str, source: str) -> None:
        if value is None:
            unread[name] = reason
        else:
            sections[name] = {"recommande": value, "deduit": True, "justification": "configuration actuelle",
                              "source": source}

    tf_rel = f"{tf_dir}/config.tfvars"
    tfvars = _read(work, tf_rel) if tf_dir in found else None
    names = ["kuma", "fqdn", "exposition"] + (["main_group", "groupe_additionnel"] if target == SWARM else [])
    if target != SWARM:
        sections.update({name: {"sans_objet": "cible non Docker Swarm"} for name in ("main_group", "groupe_additionnel")})
    if tfvars is None:
        unread.update({name: f"{tf_rel} absent ou illisible" for name in names})
    else:
        if set(re.findall(r'^[ \t]*kuma_enabled[ \t]*=[ \t]*(true|false)[ \t]*$', tfvars, re.M)) == {"false"}:
            sections["kuma"] = {"sans_objet": f"kuma_enabled = false : configuration en place ({tf_rel})"}
        else:
            keep("kuma", *_single(_scalar(tfvars, "kuma_level"), contract_values("kuma-level-preselection")), tf_rel)
        # Variable absente : le module ne crée aucun CNAME (défaut 0). Déclarée mais illisible : aucune proposition.
        found_dns = _number(tfvars, "cloudflare_dns_nb")
        if not found_dns and not _declared(tfvars, "cloudflare_dns_nb"):
            found_dns = ["0"]
        keep("exposition", *_single(found_dns, set(found_dns)), tf_rel)
        hosts = set(_fqdns(tfvars))
        if homelab_domain() is None:
            unread["fqdn"] = f"domaine du homelab absent ({DOMAIN_VAR})"
        else:
            keep("fqdn", *_single(list(hosts), {h for h in hosts if _valid_fqdn(h)}), tf_rel)
        if target == SWARM:
            groups = authentik_groups()
            keep("main_group", *_single(_scalar(tfvars, "main_group"), groups), tf_rel)
            extra = _scalar(tfvars, "oauth_additionnal_mapping")
            value, reason = _single(extra, groups)
            if extra and value is None:
                unread["groupe_additionnel"] = reason
            else:
                sections["groupe_additionnel"] = {"propositions": [value] if value else [],
                                                  "justification": "configuration actuelle", "source": tf_rel}

    if target == SWARM:
        texts = [_read(work, rel) for rel in composes]
        if len(composes) != 1 or texts[0] is None:
            reason = "plusieurs compose" if len(composes) > 1 else "compose absent ou illisible"
            unread.update({"reseau": reason, "valkey": reason})
        else:
            keep("reseau", *_single(NETWORK_RE.findall(texts[0]), traefik_networks()), composes[0])
            keep("valkey", "true" if uses_valkey(texts[0]) else None, "non déterminé", composes[0])
    return {"stack": stack, "cible": target, "sections": sections, "non_lues": unread}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--work-dir", required=True, type=Path, help="${WORK_DIRECTORY}")
    ap.add_argument("--stack", required=True, help="nom de la stack")
    ap.add_argument("--cible", required=True, choices=(SWARM, PROXMOX))
    args = ap.parse_args(argv)
    out = read(args.work_dir, args.stack, args.cible) if SERVICE_RE.fullmatch(args.stack) else None
    if out is None:
        print("stack introuvable ou nom invalide : aucune valeur lue", file=sys.stderr)
        return 2
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
