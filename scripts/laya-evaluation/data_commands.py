"""Sous-commandes `labels` et `calibrate` : étiquettes à valider, courbe du seuil de confiance."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any

import calibration
from config import DECISIONS, LABEL_PATTERNS, load_corpus, private_default
from documentation import decision_excerpt, get_page
from labelling import label_candidate, labels_report
from laya_private import private_output
from layaio import call, ensure_laya, load_module, stop_laya

LABEL_FILES = {"auth": "etiquettes-auth.json", "database": "etiquettes-database.json"}


def load_decision(decision: str) -> tuple[dict[str, Any], dict[str, Any], Any]:
    module = load_module(DECISIONS[decision]["source"])
    return {decision: module}, {decision: module.load_contract(module.CONTRACT)}, module


def stack_text(stack: str, corpus: dict[str, Any], cache: Path) -> tuple[str, list[str]]:
    pages, errors = [], []
    for url in corpus["stacks"][stack]["urls"]:
        text, error = get_page(url, cache)
        if text is None:
            errors.append(f"{url} : {error}")
        else:
            pages.append(text)
    return "\n\n".join(pages), errors


def cmd_labels(args: argparse.Namespace) -> int:
    """Propose une étiquette par stack et par question (terme de preuve présent dans les pages)."""
    corpus = load_corpus()
    _, contracts, _ = load_decision(args.decision)
    questions = contracts[args.decision]["questions"]
    names = args.questions.split(",") if args.questions else [n for n in questions if questions[n].get("preuve")]
    patterns = {n: questions[n].get("preuve") or LABEL_PATTERNS[n] for n in names}
    items: list[dict[str, Any]] = []
    for stack in sorted(corpus["stacks"]):
        full, errors = stack_text(stack, corpus, args.cache)
        shown = decision_excerpt(full, args.decision, contracts[args.decision], targeted=True)
        for name in names:
            items.append({"stack": stack, "question": name, "urls": corpus["stacks"][stack]["urls"],
                          **label_candidate(full, shown, patterns[name]), "pages_en_erreur": errors, "validee": None})
    private_output(args.out).mkdir(mode=0o700, parents=True, exist_ok=True)
    (args.out / LABEL_FILES[args.decision]).write_text(json.dumps(items, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (args.out / LABEL_FILES[args.decision].replace(".json", ".md")).write_text(labels_report(items, args.decision), encoding="utf-8")
    count = Counter(i["proposition"] for i in items)
    print(f"{len(items)} étiquettes ({len(names)} question(s) × {len(items) // max(len(names), 1)} stacks) : "
          f"{count['oui']} oui, {count['non']} non ; {sum(1 for i in items if i['drapeaux'])} à relire en priorité")
    return 0


def cmd_calibrate(args: argparse.Namespace) -> int:
    """Courbe seuil / couverture / précision par question, sur les étiquettes (validées sinon proposées)."""
    labels = args.labels or private_default(LABEL_FILES[args.decision])
    items = json.loads(labels.read_text(encoding="utf-8"))
    corpus = load_corpus()
    modules, contracts, module = load_decision(args.decision)
    state = ensure_laya(args.laya_url)
    points: list[dict[str, Any]] = []
    skipped: list[str] = []
    answers_by_stack: dict[str, dict[str, Any]] = {}
    try:
        for stack in dict.fromkeys(item["stack"] for item in items):
            full, _ = stack_text(stack, corpus, args.cache)
            doc = decision_excerpt(full, args.decision, contracts[args.decision], targeted=args.extrait == "cible")
            result = call(modules, contracts, args.decision, doc, args)
            answers_by_stack[stack] = (result.get("preuve") or {}).get("reponses", {})
    finally:
        stop_laya(state, args.laya_url, args.garder)
    for item in items:
        label = item.get("validee") or item["proposition"]
        answer = answers_by_stack.get(item["stack"], {}).get(item["question"])
        if label not in ("oui", "non") or not answer:
            skipped.append(f"{item['stack']}:{item['question']}")
            continue
        confidence = answer.get("answer_confidence")
        points.append({"stack": item["stack"], "question": item["question"], "label": label, "validee": bool(item.get("validee")),
                       "noul": answer["noul"], "abstention": answer.get("abstention"),
                       "answer_confidence": confidence if confidence is not None else max(answer["noul"], 1 - answer["noul"]),
                       "preuve_trouvee": bool(answer.get("preuve_trouvee"))})
    private_output(args.out).mkdir(mode=0o700, parents=True, exist_ok=True)
    (args.out / "calibration.json").write_text(json.dumps({"points": points, "ignorees": skipped}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    text = calibration.render(points, getattr(module, "MODEL", None), f"({args.decision})")
    text += f"\nIgnorées (étiquette ou réponse inexploitable) : {', '.join(skipped)}\n" if skipped else ""
    (args.out / "calibration.md").write_text(text, encoding="utf-8")
    print(text)
    return 0
