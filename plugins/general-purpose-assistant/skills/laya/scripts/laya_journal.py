#!/usr/bin/env python3
"""Journal des passages Laya et boucle d'amélioration du scoring.

Sous-commandes :
    record   consigne un passage (artefact de ``laya_measure`` et contrat qui l'a produit)
    verdict  consigne la validation humaine de ce passage
    report   synthèse par décision et propositions de réglage

La décision est un nom libre fourni par l'appelant (``--decision``). Le contrat donne la clé de valeur, le nom
d'artefact attendu et les questions qui portent chaque valeur (consignées avec le passage : ``valeurs``).

Le journal est un fichier JSONL en ajout seul, par défaut ``journal.jsonl`` du répertoire privé
de données Laya (``$LAYA_DATA_DIR``, défaut ``~/.local/share/laya``, hors git ; voir ``laya_private``). Il ne contient ni extrait de
documentation ni secret : empreinte, scores, décision, verdict.

``report`` ne modifie jamais un contrat, un seuil ou une règle : il propose. Toute
modification suit la boucle d'apprentissage (confirmation humaine, ADR, contrôle sécurité).

Python >= 3.9, bibliothèque standard.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import laya_call  # noqa: E402
import laya_measure  # noqa: E402
from laya_private import PrivateDataError, ensure_outside_git, private_file  # noqa: E402
from laya_rules import LayaError, check_rule, value_questions  # noqa: E402


VERDICTS = ("accepter", "corriger", "rejeter")
LEGACY_VERDICTS = {"keep": "accepter", "modify": "corriger", "redo": "rejeter"}  # journaux existants, en lecture
MIN_VERDICTS = 20


class JournalError(RuntimeError):
    """Entrée invalide : rien n'est écrit."""


def contract_spec(path: Path) -> dict[str, Any]:
    """Clé, artefact et valeurs -> questions, lus dans le bloc ``regle`` du contrat."""
    try:
        rule = check_rule(laya_measure.load_contract(path))
    except (LayaError, laya_call.CallError) as exc:
        raise JournalError(str(exc)) from exc
    return {"key": rule["cle"], "artefact": rule["artefact"], "values": value_questions(rule)}


def journal_path(value: str | None) -> Path:
    """Journal privé : `--journal`, sinon `journal.jsonl` du répertoire de données Laya. Jamais dans git."""
    return ensure_outside_git(Path(value)) if value else private_file("journal.jsonl")


def append(path: Path, entry: dict[str, Any]) -> None:
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n")


def read(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    entries = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            entries.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise JournalError(f"journal illisible, ligne {number}") from exc
    return entries


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def passage_entry(artefact: dict[str, Any], task: str, stack: str, decision: str, spec: dict[str, Any]) -> dict[str, Any]:
    """Entrée « passage » tirée de l'artefact ; refuse un artefact d'une autre décision que celle du contrat."""
    if artefact.get("artefact") != spec["artefact"]:
        raise JournalError(f"artefact attendu : {spec['artefact']}")
    outcome = artefact.get("decision") or {}
    proof = artefact.get("preuve") or {}
    answers = {
        name: {key: answer.get(key) for key in ("noul", "answer_confidence", "abstention", "low_confidence", "preuve_trouvee")}
        for name, answer in (proof.get("reponses") or {}).items()
    }
    entry = {
        "type": "passage", "horodatage": now(), "tache": task, "stack": stack, "decision": decision,
        "contrat": artefact.get("contrat"), "modele": proof.get("routing_model"),
        "min_confidence": proof.get("min_confidence"), "source": artefact.get("source"),
        "reponses": answers, "valeurs": spec["values"],
        "resultat": {"valeur": outcome.get(spec["key"]), "route": outcome.get("route"), "motif": outcome.get("motif")},
    }
    if artefact.get("erreur"):
        entry["erreur"] = str(artefact["erreur"])[:200]
    return entry


def last_passage(entries: list[dict[str, Any]], task: str, stack: str, decision: str) -> dict[str, Any] | None:
    found = [e for e in entries if e.get("type") == "passage" and (e.get("tache"), e.get("stack"), e.get("decision")) == (task, stack, decision)]
    return found[-1] if found else None


def verdict_entry(task: str, stack: str, decision: str, verdict: str, value: str | None,
                  passage: dict[str, Any] | None) -> dict[str, Any]:
    """Entrée « verdict » ; la valeur retenue doit être une valeur du contrat du passage consigné."""
    if verdict not in VERDICTS:
        raise JournalError(f"verdict parmi {', '.join(VERDICTS)}")
    if passage is None:
        raise JournalError(f"aucun passage consigné pour {task} / {stack} / {decision}")
    if value is not None and value not in (passage.get("valeurs") or {}):
        raise JournalError(f"valeur inconnue pour {decision} : {value}")
    if verdict == "corriger" and value is None:
        raise JournalError("corriger exige --valeur")
    return {"type": "verdict", "horodatage": now(), "tache": task, "stack": stack,
            "decision": decision, "verdict": verdict, "valeur": value}


def joined(entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Dernier passage et dernier verdict par (tâche, stack, décision)."""
    passages: dict[tuple, dict] = {}
    verdicts: dict[tuple, dict] = {}
    for entry in entries:
        key = (entry.get("tache"), entry.get("stack"), entry.get("decision"))
        if entry.get("type") == "passage":
            passages[key] = entry
        elif entry.get("type") == "verdict":
            verdicts[key] = {**entry, "verdict": LEGACY_VERDICTS.get(entry.get("verdict"), entry.get("verdict"))}
    return [{"passage": p, "verdict": verdicts.get(key)} for key, p in passages.items()]


def current_contract(rows: list[dict[str, Any]]) -> tuple[Any, Any]:
    """Modèle et empreinte du contrat du passage le plus récent : seuls ses passages se comparent."""
    latest = max((r["passage"] for r in rows), key=lambda p: p["horodatage"])
    return latest.get("modele"), (latest.get("contrat") or {}).get("empreinte")


def final_value(item: dict[str, Any]) -> str | None:
    """Valeur retenue par l'humain : `accepter` garde celle de Laya, `corriger` la sienne, `rejeter` aucune."""
    verdict, passage = item["verdict"], item["passage"]
    if verdict is None or verdict["verdict"] == "rejeter":
        return None
    return verdict["valeur"] if verdict["verdict"] == "corriger" else passage["resultat"]["valeur"]


def proposals(rows: list[dict[str, Any]], min_verdicts: int) -> dict[str, Any]:
    """Statistiques et propositions pour une décision.

    Un passage dont la valeur est une liste (règle ``tous_les_oui``, multi-étiquettes) n'entre ni dans les seuils ni dans
    les gardes : le scoring d'une valeur unique ne s'y applique pas. Il est compté à part (``multi_etiquettes``).
    """
    total = len(rows)
    multi = [r for r in rows if isinstance(r["passage"]["resultat"]["valeur"], list)]
    rows = [r for r in rows if r not in multi]
    judged = [r for r in rows if r["verdict"] is not None]
    auto = [r for r in judged if r["passage"]["resultat"]["route"] == "auto"]
    review = [r for r in judged if r["passage"]["resultat"]["route"] != "auto"]
    by_motif: dict[str, list[tuple[float, bool]]] = defaultdict(list)
    for item in auto:
        passage = item["passage"]
        answer = passage["reponses"].get(passage["resultat"]["motif"]) or {}
        confidence = answer.get("answer_confidence")
        if isinstance(confidence, (int, float)):
            by_motif[passage["resultat"]["motif"]].append((float(confidence), final_value(item) != passage["resultat"]["valeur"]))
    thresholds = {}
    for motif, points in sorted(by_motif.items()):
        wrong = [c for c, bad in points if bad]
        if len(points) < min_verdicts:
            thresholds[motif] = {"n": len(points), "proposition": None, "motif": "échantillon insuffisant"}
        elif not wrong:
            thresholds[motif] = {"n": len(points), "proposition": None, "motif": "aucune correction : seuil inchangé"}
        else:
            cut = round(max(wrong) + 0.01, 2)
            kept = sum(1 for c, _ in points if c >= cut)
            thresholds[motif] = {"n": len(points), "proposition": cut, "corrections": len(wrong),
                                 "decisions_conservees": kept, "motif": "zéro correction au-dessus de ce seuil"}
    strict = defaultdict(list)  # garde trop stricte : l'humain retient une valeur dont la preuve manquait
    for item in review:
        value = final_value(item)
        for question in (item["passage"].get("valeurs") or {}).get(value, ()):
            answer = item["passage"]["reponses"].get(question) or {}
            if value and answer.get("preuve_trouvee") is False:
                strict[question].append(item["passage"]["stack"])
    return {
        "passages": total, "multi_etiquettes": len(multi), "verdicts": len(judged),
        "auto": len(auto), "auto_corriges": sum(1 for r in auto if final_value(r) != r["passage"]["resultat"]["valeur"]),
        "renvois_humain": len(review), "seuils": thresholds,
        "gardes_a_revoir": {name: sorted(set(stacks)) for name, stacks in sorted(strict.items())},
    }


def render(summary: dict[str, dict[str, Any]]) -> str:
    out = ["# Boucle d'amélioration du scoring Laya", ""]
    for decision, s in summary.items():
        out += [f"## {decision}", "",
                f"- Passages : {s['passages']} ; validés : {s['verdicts']} ; `auto` : {s['auto']} dont corrigés : {s['auto_corriges']} ; renvoyés à l'humain : {s['renvois_humain']}."]
        if s.get("multi_etiquettes"):
            out.append(f"- {s['multi_etiquettes']} passage(s) multi-étiquettes (`tous_les_oui`) hors scoring : seuils et gardes ne s'y appliquent pas.")
        if s.get("autres_contrats"):
            out.append(f"- {s['autres_contrats']} passage(s) d'un autre contrat ou modèle ignoré(s) : un seuil ne vaut que pour le contrat courant.")
        for motif, t in s["seuils"].items():
            if t["proposition"] is None:
                out.append(f"- `{motif}` ({t['n']} décisions) : {t['motif']}.")
            else:
                out.append(f"- `{motif}` ({t['n']} décisions, {t['corrections']} corrigées) : seuil proposé **{t['proposition']}**, "
                           f"{t['decisions_conservees']} décisions conservées ; {t['motif']}.")
        for question, stacks in s["gardes_a_revoir"].items():
            out.append(f"- Garde de `{question}` à revoir : valeur retenue par l'humain sans le terme de preuve ({', '.join(stacks)}).")
        out.append("")
    out.append("Propositions seulement : contrat, seuil et garde changent par ADR, après confirmation humaine et contrôle sécurité.")
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--journal", help="chemin du journal JSONL")
    sub = parser.add_subparsers(dest="cmd", required=True)
    for name in ("record", "verdict"):
        cmd = sub.add_parser(name)
        cmd.add_argument("--task", required=True)
        cmd.add_argument("--stack", required=True)
        cmd.add_argument("--decision", required=True, help="nom de la décision (libre, fourni par l'appelant)")
    sub.choices["record"].add_argument("--contract", type=Path, required=True, help="contrat qui a produit l'artefact")
    sub.choices["record"].add_argument("--artefact", type=Path, required=True)
    sub.choices["verdict"].add_argument("--verdict", choices=VERDICTS, required=True)
    sub.choices["verdict"].add_argument("--valeur")
    report = sub.add_parser("report")
    report.add_argument("--min-verdicts", type=int, default=MIN_VERDICTS)
    report.add_argument("--json", action="store_true")
    report.add_argument("--all-contracts", action="store_true", help="inclut les passages d'autres contrats ou modèles (défaut : contrat le plus récent)")
    args = parser.parse_args(argv)
    try:
        path = journal_path(args.journal)
        if args.cmd == "record":
            artefact = json.loads(args.artefact.read_text(encoding="utf-8"))
            append(path, passage_entry(artefact, args.task, args.stack, args.decision, contract_spec(args.contract)))
        elif args.cmd == "verdict":
            passage = last_passage(read(path), args.task, args.stack, args.decision)
            append(path, verdict_entry(args.task, args.stack, args.decision, args.verdict, args.valeur, passage))
        else:
            rows = joined(read(path))
            summary = {}
            for decision in dict.fromkeys(r["passage"]["decision"] for r in rows):
                mine = [r for r in rows if r["passage"]["decision"] == decision]
                if not args.all_contracts:
                    model, fingerprint = current_contract(mine)
                    kept = [r for r in mine if (r["passage"].get("modele"), (r["passage"].get("contrat") or {}).get("empreinte")) == (model, fingerprint)]
                else:
                    kept = mine
                summary[decision] = {**proposals(kept, args.min_verdicts), "autres_contrats": len(mine) - len(kept)}
            sys.stdout.write(json.dumps(summary, ensure_ascii=False, indent=2) + "\n" if args.json else render(summary))
    except (JournalError, PrivateDataError, OSError, json.JSONDecodeError) as exc:
        sys.stderr.write(f"laya_journal : {exc}\n")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
