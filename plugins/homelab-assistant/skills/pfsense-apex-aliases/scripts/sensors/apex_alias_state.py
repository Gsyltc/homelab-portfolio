#!/usr/bin/env python3
"""Sensor `apex-alias-state` (bloquant, post-écriture et post-rollback).

Constate sur la config Nexus courante que :
- l'alias cible est présent (ajout) ou absent (suppression) de l'entrée apex ;
- l'entrée apex (host/domain/ip/descr) et tous les autres overrides/aliases sont intacts ;
- le DNS Resolver reste activé et `dirty_subsystems` est vide après `apply`.

Lecture seule : aucun appel POST. Un `⚠️` ou `⛔` déclenche le rollback dans
`scripts/pfsense_apex_aliases.py`.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _nexus as nx  # noqa: E402

SENSOR = "apex-alias-state"


def _norm_list(items: Any) -> list[str]:
    if not isinstance(items, list):
        return []
    return sorted(nx.canonical_sha256(x) for x in items if isinstance(x, dict))


def evaluer(
    config: dict[str, Any],
    dirty: dict[str, Any] | None,
    backup_config: dict[str, Any],
    host: str,
    domain: str | None,
    expect: str,
    apex_domain: str | None = None,
    check_dirty: bool = True,
) -> dict:
    details: list[str] = []
    ecarts: list[str] = []
    key = (host.strip().lower(), (domain or "").strip().lower())

    enable = config.get("enable")
    if enable is not None and enable is not True and enable != "yes":
        ecarts.append("DNS Resolver désactivé (enable != true)")

    try:
        apex = nx.find_apex(config, apex_domain)
        backup_apex = nx.find_apex(backup_config, apex_domain)
    except nx.NexusError as exc:
        return nx.resultat(SENSOR, "dnsresolver", nx.GAP, str(exc))

    # Périmètre : aliases de l'entrée apex uniquement.
    for field in ("host", "domain", "ip", "descr"):
        if apex.get(field) != backup_apex.get(field):
            ecarts.append(f"apex.{field} modifié par l'opération")
    if len(config.get("hosts", [])) != len(backup_config.get("hosts", [])):
        ecarts.append("nombre d'entrées config.hosts modifié")

    aliases = apex.get("aliases", [])
    backup_aliases = backup_apex.get("aliases", [])
    if not isinstance(aliases, list) or not isinstance(backup_aliases, list):
        return nx.resultat(SENSOR, "dnsresolver", nx.GAP, "`aliases` absent ou invalide sur l'entrée apex")

    matches = [a for a in aliases if isinstance(a, dict) and nx.alias_key(a) == key]
    if expect == "present":
        if len(matches) != 1:
            ecarts.append(f"alias {host} attendu présent : {len(matches)} occurrence(s)")
        details.append(f"alias présent ({len(aliases)} aliases sur l'apex)")
    elif expect == "absent":
        if matches:
            ecarts.append(f"alias {host} attendu absent : {len(matches)} occurrence(s) restante(s)")
        details.append(f"alias absent ({len(aliases)} aliases sur l'apex)")
    else:
        return nx.resultat(SENSOR, "dnsresolver", nx.GAP, "expect invalide (attendu present|absent)")

    others_now = _norm_list([a for a in aliases if not (isinstance(a, dict) and nx.alias_key(a) == key)])
    others_before = _norm_list([a for a in backup_aliases if not (isinstance(a, dict) and nx.alias_key(a) == key)])
    if others_now != others_before:
        ecarts.append("d'autres aliases de l'apex ont été modifiés")

    other_hosts_now = _norm_list([h for h in config.get("hosts", []) if h is not apex])
    other_hosts_before = _norm_list([h for h in backup_config.get("hosts", []) if h is not backup_apex])
    if other_hosts_now != other_hosts_before:
        ecarts.append("d'autres host overrides ont été modifiés")

    if check_dirty:
        if dirty is None:
            ecarts.append("GET system/config/dirty non disponible")
        else:
            subsystems = dirty.get("dirty_subsystems") or {}
            if subsystems:
                ecarts.append(f"dirty_subsystems non vide : {sorted(subsystems.keys())}")
            else:
                details.append("dirty_subsystems vide (apply effectif)")

    verdict = nx.GAP if ecarts else nx.OK
    message = "état conforme à l'opération demandée" if verdict == nx.OK else f"{len(ecarts)} écart(s) détecté(s)"
    return nx.resultat(SENSOR, f"apex:{host}", verdict, message, details + ecarts)


def main() -> int:
    parser = argparse.ArgumentParser(description="Sensor post-écriture : état de l'alias apex")
    parser.add_argument("--host", required=True)
    parser.add_argument("--domain", default=None)
    parser.add_argument("--expect", choices=("present", "absent"), required=True)
    parser.add_argument("--backup-file", required=True)
    parser.add_argument("--apex-domain", default=None)
    parser.add_argument("--snapshot", default=None, help="fichier JSON de config (mode hors ligne / tests)")
    nx.add_common_args(parser)
    args = parser.parse_args()

    try:
        backup = nx.read_backup(Path(args.backup_file))
        if args.snapshot:
            raw = json.loads(Path(args.snapshot).expanduser().read_text(encoding="utf-8"))
            config = raw.get("config", raw)
            dirty = None
        else:
            client = nx.NexusClient()
            config = client.get_dnsresolver()
            dirty = client.get_dirty()
        res = evaluer(
            config, dirty, backup["config"], args.host, args.domain, args.expect,
            apex_domain=args.apex_domain, check_dirty=not bool(args.snapshot),
        )
    except (nx.NexusError, OSError, json.JSONDecodeError) as exc:
        res = nx.resultat(SENSOR, f"apex:{args.host}", nx.UNAVAILABLE, str(exc))

    nx.afficher(res, args.format)
    return 1 if res["verdict"] == nx.UNAVAILABLE else nx.code_sortie(res, args.strict, True)


if __name__ == "__main__":
    sys.exit(main())
