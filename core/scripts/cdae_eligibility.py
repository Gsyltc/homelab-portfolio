#!/usr/bin/env python3
"""Verdict d'éligibilité CDAE-IA d'un projet : contrat Laya `tous_les_oui`, lancé en Initialization.

  cdae_eligibility.py evaluer --projet P --issue I [--description F] [--laya-dir L] [--delai 180]
                              [--limite 12000] [--task T] [--stack S]

Verdict `oui` ou `non`, sans question à l'humain. Ordre :
  1. une déclaration `CDAE-AI: Oui|Non` dans la description du projet prime : aucun appel à Laya (motif `declare`) ;
  2. sinon les sources (description, `README.md` du projet, `README.md` du client = parent du projet) sont lues une
     fois, le service Laya est démarré une fois (skill `laya`, `--laya-dir` = son répertoire `scripts/`, sinon
     `$LAYA_SCRIPTS_DIR`), le contrat `cdae/cdae-ia.questions.json` est mesuré et le passage est journalisé.

`oui` seulement si la route est `auto` et que les « oui » couvrent toutes les questions du contrat. Sinon `non` :
`critere_non:<questions>`, `doute:<questions>` (à confirmer par l'humain) ou `non_evalue:<cause>` (service
indisponible, échec fermé, sources absentes, déclaration contradictoire). Jamais `oui` par défaut. Un verdict non
évalué n'est jamais proposé à l'écriture dans la description (`evalue: false`).

Écrit `<projet>/.a-valider/<issue>/verdict_cdae_ai.json`. Aucune écriture dans la description du projet. L'arrêt du
service est fait par l'appelant (`laya_ensure.py stop`). Les sources sont des données non fiables : lectures
confinées (projet ; client pour son seul `README.md`), sans lien symbolique, taille bornée ; aucun extrait en sortie.
Seuil provisoire (`min_confidence` du contrat), calibration différée.

Codes retour : 0 ; 2 (entrée invalide, rien d'écrit). Python >= 3.9, bibliothèque standard.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from security_impact import (  # noqa: E402
    DEFAULT_DELAY, DEFAULT_LIMIT, MAX_LIMIT, MEASURE_TIMEOUT, InputError, build_extract, ensure_service, measure, read_source,
    run, sha16, write_output,
)
from sensorlib import ea, review  # noqa: E402

HERE = Path(__file__).resolve().parent
CONTRACT = HERE / "cdae" / "cdae-ia.questions.json"
OUTPUT_NAME = "verdict_cdae_ai.json"
README = "README.md"
NOTE = "calibration différée : seuil provisoire"
_DECLARATION = re.compile(r"(?im)^[\s>*_-]*CDAE-AI\s*:\s*(oui|non)\b")


def declared(description: str) -> tuple[str, str]:
    """(verdict, cause) : `oui` / `non` déclaré, `` si aucune déclaration, cause `contradictoire` si les deux figurent."""
    values = {m.group(1).lower() for m in _DECLARATION.finditer(description)}
    if len(values) > 1:
        return "", "declaration_contradictoire"
    return (next(iter(values)), "") if values else ("", "")


def read_client_readme(projet: Path) -> tuple[str, str] | None:
    """`README.md` du client (parent du projet) : (nom, texte) ; None si absent. Refus : lien symbolique, trop gros."""
    client = projet.parent
    path = client / README
    if not path.exists() and not path.is_symlink():
        return None
    if path.is_symlink() or not path.is_file() or ea.confined(client, README) is None:
        raise InputError(f"README du client refusé (lien symbolique ou hors du client) : {README}")
    if path.stat().st_size > 2_097_152:
        raise InputError("README du client dépasse 2097152 octets")
    return f"{client.name}/{README}", path.read_text(encoding="utf-8", errors="replace")


def decide(contract: dict[str, Any], artefact: dict[str, Any] | None, reason: str) -> dict[str, Any]:
    """Verdict d'un passage Laya. Échec ou dégradé : `non_evalue`. Les « oui » doivent couvrir tout le contrat."""
    rule = contract["regle"]
    questions = list(rule["valeurs"])
    result = (artefact or {}).get("decision") or {}
    values = result.get(rule["cle"])
    if artefact is None or artefact.get("erreur") or not isinstance(values, list):
        return {"verdict": "non", "motif": f"non_evalue:{reason or 'echec_canal_laya'}", "evalue": False, "a_confirmer": False,
                "oui": [], "non": [], "doutes": []}
    doubts = [q for q in (result.get("doutes") or []) if q in questions]
    yes = [q for q in questions if rule["valeurs"][q] in values]
    no = [q for q in questions if q not in yes and q not in doubts]
    if result.get("route") == "auto" and not doubts and len(yes) == len(questions):
        return {"verdict": "oui", "motif": "tous_criteres_oui", "evalue": True, "a_confirmer": False, "oui": yes, "non": [], "doutes": []}
    if not doubts and not no:
        return {"verdict": "non", "motif": f"non_evalue:route_{result.get('route')}", "evalue": False, "a_confirmer": False,
                "oui": yes, "non": [], "doutes": []}
    motif = "doute:" + ",".join(doubts) if doubts else "critere_non:" + ",".join(no)
    return {"verdict": "non", "motif": motif, "evalue": True, "a_confirmer": bool(doubts), "oui": yes, "non": no, "doutes": doubts}


def record(laya_dir: Path, task: str, stack: str, artefact: Path) -> str:
    """Journal des passages (best-effort) : `ok` ou la cause."""
    cmd = [sys.executable, str(laya_dir / "laya_journal.py"), "record", "--task", task, "--stack", stack,
           "--decision", "cdae-ia", "--contract", str(CONTRACT), "--artefact", str(artefact)]
    try:
        done = run(cmd, 60)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return type(exc).__name__
    return "ok" if done.returncode == 0 else f"code {done.returncode}"


def evaluate(args: argparse.Namespace) -> dict[str, Any]:
    projet = Path(args.projet).resolve()
    if not projet.is_dir():
        raise InputError(f"projet introuvable : {projet}")
    issue = review.check_issue(args.issue)
    if not 1_000 <= args.limite <= MAX_LIMIT:
        raise InputError(f"--limite : entre 1000 et {MAX_LIMIT}")
    try:
        contract = json.loads(CONTRACT.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise InputError(f"contrat illisible : {exc}") from exc

    sources: list[tuple[str, str]] = []
    warnings: list[str] = []
    description = ""
    if args.description:
        _, description = read_source(projet, args.description, "description du projet")
        if description.strip():
            sources.append(("Description du projet", description))
    for name, label in ((README, "README du projet"),):
        try:
            _, text = read_source(projet, name, label)
        except InputError as exc:
            warnings.append(str(exc))
            continue
        if text.strip():
            sources.append((label, text))
    client = None
    try:
        client = read_client_readme(projet)
    except InputError as exc:
        warnings.append(str(exc))
    if client and client[1].strip():
        sources.append(("README du client", client[1]))

    trace: dict[str, Any] = {"service": None}
    out_path = review.output_path(projet, OUTPUT_NAME, issue)
    value, cause = declared(description)
    described: list[dict[str, Any]] = []
    if value:
        verdict = {"verdict": value, "motif": "declare", "evalue": True, "a_confirmer": False, "oui": [], "non": [], "doutes": []}
        trace["service"] = {"mode": "declare", "etat": "non_sollicite"}
    elif cause:
        verdict = {"verdict": "non", "motif": f"non_evalue:{cause}", "evalue": False, "a_confirmer": False, "oui": [], "non": [], "doutes": []}
        trace["service"] = {"mode": "declare", "etat": "non_sollicite"}
    elif not sources:
        verdict = {"verdict": "non", "motif": "non_evalue:sources_absentes", "evalue": False, "a_confirmer": False, "oui": [], "non": [], "doutes": []}
        trace["service"] = {"mode": "aucun", "etat": "non_sollicite"}
    else:
        extract, described = build_extract(sources, args.limite)
        warnings += [f"source tronquée : {s['nom']} ({s['caracteres']} caractères)" for s in described if s["tronquee"]]
        laya_dir = Path(args.laya_dir) if args.laya_dir else None
        available, state = ensure_service(laya_dir, args.delai)
        trace["service"] = {"mode": "nominal" if available else "degrade", "etat": state}
        artefact = None
        reason = "" if available else "service_indisponible"
        with tempfile.TemporaryDirectory(prefix="cdae-eligibility-") as tmp:
            extract_file = Path(tmp) / "extrait.txt"
            extract_file.write_text(extract, encoding="utf-8")
            if available:
                out = Path(tmp) / "mesure.json"
                artefact = measure(laya_dir, CONTRACT, extract_file, out)  # type: ignore[arg-type]
                if artefact is None:
                    reason = "echec_canal_laya"
                else:
                    trace["journal"] = record(laya_dir, args.task or issue, args.stack or projet.name, out)  # type: ignore[arg-type]
            verdict = decide(contract, artefact, reason)

    data = {"version": 1, "issue": issue, "genere_le": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "contrat": {"id": contract["id"], "version": contract["version"], "questions": len(contract["questions"]),
                        "min_confidence": contract["min_confidence"], "note": NOTE},
            **verdict, "service": trace["service"], "sources": described, "avertissements": warnings}
    write_output(out_path, data)
    report = {k: data[k] for k in ("verdict", "motif", "evalue", "a_confirmer", "oui", "non", "doutes")}
    report.update({"sortie": str(out_path), "service": trace["service"], "journal": trace.get("journal"),
                   "avertissements": warnings, "calibration": NOTE})
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="commande", required=True)
    p = sub.add_parser("evaluer")
    p.add_argument("--projet", required=True, help="répertoire du projet")
    p.add_argument("--issue", default=review.DEFAULT_ISSUE, help="identifiant de l'issue (répertoire de relecture)")
    p.add_argument("--description", help="fichier de la description du projet, sous le projet")
    p.add_argument("--laya-dir", default=os.environ.get("LAYA_SCRIPTS_DIR"), help="répertoire `scripts/` de la skill `laya` ($LAYA_SCRIPTS_DIR)")
    p.add_argument("--delai", type=int, default=DEFAULT_DELAY, help="attente du service en secondes avant le mode dégradé")
    p.add_argument("--limite", type=int, default=DEFAULT_LIMIT, help="taille de l'extrait lu par Laya, en caractères")
    p.add_argument("--task", help="identifiant de la tâche (journal ; défaut : l'issue)")
    p.add_argument("--stack", help="nom du projet (journal)")
    args = parser.parse_args(argv)
    try:
        report = evaluate(args)
    except (InputError, review.ReviewError) as exc:
        sys.stderr.write(f"cdae_eligibility : {exc}\n")
        return 2
    sys.stdout.write(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
