#!/usr/bin/env python3
"""Sensor `version-impact-checks` : applique `homelab/sensors/sensors/version-impact-checks.md`.

Constate les contrôles déterministes de l'analyse d'impact de version, avant et indépendamment de Laya, sur les notes
de chaque version traversée : `rupture_declaree` (regex `preuve` du contrat `version-impact`), `impact_securite`
(identifiant CVE ou GHSA), `variable_env` (diff du fichier déclaratif amont), suffixe de pré-version de la version
visée, source introuvable, vide ou tronquée. Émet le fait (`halt = oui | non` et les motifs), jamais une acceptation
ni un déblocage. Lecture seule ; les sources sont des données non fiables : jamais exécutées ni recopiées, seuls les
noms de motifs et de variables sont émis (SG-4).

Exécution seule : `VERSION_SOURCES_FILE=<fichier.json> python3 homelab/scripts/sensors/version_impact_checks.py [--format json]`.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import env_diff  # noqa: E402
from sensorlib.common import OK, UNAVAILABLE, Result  # noqa: E402
from sensorlib.context import Ctx  # noqa: E402

ID = "version-impact-checks"
SOURCES_VAR = "VERSION_SOURCES_FILE"
CONTRACT = Path(__file__).resolve().parents[1] / "decisions" / "version-impact" / "version-impact.questions.json"
MAX_NAMES = 200
MAX_CHARS = 50_000  # limite lue par la skill `laya` (`MAX_STATE_CHARS`) : au-delà, la source est tronquée
VERSION_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._+-]{0,63}$")
SECURITY_RE = re.compile(r"\b(?:CVE-\d{4}-\d{4,}|GHSA(?:-[a-z0-9]{4}){3})\b", re.I)
PRERELEASE_RE = re.compile(r"[-_.](?:alpha|beta|rc|pre|preview|dev|nightly|snapshot|canary)(?=$|[-_.\d])", re.I)


def _evidence() -> re.Pattern[str] | None:
    """Regex `preuve` de `rupture_declaree`, source unique : le contrat. `None` = contrat illisible."""
    try:
        pattern = json.loads(CONTRACT.read_text(encoding="utf-8"))["questions"]["rupture_declaree"]["preuve"]
        return re.compile(pattern, re.I)
    except (OSError, ValueError, KeyError, TypeError, re.error):
        return None


def _read(value: str | None) -> tuple[str | None, str | None]:
    """Retourne (texte, motif de source) ; motif `None` si la source est lisible, non vide et complète."""
    raw = (value or "").strip()
    path = Path(raw) if raw else None
    if path is None or path.is_symlink() or not path.is_file():
        return None, "source_introuvable"
    try:
        with path.open("rb") as handle:
            text = handle.read(MAX_CHARS * 4 + 4).decode("utf-8", errors="replace")
    except OSError:
        return None, "source_introuvable"
    if not text.strip():
        return None, "source_vide"
    if len(text) > MAX_CHARS:
        return text, "source_tronquee"
    return text, None


def _declared(path: Path) -> tuple[dict | None, str | None]:
    """Liste déclarée des sources : (contenu, motif d'indisponibilité)."""
    try:
        if path.is_symlink() or not path.is_file():
            return None, "introuvable"
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None, "illisible"
    if not isinstance(data, dict) or set(data) - {"actuelle", "visee", "versions", "declaratif"}:
        return None, "clés attendues : actuelle, visee, versions, declaratif"
    current, target, entries = data.get("actuelle"), data.get("visee"), data.get("versions")
    if not all(isinstance(v, str) and VERSION_RE.fullmatch(v) for v in (current, target)):
        return None, "actuelle ou visee absente ou invalide"
    if not (isinstance(entries, list) and entries and all(
            isinstance(e, dict) and set(e) == {"version", "release", "changelog"}
            and isinstance(e["version"], str) and VERSION_RE.fullmatch(e["version"])
            and isinstance(e["release"], (str, type(None))) and isinstance(e["changelog"], (str, type(None)))
            for e in entries)):
        return None, "versions : liste de {version, release, changelog} requise"
    names = [e["version"] for e in entries]
    if len(set(names)) != len(names) or target not in names or current in names:
        return None, "versions : sans doublon, avec la version visée et sans la version actuelle"
    files = data.get("declaratif")
    if files is not None and not (isinstance(files, dict) and set(files) == {"actuelle", "visee"}
                                  and all(isinstance(v, str) and v.strip() for v in files.values())):
        return None, "declaratif : {actuelle, visee} ou null"
    return data, None


def check(env: dict[str, str]) -> Result:
    raw = (env.get(SOURCES_VAR) or "").strip()
    if not raw:
        return Result(ID, SOURCES_VAR, UNAVAILABLE, f"indisponible : {SOURCES_VAR} absent")
    data, problem = _declared(Path(raw))
    if data is None:
        return Result(ID, SOURCES_VAR, UNAVAILABLE, f"indisponible : liste des sources, {problem}")
    evidence = _evidence()
    if evidence is None:
        return Result(ID, CONTRACT.name, UNAVAILABLE, "indisponible : contrat version-impact illisible")
    base = Path(raw).parent

    def resolve(value: str | None) -> str | None:
        return env_diff.confined(base, value)

    version = data["visee"]
    found: list[tuple[str, str | None]] = []  # (motif, source concernée)
    lines: list[str] = []
    if PRERELEASE_RE.search(version):
        found.append(("pre_version", None))
    for entry in data["versions"]:
        name = entry["version"]
        for label in ("release", "changelog"):
            if label == "changelog" and entry[label] is None:
                lines.append(f"changelog {name} : absence déclarée, seule la Release est contrôlée")
                continue
            text, reason = _read(resolve(entry[label]))
            where = f"{label} {name}"
            if reason:
                found.append((reason, where))
            if text is not None and evidence.search(text):
                found.append(("rupture_declaree", where))
            if text is not None and SECURITY_RE.search(text):
                found.append(("impact_securite", where))
    try:
        changes = env_diff.compare_declared(base, data.get("declaratif"))
    except env_diff.Unavailable as exc:
        lines.append(f"variables : diff indisponible ({exc})")
    else:
        if changes:
            found.append(("variable_env", None))
            lines += [f"variable {state} : {name}" for state, name in changes[:MAX_NAMES]]
            if len(changes) > MAX_NAMES:
                lines.append(f"variables : {len(changes) - MAX_NAMES} noms omis")
        else:
            lines.append("variables : aucun changement dans les variables lues")
    motifs = list(dict.fromkeys(motif for motif, _ in found))
    lines = [f"motif : {motif}" + (f" ({where})" if where else "") for motif, where in found] + lines
    summary = "constat : halt = " + (f"oui (motifs : {', '.join(motifs)})" if motifs else "non")
    return Result(ID, version, OK, summary, lines)


def run(ctx: Ctx) -> list[Result]:
    return [check(dict(os.environ))]


if __name__ == "__main__":
    from sensorlib.standalone import main

    sys.exit(main(ID))
