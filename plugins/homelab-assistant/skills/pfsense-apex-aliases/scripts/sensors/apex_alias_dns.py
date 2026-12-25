#!/usr/bin/env python3
"""Sensor `apex-alias-dns` (advisory par défaut, rendu bloquant par `--dns-strict`).

Interroge directement le résolveur du firewall (UDP/53, stdlib uniquement) pour
confirmer que `<alias>.<domaine>` pointe vers l'IP de l'apex après un ajout, ou
ne pointe plus vers cette IP après une suppression.

Advisory par défaut : le cache DNS client/Unbound et une délégation amont peuvent
retarder la disparition d'un enregistrement. Le sensor `apex-alias-state` reste le
contrat bloquant ; `--dns-strict` élève ce sensor au rang de bloquant si désiré.
"""

from __future__ import annotations

import argparse
import os
import random
import socket
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _nexus as nx  # noqa: E402

SENSOR = "apex-alias-dns"
MAX_CNAME = 5
DNS_TIMEOUT = 2.0


def _encode_name(name: str) -> bytes:
    out = bytearray()
    for label in name.strip(".").split("."):
        raw = label.encode("idna")
        out.append(len(raw))
        out.extend(raw)
    out.append(0)
    return bytes(out)


def _decode_name(message: bytes, offset: int) -> tuple[str, int]:
    labels: list[str] = []
    seen: set[int] = set()
    cursor = offset
    end = None
    while True:
        if cursor >= len(message) or cursor in seen:
            raise ValueError("nom DNS mal formé ou boucle de pointeurs")
        seen.add(cursor)
        length = message[cursor]
        if length == 0:
            cursor += 1
            break
        if length & 0xC0 == 0xC0:
            if cursor + 1 >= len(message):
                raise ValueError("pointeur DNS tronqué")
            pointer = ((length & 0x3F) << 8) | message[cursor + 1]
            if end is None:
                end = cursor + 2
            cursor = pointer
            continue
        if length & 0xC0:
            raise ValueError("étiquette DNS invalide")
        cursor += 1
        labels.append(message[cursor:cursor + length].decode("ascii", errors="replace"))
        cursor += length
    return ".".join(labels), (end if end is not None else cursor)


def _parse_response(message: bytes, ident: int) -> tuple[list[str], str | None]:
    """Extrait les enregistrements A et un éventuel CNAME d'une réponse DNS."""
    if len(message) < 12 or struct.unpack("!H", message[:2])[0] != ident:
        raise nx.NexusError("réponse DNS invalide ou identifiant différent")
    _, flags, qdcount, ancount, _, _ = struct.unpack("!HHHHHH", message[:12])
    if flags & 0x8000 == 0:
        raise nx.NexusError("réponse DNS tronquée ou non valide")
    offset = 12
    for _ in range(qdcount):
        _, offset = _decode_name(message, offset)
        offset += 4
    ips: list[str] = []
    cname = None
    for _ in range(ancount):
        _, offset = _decode_name(message, offset)
        if offset + 10 > len(message):
            break
        rtype, _, _, rdlength = struct.unpack("!HHIH", message[offset:offset + 10])
        offset += 10
        rdata_start = offset
        rdata = message[offset:offset + rdlength]
        offset += rdlength
        if rtype == 1 and rdlength == 4:
            ips.append(socket.inet_ntoa(rdata))
        elif rtype == 5:
            cname, _ = _decode_name(message, rdata_start)
    return sorted(set(ips)), cname


def query_a(server: str, fqdn: str, timeout: float = DNS_TIMEOUT) -> list[str]:
    """Requête A UDP minimale, avec suivi des CNAME (max 5)."""
    current = fqdn.strip(".")
    ips: list[str] = []
    for _ in range(MAX_CNAME + 1):
        ident = random.randint(0, 0xFFFF)
        header = struct.pack("!HHHHHH", ident, 0x0100, 1, 0, 0, 0)
        query = header + _encode_name(current) + struct.pack("!HH", 1, 1)
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.settimeout(timeout)
            try:
                sock.sendto(query, (server, 53))
                message, _ = sock.recvfrom(4096)
            except (OSError, socket.timeout) as exc:
                raise nx.NexusError(f"requête DNS impossible vers {server}:53 : {type(exc).__name__}") from None
        answers, cname = _parse_response(message, ident)
        ips.extend(answers)
        if cname:
            current = cname
            continue
        return sorted(set(ips))
    raise nx.NexusError(f"chaîne CNAME trop longue pour {fqdn}")


def evaluer(answers: list[str], expect: str, apex_ip: str, fqdn: str, server: str) -> dict:
    expected = apex_ip.strip()
    hits = expected in answers
    details = [f"résolu via {server}:53 → {', '.join(answers) if answers else 'aucune réponse A'}", f"ip_apex={expected}"]
    if expect == "present":
        verdict = nx.OK if hits else nx.GAP
        message = "résolution conforme à l'ajout" if hits else "l'IP de l'apex n'est pas résolue pour cet alias"
    else:
        verdict = nx.GAP if hits else nx.OK
        message = "alias ne résout plus vers l'IP de l'apex" if not hits else "l'alias résout encore vers l'IP de l'apex"
        details.append("cache DNS / résolution amont possible : vérifier avec `dig @<firewall> <fqdn>` avant rollback")
    return nx.resultat(SENSOR, fqdn, verdict, message, details)


def main() -> int:
    parser = argparse.ArgumentParser(description="Sensor DNS : résolution de l'alias apex")
    parser.add_argument("--host", required=True)
    parser.add_argument("--domain", required=True)
    parser.add_argument("--ip", required=True, help="IP attendue de l'entrée apex")
    parser.add_argument("--expect", choices=("present", "absent"), required=True)
    parser.add_argument("--dns-server", default=None, help="serveur DNS (défaut : hôte de PFSENSE_NEXUS_URL)")
    parser.add_argument("--blocking", action="store_true", help="rendre le sensor bloquant")
    nx.add_common_args(parser)
    args = parser.parse_args()

    server = args.dns_server or os.environ.get(nx.DNS_SERVER_ENV, "").strip()
    if not server:
        try:
            from urllib.parse import urlsplit
            server = urlsplit(nx.base_url()).hostname or ""
        except nx.NexusError as exc:
            nx.afficher(nx.resultat(SENSOR, "dns", nx.UNAVAILABLE, str(exc)), args.format)
            return 1
    if not server:
        nx.afficher(nx.resultat(SENSOR, "dns", nx.UNAVAILABLE, "serveur DNS indéterminé"), args.format)
        return 1

    fqdn = f"{args.host}.{args.domain}".lower()
    try:
        answers = query_a(server, fqdn)
        res = evaluer(answers, args.expect, args.ip, fqdn, server)
    except nx.NexusError as exc:
        res = nx.resultat(SENSOR, fqdn, nx.UNAVAILABLE, str(exc))

    nx.afficher(res, args.format)
    return 1 if res["verdict"] == nx.UNAVAILABLE else nx.code_sortie(res, args.strict, args.blocking)


if __name__ == "__main__":
    sys.exit(main())
