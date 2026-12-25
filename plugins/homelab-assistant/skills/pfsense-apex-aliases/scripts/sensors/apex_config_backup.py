#!/usr/bin/env python3
"""Sensor `apex-config-backup` (bloquant, pré-écriture).

Vérifie qu'une sauvegarde de `config` du DNS Resolver existe, est intègre
(schéma + empreinte) et, avec `--live`, correspond à l'état courant du firewall.
Lecture seule : aucun appel POST.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _nexus as nx  # noqa: E402

SENSOR = "apex-config-backup"


def evaluer(backup_path: str, client=None, live: bool = False, domain: str | None = None) -> dict:
    details: list[str] = []
    try:
        backup = nx.read_backup(Path(backup_path))
    except nx.NexusError as exc:
        return nx.resultat(SENSOR, "sauvegarde", nx.UNAVAILABLE, str(exc))

    config = backup["config"]
    try:
        apex = nx.find_apex(config, domain)
    except nx.NexusError as exc:
        return nx.resultat(SENSOR, "sauvegarde", nx.GAP, str(exc))

    details.append(f"config_sha256={backup['config_sha256'][:12]}… ; aliases={len(apex.get('aliases', []))}")

    if live:
        try:
            current = (client or nx.NexusClient()).get_dnsresolver()
        except nx.NexusError as exc:
            return nx.resultat(SENSOR, "nexus", nx.UNAVAILABLE, str(exc), details)
        if nx.config_hash(current) != backup["config_sha256"]:
            details.append("la config courante diffère de la sauvegarde (écriture concurrente ou sauvegarde périmée)")
            return nx.resultat(SENSOR, "sauvegarde", nx.GAP, "sauvegarde non alignée sur l'état courant", details)
        details.append("sauvegarde alignée sur l'état courant (GET)")

    return nx.resultat(SENSOR, "sauvegarde", nx.OK, "sauvegarde intègre et utilisable pour rollback", details)


def main() -> int:
    parser = argparse.ArgumentParser(description="Sensor pré-écriture : sauvegarde de configuration")
    parser.add_argument("--backup-file", required=True)
    parser.add_argument("--live", action="store_true", help="comparer aussi l'empreinte avec le GET courant")
    parser.add_argument("--domain", default=None, help="domaine apex attendu (défaut : PFSENSE_APEX_DOMAIN ou auto)")
    nx.add_common_args(parser)
    args = parser.parse_args()
    res = evaluer(args.backup_file, live=args.live, domain=args.domain)
    nx.afficher(res, args.format)
    return 1 if res["verdict"] == nx.UNAVAILABLE else nx.code_sortie(res, args.strict, True)


if __name__ == "__main__":
    sys.exit(main())
