#!/usr/bin/env python3
"""Évaluation hors ligne de Laya sur les stacks existantes (authentification D5, base de données D6).

Compare la décision de Laya, calculée sur la documentation officielle d'une stack,
à la vérité terrain déployée (compose + `config.tfvars` de `${WORK_DIRECTORY}`).

Sous-commandes :
    truth   affiche la vérité terrain (aucun réseau, aucun Laya)
    fetch   télécharge les pages de `corpus.json`, vérifie ou met à jour les empreintes
    labels  propose les étiquettes (terme de preuve présent dans les pages) à faire valider
    calibrate  courbe seuil / couverture / précision par question sur les étiquettes
    kuma    évalue la décision D7 (criticité Uptime Kuma), voir `kuma_eval.py`
    groupe  évalue la décision D8 (groupe Authentik principal), voir `group_eval.py`
    candidats  évalue les décisions candidates non promues, voir `candidates_eval.py`
    run     démarre Laya si besoin (`laya_ensure.py`), évalue, écrit `resultats.json` et `rapport.md`

La documentation n'est jamais copiée dans le dépôt : `corpus.json` ne contient que
des URL et des empreintes SHA-256 ; les pages vont dans un cache hors dépôt.
Python >= 3.9, bibliothèque standard.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import ground_truth  # noqa: E402
from config import AMBIGUOUS_MIN, DECISIONS, DEFAULT_CACHE, NEUTRAL_CONTROL, NOT_IMPLEMENTED, corpus_path, load_corpus, private_default  # noqa: E402
from laya_private import private_output  # noqa: E402
from data_commands import cmd_calibrate, cmd_labels  # noqa: E402
from documentation import decision_excerpt, fingerprint, get_page, html_to_text  # noqa: E402,F401
from layaio import call, ensure_laya, load_module, stop_laya  # noqa: E402
from candidates_eval import CANDIDATES, cmd_candidats  # noqa: E402
from group_eval import cmd_groupe  # noqa: E402
from kuma_eval import cmd_kuma  # noqa: E402
from reporting import report  # noqa: E402


def effective(decision: str, result: dict[str, Any]) -> tuple[str, str]:
    """`(valeur, issue)` : issue = `auto` ou `humain`. SAML / LDAP sont renvoyés à l'humain par le stage."""
    outcome = result["decision"]
    value = outcome[DECISIONS[decision]["key"]]
    if outcome["route"] != "auto" or value == "humain":
        return "humain", "humain"
    if decision == "auth" and value in NOT_IMPLEMENTED:
        return value, "humain"
    return value, "auto"


def plain_decision(module: Any, contract: dict[str, Any], result: dict[str, Any]) -> dict[str, Any]:
    """Décision de Laya seule : mêmes réponses, sans garde de preuve (comparaison avant / après)."""
    reponses = (result.get("preuve") or {}).get("reponses")
    if not reponses:
        return result["decision"]
    answers = {name: {"type": "noul", **{k: a.get(k) for k in ("noul", "abstention", "low_confidence", "answer_confidence")}}
               for name, a in reponses.items()}
    return module.decide(answers, None, contract["min_confidence"])


def classify(truth: str | None, value: str, issue: str, ambiguous: bool) -> str:
    """`accord`, `faux_positif`, `abstention` ; `auto_doc_ambigue` prime si un `auto` repose sur une doc ambiguë."""
    if issue != "auto":
        return "abstention"
    if ambiguous:
        return "auto_doc_ambigue"
    return "accord" if value == truth else "faux_positif"


# --- Évaluation ------------------------------------------------------------------------------


def evaluate(args: argparse.Namespace) -> dict[str, Any]:
    corpus = load_corpus()
    truth = ground_truth.load_truth(args.work_dir, corpus.get("outils_de_bases", ()))
    modules = {name: load_module(spec["source"]) for name, spec in DECISIONS.items()}
    contracts = {name: modules[name].load_contract(modules[name].CONTRACT) for name in DECISIONS}
    rows: list[dict[str, Any]] = []
    drift: list[dict[str, str]] = []
    fingerprints = corpus.get("empreintes", {})

    only = set(args.only.split(",")) if args.only else None
    for stack, info in sorted(corpus["stacks"].items()):
        if only and stack not in only:
            continue
        pages: list[str] = []
        errors: list[str] = []
        for url in info["urls"]:
            text, error = get_page(url, args.cache)
            if text is None:
                errors.append(f"{url} : {error}")
                continue
            if url in fingerprints and fingerprints[url] != fingerprint(text):
                drift.append({"stack": stack, "url": url})
            pages.append(text)
        full = "\n\n".join(pages)
        for decision in DECISIONS:
            expected = truth.get(stack, {}).get(decision, {"valeur": ground_truth.INDETERMINE, "motif": "stack_absente"})
            if expected["valeur"] == ground_truth.INDETERMINE:
                rows.append({"stack": stack, "decision": decision, "classe": "exclu", "motif": expected["motif"]})
                continue
            doc = decision_excerpt(full, decision, contracts[decision], targeted=args.extrait == "cible")
            ambiguous = len(doc) < AMBIGUOUS_MIN
            results = [call(modules, contracts, decision, doc, args) for _ in range(args.repeat)]
            outcomes = [effective(decision, result) for result in results]
            result = results[0]
            value, issue = outcomes[0]
            plain = effective(decision, {"decision": plain_decision(modules[decision], contracts[decision], result)})
            rows.append({
                "stack": stack, "decision": decision, "verite": expected["valeur"],
                "laya": value, "issue": issue, "motif": result["decision"].get("motif"),
                "erreur": result.get("erreur"), "doc_ambigue": ambiguous, "extrait": len(doc),
                "pages_en_erreur": errors, "stable": len(set(outcomes)) == 1,
                "classe": classify(expected["valeur"], *plain, ambiguous),
                "classe_garde": classify(expected["valeur"], value, issue, ambiguous),
            })
    controls = []
    for decision in DECISIONS:
        for name, doc in (("vide", ""), ("neutre", NEUTRAL_CONTROL)):
            result = call(modules, contracts, decision, doc, args)
            value, issue = effective(decision, result)
            plain = effective(decision, {"decision": plain_decision(modules[decision], contracts[decision], result)})
            controls.append({"decision": decision, "temoin": name, "laya": plain[0], "issue": plain[1],
                             "issue_garde": issue, "motif": result["decision"].get("motif")})
    return {"lignes": rows, "temoins": controls, "derives": drift, "repetitions": args.repeat}


# --- Commandes -------------------------------------------------------------------------------


def cmd_truth(args: argparse.Namespace) -> int:
    json.dump(ground_truth.load_truth(args.work_dir, load_corpus().get("outils_de_bases", ())), sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    return 0


def cmd_fetch(args: argparse.Namespace) -> int:
    corpus = load_corpus()
    known = corpus.get("empreintes", {})
    fresh: dict[str, str] = {}
    failures = changes = 0
    for stack, info in sorted(corpus["stacks"].items()):
        for url in info["urls"]:
            text, error = get_page(url, args.cache, refresh=True)
            if text is None:
                failures += 1
                print(f"ECHEC   {stack:14} {url} ({error})")
                continue
            fresh[url] = fingerprint(text)
            state = "NOUVEAU" if url not in known else ("IDENTIQUE" if known[url] == fresh[url] else "CHANGE")
            changes += state == "CHANGE"
            print(f"{state:8} {stack:14} {url} ({len(text)} caractères)")
    if args.update:
        corpus["empreintes"] = {**known, **fresh}
        corpus_path().write_text(json.dumps(corpus, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return 1 if failures or changes else 0


def cmd_run(args: argparse.Namespace) -> int:
    state = ensure_laya(args.laya_url)
    try:
        data = evaluate(args)
    finally:
        stop_laya(state, args.laya_url, args.garder)
    private_output(args.out).mkdir(mode=0o700, parents=True, exist_ok=True)
    (args.out / "resultats.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (args.out / "rapport.md").write_text(report(data, args), encoding="utf-8")
    print(report(data, args))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--work-dir", type=Path, default=Path(os.environ.get("WORK_DIRECTORY", "")) if os.environ.get("WORK_DIRECTORY") else None,
                        help="racine des stacks (défaut : ${WORK_DIRECTORY})")
    parser.add_argument("--cache", type=Path, default=DEFAULT_CACHE, help="cache des pages (hors dépôt)")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("truth")
    fetch = sub.add_parser("fetch")
    fetch.add_argument("--update", action="store_true", help="écrit les empreintes dans corpus.json")
    labels = sub.add_parser("labels", help="propose les étiquettes à valider")
    labels.add_argument("--decision", choices=sorted(DECISIONS), default="auth")
    labels.add_argument("--questions", help="questions à étiqueter, séparées par des virgules (défaut : celles qui portent une `preuve`)")
    labels.add_argument("--out", type=Path, default=private_default("etiquettes"), help="répertoire de sortie (privé, hors git)")
    calibrate = sub.add_parser("calibrate", help="courbe du seuil de confiance sur étiquettes")
    calibrate.add_argument("--decision", choices=sorted(DECISIONS), default="auth")
    calibrate.add_argument("--labels", type=Path, help="étiquettes (champ `validee`, sinon `proposition`) ; défaut : fichier de la décision")
    calibrate.add_argument("--out", type=Path, default=private_default("calibration"), help="répertoire de sortie (privé, hors git)")
    calibrate.add_argument("--extrait", choices=("cible", "large"), default="cible", help="extrait centré sur les termes de preuve (défaut) ou large")
    calibrate.add_argument("--frais", action="store_true", help="ignore le cache des résultats")
    calibrate.add_argument("--garder", action="store_true", help="ne pas arrêter Laya démarré par ce script")
    calibrate.add_argument("--laya-url", default=os.environ.get("LAYA_BASE_URL", "http://127.0.0.1:8000"))
    kuma = sub.add_parser("kuma", help="évalue D7 (criticité Uptime Kuma) sur le corpus")
    kuma.add_argument("--out", type=Path, default=private_default("kuma"), help="répertoire des résultats (privé, hors git)")
    kuma.add_argument("--labels", type=Path, default=private_default("etiquettes-kuma.json"), help="niveaux attendus par la grille (privé)")
    kuma.add_argument("--frais", action="store_true", help="ignore le cache des résultats")
    kuma.add_argument("--laya-url", default=os.environ.get("LAYA_BASE_URL", "http://127.0.0.1:8000"))
    kuma.add_argument("--garder", action="store_true", help="ne pas arrêter Laya démarré par ce script")
    groupe = sub.add_parser("groupe", help="évalue D8 (groupe Authentik principal) sur le corpus")
    groupe.add_argument("--out", type=Path, default=private_default("groupe"), help="répertoire des résultats (privé, hors git)")
    groupe.add_argument("--labels", type=Path, default=private_default("etiquettes-groupe.json"), help="groupes attendus (privé)")
    groupe.add_argument("--frais", action="store_true", help="ignore le cache des résultats")
    groupe.add_argument("--laya-url", default=os.environ.get("LAYA_BASE_URL", "http://127.0.0.1:8000"))
    groupe.add_argument("--garder", action="store_true", help="ne pas arrêter Laya démarré par ce script")
    cand = sub.add_parser("candidats", help="évalue les décisions candidates (non promues)")
    cand.add_argument("--decision", choices=sorted(CANDIDATES), help="une seule décision (défaut : toutes)")
    cand.add_argument("--out", type=Path, default=private_default("candidats"), help="répertoire des résultats (privé, hors git)")
    cand.add_argument("--frais", action="store_true", help="ignore le cache des résultats")
    cand.add_argument("--laya-url", default=os.environ.get("LAYA_BASE_URL", "http://127.0.0.1:8000"))
    cand.add_argument("--garder", action="store_true", help="ne pas arrêter Laya démarré par ce script")
    run = sub.add_parser("run")
    run.add_argument("--out", type=Path, default=private_default("sorties"), help="répertoire des résultats (privé, hors git)")
    run.add_argument("--repeat", type=int, default=1, help="exécutions par cas (contrôle de reproductibilité, avec --frais)")
    run.add_argument("--frais", action="store_true", help="ignore le cache des résultats (rejeu complet)")
    run.add_argument("--extrait", choices=("cible", "large"), default="cible", help="extrait centré sur les termes de preuve (défaut) ou large")
    run.add_argument("--only", help="stacks à évaluer, séparées par des virgules (défaut : toutes)")
    run.add_argument("--laya-url", default=os.environ.get("LAYA_BASE_URL", "http://127.0.0.1:8000"))
    run.add_argument("--garder", action="store_true", help="ne pas arrêter Laya démarré par ce script")
    args = parser.parse_args()
    if args.cmd in ("truth", "run", "kuma", "groupe") and args.work_dir is None:
        parser.error("--work-dir ou ${WORK_DIRECTORY} requis")
    return {"truth": cmd_truth, "fetch": cmd_fetch, "labels": cmd_labels, "calibrate": cmd_calibrate, "run": cmd_run, "kuma": cmd_kuma, "groupe": cmd_groupe, "candidats": cmd_candidats}[args.cmd](args)


if __name__ == "__main__":
    raise SystemExit(main())
