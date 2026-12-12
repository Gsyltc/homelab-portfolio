"""Évaluation de la décision D8 (groupe Authentik principal) : sous-commande `groupe`.

Pages : README bruts du corpus, sinon racine du site officiel (présentation du service). Références :
- `main_group` déployé (`config.tfvars`) : historique, indicatif (non homogène : `Gestion gaston`
  et `Gestion Gaston` coexistent, la casse est ramenée à celle de la liste des groupes) ;
- étiquettes `etiquettes-groupe.json` (groupe attendu, proposé puis validé par un humain),
  fichier privé hors git. Une étiquette absente ou `null` exclut la stack du taux d'accord.
Sortie : `resultats.json` et `rapport.md` dans un répertoire privé.
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import ground_truth
from config import AMBIGUOUS_MIN, NEUTRAL_CONTROL, ENSURE, DECISIONS_DIR, load_corpus, private_default  # noqa: F401
from documentation import decision_excerpt, fingerprint, get_page  # noqa: F401
from laya_private import private_output
from layaio import call, ensure_laya, load_module, stop_laya

SCRIPT = DECISIONS_DIR / "main-group-preselection" / "main-group-preselection.questions.json"  # contrat (moteur : skill `laya`)
DECISION = "groupe"
STEPS = (0.50, 0.80, 0.90, 0.95)
_GROUP = re.compile(r'^\s*main_group\s*=\s*"([^"\n]+)"', re.MULTILINE)
RAW_HOSTS = {"raw.githubusercontent.com"}


def service_urls(urls: list[str]) -> list[str]:
    """Pages de présentation du service : README bruts du corpus, sinon racine du site officiel.

    Les pages d'authentification ou de base de données du corpus (D5, D6) parlent d'un thème, pas
    de la fonction du service : elles fausseraient la mesure.
    """
    result: list[str] = []
    for url in urls:
        parts = urlparse(url)
        page = url if parts.netloc in RAW_HOSTS else f"{parts.scheme}://{parts.netloc}/"
        if parts.netloc and page not in result:
            result.append(page)
    return result


def deployed_groups(work_dir: Path) -> dict[str, str]:
    """`main_group` des `config.tfvars` : lecture de cette seule clé, casse ramenée à celle du contrat."""
    canonical = {g.casefold(): g for g in load_module(SCRIPT).VALUES.values()}
    groups: dict[str, str] = {}
    for stack, path in ground_truth.tfvars_files(work_dir).items():
        match = _GROUP.search(ground_truth._strip_comments(path.read_text(encoding="utf-8", errors="replace")))
        if match:
            groups[stack] = canonical.get(match.group(1).casefold(), match.group(1))
    return groups


def load_labels(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    items = json.loads(path.read_text(encoding="utf-8"))
    return {s: v for s, v in items.items() if v}


def yes_at(answer: dict[str, Any], threshold: float, guard: bool) -> bool:
    if guard and not answer.get("preuve_trouvee"):
        return False
    certainty = answer.get("answer_confidence")
    certainty = certainty if certainty is not None else max(answer["noul"], 1 - answer["noul"])
    return answer["noul"] >= 0.5 and certainty >= threshold


def evaluate(args: argparse.Namespace) -> dict[str, Any]:
    decision = DECISION
    corpus = load_corpus()
    module = load_module(SCRIPT)
    contract = module.load_contract(module.CONTRACT)
    modules, contracts = {decision: module}, {decision: contract}
    deployed = deployed_groups(args.work_dir)
    labels = load_labels(args.labels)
    rows: list[dict[str, Any]] = []
    for stack, info in sorted(corpus["stacks"].items()):
        pages, errors = [], []
        for url in service_urls(info["urls"]):
            text, error = get_page(url, args.cache)
            (pages if text is not None else errors).append(text if text is not None else f"{url} : {error}")
        doc = decision_excerpt("\n\n".join(pages), decision, contract, targeted=True)
        result = call(modules, contracts, decision, doc, args)
        outcome = result["decision"]
        value = outcome["main_group"] if outcome["route"] == "auto" else "humain"
        rows.append({"stack": stack, "laya": value, "motif": outcome["motif"], "erreur": result.get("erreur"),
                     "deploye": deployed.get(stack), "attendu": labels.get(stack), "extrait": len(doc),
                     "doc_ambigue": len(doc) < AMBIGUOUS_MIN, "pages_en_erreur": errors,
                     "reponses": (result.get("preuve") or {}).get("reponses", {})})
    controls = []
    for name, doc in (("vide", ""), ("neutre", NEUTRAL_CONTROL)):
        result = call(modules, contracts, decision, doc, args)
        controls.append({"temoin": name, "laya": result["decision"]["main_group"], "motif": result["decision"]["motif"]})
    return {"lignes": rows, "temoins": controls, "contrat": {"id": contract["id"], "version": contract["version"],
                                                           "min_confidence": contract["min_confidence"]}}


def report(data: dict[str, Any]) -> str:
    rows, questions = data["lignes"], list(load_module(SCRIPT).QUESTION_ORDER)
    auto = [r for r in rows if r["laya"] != "humain"]
    out = ["# Évaluation de D8 (groupe Authentik principal)", "",
           f"- Contrat `{data['contrat']['id']}` v{data['contrat']['version']}, `min_confidence` {data['contrat']['min_confidence']}.",
           f"- {len(rows)} stacks. Décisions `auto` : {len(auto)}, renvois à l'humain : {len(rows) - len(auto)}.", ""]
    out += ["## Motifs", ""] + [f"- `{m}` : {n}" for m, n in sorted(Counter(r["motif"] for r in rows).items())]
    for title, key in (("Accord avec les étiquettes (validées par l'humain)", "attendu"),
                       ("Accord avec le groupe déployé (historique, indicatif)", "deploye")):
        ref = [r for r in rows if r[key]]
        agree = [r for r in ref if r["laya"] == r[key]]
        wrong = [r for r in ref if r["laya"] not in (r[key], "humain")]
        lost = [r for r in ref if r["laya"] == "humain"]
        out += ["", f"## {title}", "", f"- Stacks de référence : {len(ref)}. Accord : {len(agree)}. Groupe différent : {len(wrong)}. Renvoi humain : {len(lost)}."]
        if ref:
            out += ["", "| Stack | Référence | Laya | Motif |", "| --- | --- | --- | --- |"]
            out += [f"| {r['stack']} | {r[key]} | {r['laya']} | {r['motif']} |" for r in ref if r["laya"] != r[key]]
    out += ["", "## Réponses « oui » par question et par seuil", "",
            "| Question | " + " | ".join(f"≥ {s:.2f} sans garde / avec garde" for s in STEPS) + " |",
            "| --- | " + " | ".join("---" for _ in STEPS) + " |"]
    for q in questions:
        cells = []
        for s in STEPS:
            plain = sum(1 for r in rows if q in r["reponses"] and yes_at(r["reponses"][q], s, False))
            guarded = sum(1 for r in rows if q in r["reponses"] and yes_at(r["reponses"][q], s, True))
            cells.append(f"{plain} / {guarded}")
        out.append(f"| `{q}` | " + " | ".join(cells) + " |")
    abst = Counter(q for r in rows for q in questions if (r["reponses"].get(q) or {}).get("abstention") in ("abstained", "unevaluated"))
    out += ["", "## Abstentions Laya par question", ""] + [f"- `{q}` : {abst.get(q, 0)}" for q in questions]
    out += ["", "## Témoins", "", "| Témoin | Laya | Motif |", "| --- | --- | --- |"]
    out += [f"| {c['temoin']} | {c['laya']} | {c['motif']} |" for c in data["temoins"]]
    ambiguous = [r["stack"] for r in auto if r["doc_ambigue"]]
    out += ["", f"## `auto` sur documentation ambiguë (< 200 caractères) : {len(ambiguous)}", ""] + [f"- {s}" for s in ambiguous]
    errors = sorted({(r["stack"], e) for r in rows for e in r["pages_en_erreur"]})
    if errors:
        out += ["", "## Pages inaccessibles", ""] + [f"- {s} : {e}" for s, e in errors]
    return "\n".join(out) + "\n"


def cmd_groupe(args: argparse.Namespace) -> int:
    state = ensure_laya(args.laya_url)
    try:
        data = evaluate(args)
    finally:
        stop_laya(state, args.laya_url, args.garder)
    private_output(args.out).mkdir(mode=0o700, parents=True, exist_ok=True)
    (args.out / "resultats.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    text = report(data)
    (args.out / "rapport.md").write_text(text, encoding="utf-8")
    print(text)
    return 0
