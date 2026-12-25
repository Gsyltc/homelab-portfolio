#!/usr/bin/env python3
"""Ajout / suppression d'aliases sur l'entrée apex du DNS Resolver Nexus (pfSense+).

Séquence sûre : authentification `PFSENSE_JWT` → sauvegarde préalable de `config`
→ read-modify-write sur les seuls `aliases` de l'entrée apex → `apply` → sensors
déterministes → rollback automatique si un sensor bloquant échoue.

Variables d'environnement (aucun secret codé en dur ni affiché) :
  PFSENSE_NEXUS_URL   requis, ex. https://<firewall>:8443
  PFSENSE_JWT         requis, base64('user:password') ou JWT Bearer existant
  PFSENSE_DEVICE_ID   optionnel, défaut `localhost`
  PFSENSE_APEX_DOMAIN optionnel, auto-détecté via `host == ""`
  PFSENSE_TLS_CA      optionnel, bundle CA du firewall (self-signed)
  PFSENSE_TLS_INSECURE=1 optionnel, désactive la vérification TLS (à éviter)
  PFSENSE_LOCK_FILE   optionnel, verrou de sérialisation des écritures
  PFSENSE_DNS_SERVER  optionnel, serveur DNS pour le sensor `apex-alias-dns`

Codes de sortie : 0 = succès ; 1 = opération échouée mais rollback confirmé ;
2 = échec du rollback (intervention humaine requise) ; 3 = erreur avant écriture.
"""

from __future__ import annotations

import argparse
import copy
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent / "sensors"))
import _nexus as nx  # noqa: E402
import apex_alias_dns as dns_sensor  # noqa: E402
import apex_alias_state as state_sensor  # noqa: E402
import apex_config_backup as backup_sensor  # noqa: E402

DEFAULT_BACKUP_DIR = Path.home() / ".local" / "share" / "pfsense-apex-aliases" / "backups"


class OperationError(Exception):
    """Échec d'une étape d'écriture ou d'application, avant ou pendant le rollback."""


def apply_operation(
    config: dict[str, Any],
    host: str,
    domain: str,
    description: str,
    operation: str,
    apex_domain: str | None = None,
) -> tuple[dict[str, Any], bool]:
    """Calcule la config cible ; retourne (config, modifiée). Ne mute pas `config`."""
    label = nx.validate_host_label(host)
    key = (label, domain.strip().lower())
    result = copy.deepcopy(config)
    apex = nx.find_apex(result, apex_domain)
    aliases = apex.setdefault("aliases", [])
    if not isinstance(aliases, list):
        raise nx.NexusError("`aliases` de l'entrée apex invalide")

    existing = [a for a in aliases if isinstance(a, dict) and nx.alias_key(a) == key]
    if operation == "add":
        if existing:
            return result, False
        aliases.append({"host": label, "domain": domain.strip().lower(), "description": description.strip()})
        return result, True
    if operation == "delete":
        if not existing:
            return result, False
        apex["aliases"] = [a for a in aliases if not (isinstance(a, dict) and nx.alias_key(a) == key)]
        return result, True
    raise nx.NexusError("opération inconnue")


def make_backup_payload(client: nx.NexusClient, config: dict[str, Any], apex_domain: str) -> dict[str, Any]:
    host_part = urlsplit(client.base).netloc
    return {
        "schema": nx.BACKUP_SCHEMA,
        "created_at_utc": nx.now_utc(),
        "nexus_host": host_part,
        "device_id": client.dev,
        "apex_domain": apex_domain,
        "config_sha256": nx.config_hash(config),
        "config": config,
    }


def default_backup_path() -> Path:
    directory = Path(os.environ.get("PFSENSE_BACKUP_DIR", str(DEFAULT_BACKUP_DIR))).expanduser()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return directory / f"dnsresolver-backup-{stamp}.json"


def _write_and_apply(client: nx.NexusClient, config: dict[str, Any], step: str) -> None:
    try:
        client.post_dnsresolver(config)
    except nx.NexusError as exc:
        raise OperationError(f"{step} : POST services/dnsresolver échoué ({exc})") from None
    try:
        client.apply()
    except nx.NexusError as exc:
        raise OperationError(f"{step} : POST system/config/dirty apply échoué ({exc})") from None


def _state_check(client: nx.NexusClient, backup_config: dict[str, Any], host: str, domain: str, expect: str) -> dict:
    return state_sensor.evaluer(
        client.get_dnsresolver(), client.get_dirty(), backup_config, host, domain, expect,
        apex_domain=None, check_dirty=True,
    )


def _dns_check(client: nx.NexusClient, apex: dict[str, Any], host: str, domain: str, expect: str, strict: bool) -> dict | None:
    server = os.environ.get(nx.DNS_SERVER_ENV, "").strip() or urlsplit(client.base).hostname
    if not server:
        return None
    fqdn = f"{host}.{domain}".lower()
    try:
        answers = dns_sensor.query_a(server, fqdn)
        return dns_sensor.evaluar(answers, expect, str(apex.get("ip", "")), fqdn, server)
    except nx.NexusError as exc:
        return nx.resultat(dns_sensor.SENSOR, fqdn, nx.UNAVAILABLE, str(exc))


def _emit(report: dict[str, Any], fmt: str) -> None:
    if fmt == "json":
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return
    print(f"Opération : {report['operation']} | alias : {report['alias']} | résultat : {report['status']}")
    for res in report["sensors"]:
        nx.afficher(res)
    if report.get("backup_file"):
        print(f"Sauvegarde : {report['backup_file']}")
    if report.get("rollback"):
        print(f"Rollback : {report['rollback']}")
    if report.get("message"):
        print(f"Détail : {report['message']}")


def _run_change(args, operation: str) -> int:
    label = nx.validate_host_label(args.host)
    backup_path = Path(args.backup_file).expanduser() if args.backup_file else default_backup_path()
    expect = "present" if operation == "add" else "absent"
    rollback_expect = "absent" if operation == "add" else "present"
    report = {
        "operation": operation,
        "alias": label,
        "status": "",
        "sensors": [],
        "backup_file": str(backup_path),
        "rollback": None,
        "message": "",
    }

    with nx.write_lock():
        try:
            client = nx.NexusClient()
            config = client.get_dnsresolver()
        except nx.NexusError as exc:
            report.update(status="indisponible", message=str(exc))
            _emit(report, args.format)
            return 3

        apex = nx.find_apex(config, None)
        domain = (args.domain or apex.get("domain", "")).strip().lower()
        report["alias"] = f"{label}.{domain}"
        if not domain:
            report.update(status="indisponible", message="domaine apex indéterminé")
            _emit(report, args.format)
            return 3

        try:
            desired, changed = apply_operation(config, label, domain, args.description, operation, apex_domain=apex.get("domain"))
        except nx.NexusError as exc:
            report.update(status="refusé", message=str(exc))
            _emit(report, args.format)
            return 3

        if args.dry_run:
            report.update(status="dry-run", message=f"modification={'oui' if changed else 'non'} (aucune écriture)")
            _emit(report, args.format)
            return 0

        if not changed:
            baseline = config
            check = _state_check(client, baseline, label, domain, expect)
            report["sensors"].append(check)
            if args.dns_check:
                dns_res = _dns_check(client, apex, label, domain, expect, args.dns_strict)
                if dns_res:
                    report["sensors"].append(dns_res)
            blocking_bad = [r for r in report["sensors"] if r["verdict"] in (nx.GAP, nx.UNAVAILABLE)
                            and (r["sensor"] == state_sensor.SENSOR or (args.dns_strict and r["sensor"] == dns_sensor.SENSOR))]
            report["status"] = "déjà-en-état" if not blocking_bad else "indisponible"
            _emit(report, args.format)
            return 0 if not blocking_bad else 1

        # 1) Sauvegarde préalable obligatoire + sensor bloquant.
        try:
            nx.write_backup(backup_path, make_backup_payload(client, config, apex.get("domain", "")))
            backup_check = backup_sensor.evaluer(str(backup_path), client=client, live=False)
        except nx.NexusError as exc:
            report.update(status="refusé", message=f"sauvegarde impossible : {exc}")
            _emit(report, args.format)
            return 3
        report["sensors"].append(backup_check)
        if backup_check["verdict"] != nx.OK:
            report.update(status="refusé", message="sensor apex-config-backup non conforme, aucune écriture effectuée")
            _emit(report, args.format)
            return 3

        # 2) Écriture + apply + sensors bloquants ; rollback sur écart.
        try:
            _write_and_apply(client, desired, "application")
            post_check = _state_check(client, config, label, domain, expect)
            report["sensors"].append(post_check)
            if args.dns_check:
                dns_res = _dns_check(client, apex, label, domain, expect, args.dns_strict)
                if dns_res:
                    report["sensors"].append(dns_res)
            blocking_bad = [r for r in report["sensors"] if r["sensor"] != backup_sensor.SENSOR
                            and r["verdict"] in (nx.GAP, nx.UNAVAILABLE)
                            and (r["sensor"] == state_sensor.SENSOR or args.dns_strict)]
            if blocking_bad:
                raise OperationError("sensor bloquant en écart après écriture")
        except (OperationError, nx.NexusError) as exc:
            report["message"] = str(exc)
            try:
                _write_and_apply(client, config, "rollback")
                rb_check = _state_check(client, config, label, domain, rollback_expect)
                report["sensors"].append(rb_check)
                if rb_check["verdict"] != nx.OK:
                    raise OperationError("sensor post-rollback non conforme")
                report["rollback"] = "config restaurée et vérifiée"
                report["status"] = "échec-avec-rollback"
                _emit(report, args.format)
                return 1
            except (OperationError, nx.NexusError) as rb_exc:
                report["rollback"] = f"ÉCHEC : {rb_exc} — intervention humaine requise (backup : {backup_path})"
                report["status"] = "rollback-en-échec"
                _emit(report, args.format)
                return 2

        report["status"] = "ok"
        _emit(report, args.format)
        return 0


def _run_rollback(args) -> int:
    try:
        backup = nx.read_backup(Path(args.backup_file))
        client = nx.NexusClient()
        _write_and_apply(client, backup["config"], "rollback")
        current = client.get_dnsresolver()
        dirty = client.get_dirty()
    except (nx.NexusError, OperationError) as exc:
        _emit({"operation": "rollback", "alias": "-", "status": "rollback-en-échec",
               "sensors": [], "message": f"{exc} — intervention humaine requise (backup : {args.backup_file})"}, args.format)
        return 2
    restored = nx.config_hash(current) == backup["config_sha256"]
    subsystems = dirty.get("dirty_subsystems") or {}
    ok = restored and not subsystems
    res = nx.resultat(
        "apex-rollback", "dnsresolver", nx.OK if ok else nx.GAP,
        "configuration restaurée à l'identique" if ok else "restauration incomplète",
        [f"config_sha256={'identique' if restored else 'différent'}", f"dirty_subsystems={sorted(subsystems.keys())}"],
    )
    _emit({"operation": "rollback", "alias": "-", "status": "ok" if ok else "échec", "sensors": [res], "message": ""}, args.format)
    return 0 if ok else 2


def _run_verify(args) -> int:
    expect = args.expect
    client = nx.NexusClient()
    current = client.get_dnsresolver()
    baseline = nx.read_backup(Path(args.backup_file))["config"] if args.backup_file else current
    apex = nx.find_apex(current, None)
    domain = (args.domain or apex.get("domain", "")).strip().lower()
    label = nx.validate_host_label(args.host)
    sensors = [_state_check(client, baseline, label, domain, expect)]
    if args.dns_check:
        dns_res = _dns_check(client, apex, label, domain, expect, args.dns_strict)
        if dns_res:
            sensors.append(dns_res)
    bad = [r for r in sensors if r["verdict"] in (nx.GAP, nx.UNAVAILABLE)
           and (r["sensor"] == state_sensor.SENSOR or args.dns_strict)]
    _emit({"operation": "verify", "alias": f"{label}.{domain}", "status": "ok" if not bad else "écart",
           "sensors": sensors, "message": ""}, args.format)
    return 0 if not bad else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Gestion des aliases de l'entrée apex DNS Resolver (Nexus)")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    sub = parser.add_subparsers(dest="command", required=True)

    for name in ("add", "delete", "verify"):
        p = sub.add_parser(name)
        p.add_argument("--host", required=True, help="étiquette du sous-domaine (ex. firefly)")
        p.add_argument("--domain", default=None, help="domaine de l'alias (défaut : domaine de l'apex)")
        p.add_argument("--description", default="", help="description de l'alias (ajout uniquement)")
        p.add_argument("--dns-check", action="store_true", help="ajouter le sensor DNS advisories")
        p.add_argument("--dns-strict", action="store_true", help="rendre le sensor DNS bloquant (implique --dns-check)")
        if name == "verify":
            p.add_argument("--expect", choices=("present", "absent"), required=True)
            p.add_argument("--backup-file", default=None)
        else:
            p.add_argument("--backup-file", default=None, help="chemin de la sauvegarde (défaut : répertoire privé)")
        if name == "add":
            p.add_argument("--dry-run", action="store_true")

    p_backup = sub.add_parser("backup")
    p_backup.add_argument("--backup-file", default=None)

    p_rb = sub.add_parser("rollback")
    p_rb.add_argument("--backup-file", required=True)

    args = parser.parse_args()
    if getattr(args, "dns_strict", False):
        args.dns_check = True
    try:
        if args.command in ("add", "delete"):
            return _run_change(args, args.command)
        if args.command == "verify":
            return _run_verify(args)
        if args.command == "rollback":
            return _run_rollback(args)
        if args.command == "backup":
            client = nx.NexusClient()
            config = client.get_dnsresolver()
            apex = nx.find_apex(config, None)
            path = Path(args.backup_file).expanduser() if args.backup_file else default_backup_path()
            nx.write_backup(path, make_backup_payload(client, config, apex.get("domain", "")))
            res = backup_sensor.evaluer(str(path), client=client, live=True)
            nx.afficher(res, args.format)
            return 0 if res["verdict"] == nx.OK else 3
    except nx.NexusError as exc:
        print(f"Erreur : {exc}", file=sys.stderr)
        return 3
    except OperationError as exc:
        print(f"Erreur : {exc}", file=sys.stderr)
        return 2
    return 3


if __name__ == "__main__":
    sys.exit(main())
