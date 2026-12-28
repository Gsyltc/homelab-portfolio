#!/usr/bin/env python3
"""Verdict d'impact structurant (ADR nécessaire : Oui / Non) : contrat Laya `tous_les_oui`, plancher fail-closed.

  structural_impact.py evaluer  --projet P --issue I --demande F [--capacites F] [--cadrage F] [--laya-dir L]
                                [--delai 180] [--limite 12000] [--task T] [--stack S]
  structural_impact.py relever  --projet P --issue I --categorie C [--categorie C ...] --motif M
  structural_impact.py abaisser --projet P --issue I --reference RÉF
  structural_impact.py confirmer --projet P --issue I --reference RÉF
  structural_impact.py lire     --projet P --issue I

`evaluer` lit les sources une fois (demande, capacités touchées, cadrage), démarre le service Laya une fois (skill
`laya`, `--laya-dir` = son répertoire `scripts/`, sinon `$LAYA_SCRIPTS_DIR`), mesure le contrat
`structurant/impact-structurant.questions.json` et journalise le passage. L'arrêt du service est fait par l'appelant
(`laya_ensure.py stop`).

Règle, calculée ici et jamais par un agent :
  - au moins un « oui » : `Oui`, motif `decision:<catégories>` ;
  - aucun « oui », un doute (abstention, confiance basse) ou une source tronquée : `Oui` à confirmer, motif `doute:<…>` ;
  - route `auto`, aucun « oui », aucun doute : `Non`, motif `aucune_decision_touchee` ;
  - service indisponible, échec fermé, sources absentes : `Oui` à confirmer, motif `non_evalue:<cause>`.
Jamais `Non` par défaut.

Monotonie : relancé sur un fichier existant, `evaluer` ne fait que relever (un `Oui` reste `Oui`, les catégories
s'ajoutent). `relever` est toujours permis. `abaisser` est la seule voie de `Oui` vers `Non` : il exige la référence du
commentaire de l'humain (sans référence : refus, code 2). Après un abaissement, une relance ne remonte le verdict que
sur une catégorie que l'humain n'a pas écartée ; un passage non évalué laisse la décision humaine et avertit.

`confirmer` lève `a_confirmer` d'un `Oui` gardé par l'humain (`Accepter` du gate léger), avec la même référence obligatoire.
`abaisser` et `confirmer` ne s'invoquent que sur un commentaire réel de l'humain : le script ne vérifie que la forme de la
référence, la vérification de son auteur revient au coordinateur.

`lire` rend le verdict en vigueur. Fichier absent, refusé, illisible ou modifié (empreinte) : `Oui` à confirmer,
code 1. L'empreinte détecte une modification accidentelle, elle n'authentifie rien. Chaque écriture ajoute une entrée
à `historique` ; les entrées humaines (`abaisser`, `confirmer`) ne sont jamais évincées.

Écrit `<projet>/.a-valider/<issue>/verdict_impact_structurant.json`. Les sources sont des données non fiables :
lectures confinées au projet, sans lien symbolique, taille bornée ; aucun extrait en sortie. Seuil provisoire
(`min_confidence` du contrat), calibration différée.

Codes retour : 0 ; 1 (`lire` : fichier absent ou modifié) ; 2 (entrée invalide, rien d'écrit). Python >= 3.9,
bibliothèque standard.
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
    DEFAULT_DELAY, DEFAULT_LIMIT, MAX_LIMIT, InputError, build_extract, ensure_service, measure, read_source, run, sha16,
)
from sensorlib import review  # noqa: E402

HERE = Path(__file__).resolve().parent
CONTRACT = HERE / "structurant" / "impact-structurant.questions.json"
OUTPUT_NAME = "verdict_impact_structurant.json"
NOTE = "calibration différée : seuil provisoire"
OUI, NON = "Oui", "Non"
MAX_OUTPUT_BYTES = 1_048_576
MAX_HISTORY = 200
_REF = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:/#-]{2,79}$")
_CONTROL = re.compile(r"[\x00-\x1f\x7f]")
HUMAN_ACTIONS = frozenset({"abaisser", "confirmer"})
FIELDS = ("verdict", "motif", "evalue", "a_confirmer", "decisions", "doutes", "ecartees")


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_contract() -> dict[str, Any]:
    try:
        contract = json.loads(CONTRACT.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise InputError(f"contrat illisible : {exc}") from exc
    rule = contract.get("regle") or {}
    if rule.get("type") != "tous_les_oui" or set(rule.get("valeurs") or {}) != set(contract.get("questions") or {}):
        raise InputError("contrat invalide : règle `tous_les_oui` et une valeur par question attendues")
    return contract


def ordered(contract: dict[str, Any], names: set[str]) -> list[str]:
    return [q for q in contract["regle"]["valeurs"] if q in names]


def decide(contract: dict[str, Any], artefact: dict[str, Any] | None, reason: str, truncated: bool) -> dict[str, Any]:
    """Verdict d'un passage Laya. Plancher : tout ce qui n'est pas un « non » sûr et complet donne `Oui`."""
    rule = contract["regle"]
    questions = list(rule["valeurs"])
    result = (artefact or {}).get("decision") or {}
    values = result.get(rule["cle"])
    if artefact is None or artefact.get("erreur") or not isinstance(values, list):
        return {"verdict": OUI, "motif": f"non_evalue:{reason or 'echec_canal_laya'}", "evalue": False, "a_confirmer": True,
                "decisions": [], "doutes": []}
    yes = [q for q in questions if rule["valeurs"][q] in values]
    doubts = [q for q in questions if q in (result.get("doutes") or []) and q not in yes]
    if yes:
        return {"verdict": OUI, "motif": "decision:" + ",".join(yes), "evalue": True, "a_confirmer": False,
                "decisions": yes, "doutes": doubts}
    if doubts:
        return {"verdict": OUI, "motif": "doute:" + ",".join(doubts), "evalue": True, "a_confirmer": True,
                "decisions": [], "doutes": doubts}
    if result.get("route") != "auto":
        return {"verdict": OUI, "motif": f"non_evalue:route_{result.get('route')}", "evalue": False, "a_confirmer": True,
                "decisions": [], "doutes": []}
    if truncated:
        return {"verdict": OUI, "motif": "doute:source_tronquee", "evalue": True, "a_confirmer": True,
                "decisions": [], "doutes": []}
    return {"verdict": NON, "motif": rule.get("motif_aucun", "aucune_decision_touchee"), "evalue": True, "a_confirmer": False,
            "decisions": [], "doutes": []}


def fingerprint(data: dict[str, Any]) -> str:
    body = {k: data.get(k) for k in FIELDS}
    body["historique"] = data.get("historique")
    return sha16(json.dumps(body, ensure_ascii=False, sort_keys=True))


def read_existing(path: Path) -> tuple[dict[str, Any] | None, str]:
    """(données, cause) : None et `` si absent ; None et la cause si illisible, invalide ou modifié à la main."""
    if not path.exists() and not path.is_symlink():
        return None, ""
    if path.is_symlink() or not path.is_file():
        return None, "fichier_refuse"
    if path.stat().st_size > MAX_OUTPUT_BYTES:
        return None, "fichier_trop_gros"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None, "fichier_illisible"
    if not isinstance(data, dict) or data.get("verdict") not in (OUI, NON) or not isinstance(data.get("historique"), list):
        return None, "fichier_invalide"
    if data.get("empreinte") != fingerprint(data):
        return None, "fichier_modifie"
    return data, ""


def existing_or_fail(path: Path) -> dict[str, Any] | None:
    data, cause = read_existing(path)
    if cause:
        raise InputError(f"{OUTPUT_NAME} refusé ({cause}) : le corriger ou le retirer, puis relancer `evaluer`")
    return data


def write_output(path: Path, data: dict[str, Any]) -> None:
    """Écriture atomique par fichier temporaire créé de façon exclusive (jamais un lien symbolique suivi)."""
    history = data["historique"]
    if len(history) > MAX_HISTORY:
        human = [h for h in history if h.get("action") in HUMAN_ACTIONS]
        slots = MAX_HISTORY - len(human)
        others = [h for h in history if h.get("action") not in HUMAN_ACTIONS][-slots:] if slots > 0 else []
        kept = {id(h) for h in human + others}
        data["historique"] = [h for h in history if id(h) in kept]
    data["empreinte"] = fingerprint(data)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def merge(contract: dict[str, Any], prev: dict[str, Any] | None, new: dict[str, Any], warnings: list[str]) -> dict[str, Any]:
    """Relance monotone : le verdict ne descend jamais ; après un abaissement humain, seules les catégories non écartées
    remontent le verdict."""
    if prev is None:
        return {**new, "ecartees": []}
    excluded = set(prev.get("ecartees") or [])
    decisions = set(prev.get("decisions") or []) | set(new["decisions"])
    doubts = (set(prev.get("doutes") or []) | set(new["doutes"])) - decisions
    if prev["verdict"] == NON and excluded:
        fresh = set(new["decisions"]) - excluded
        fresh_doubts = set(new["doutes"]) - excluded
        if not new["evalue"]:
            warnings.append(f"passage non évalué ({new['motif']}) après un abaissement humain : décision humaine conservée")
            return {**{k: prev.get(k) for k in FIELDS}}
        if fresh:
            return {"verdict": OUI, "motif": "decision:" + ",".join(ordered(contract, fresh)), "evalue": True, "a_confirmer": False,
                    "decisions": ordered(contract, fresh), "doutes": ordered(contract, fresh_doubts - fresh), "ecartees": sorted(excluded)}
        if fresh_doubts:
            return {"verdict": OUI, "motif": "doute:" + ",".join(ordered(contract, fresh_doubts)), "evalue": True, "a_confirmer": True,
                    "decisions": [], "doutes": ordered(contract, fresh_doubts), "ecartees": sorted(excluded)}
        return {**{k: prev.get(k) for k in FIELDS}}
    if prev["verdict"] == OUI or new["verdict"] == OUI:
        source = new if new["verdict"] == OUI else prev
        motif = "decision:" + ",".join(ordered(contract, decisions)) if decisions else source["motif"]
        confirmed = prev["verdict"] == OUI and not prev.get("a_confirmer") and not set(new["doutes"]) - set(prev.get("doutes") or [])
        return {"verdict": OUI, "motif": motif, "evalue": bool(new["evalue"] or prev.get("evalue")),
                "a_confirmer": not decisions and not confirmed, "decisions": ordered(contract, decisions), "doutes": ordered(contract, doubts),
                "ecartees": sorted(excluded)}
    return {**new, "ecartees": sorted(excluded)}


def base_document(contract: dict[str, Any], issue: str, prev: dict[str, Any] | None) -> dict[str, Any]:
    return {"version": 1, "issue": issue, "genere_le": now(),
            "contrat": {"id": contract["id"], "version": contract["version"], "questions": len(contract["questions"]),
                        "min_confidence": contract["min_confidence"], "note": NOTE},
            "historique": list((prev or {}).get("historique") or [])}


def project_and_path(args: argparse.Namespace) -> tuple[Path, str, Path]:
    projet = Path(args.projet).resolve()
    if not projet.is_dir():
        raise InputError(f"projet introuvable : {projet}")
    issue = review.check_issue(args.issue)
    return projet, issue, review.output_path(projet, OUTPUT_NAME, issue)


def record(laya_dir: Path, task: str, stack: str, artefact: Path) -> str:
    """Journal des passages (best-effort) : `ok` ou la cause."""
    cmd = [sys.executable, str(laya_dir / "laya_journal.py"), "record", "--task", task, "--stack", stack,
           "--decision", "impact-structurant", "--contract", str(CONTRACT), "--artefact", str(artefact)]
    try:
        done = run(cmd, 60)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return type(exc).__name__
    return "ok" if done.returncode == 0 else f"code {done.returncode}"


def evaluate(args: argparse.Namespace) -> dict[str, Any]:
    projet, issue, out_path = project_and_path(args)
    if not 1_000 <= args.limite <= MAX_LIMIT:
        raise InputError(f"--limite : entre 1000 et {MAX_LIMIT}")
    contract = load_contract()
    prev = existing_or_fail(out_path)
    sources: list[tuple[str, str]] = []
    for value, label in ((args.demande, "Demande"), (args.capacites, "Capacités touchées"), (args.cadrage, "Cadrage")):
        if value:
            _, text = read_source(projet, value, label.lower())
            if text.strip():
                sources.append((label, text))
    warnings: list[str] = []
    trace: dict[str, Any] = {}
    described: list[dict[str, Any]] = []
    if not any(name == "Demande" for name, _ in sources):
        new = decide(contract, None, "sources_absentes", False)
        trace["service"] = {"mode": "aucun", "etat": "non_sollicite"}
    else:
        extract, described = build_extract(sources, args.limite)
        truncated = [s["nom"] for s in described if s["tronquee"]]
        warnings += [f"source tronquée : {name}" for name in truncated]
        laya_dir = Path(args.laya_dir) if args.laya_dir else None
        available, state = ensure_service(laya_dir, args.delai)
        trace["service"] = {"mode": "nominal" if available else "degrade", "etat": state}
        artefact = None
        reason = "" if available else "service_indisponible"
        with tempfile.TemporaryDirectory(prefix="structural-impact-") as tmp:
            extract_file = Path(tmp) / "extrait.txt"
            extract_file.write_text(extract, encoding="utf-8")
            if available:
                out = Path(tmp) / "mesure.json"
                artefact = measure(laya_dir, CONTRACT, extract_file, out)  # type: ignore[arg-type]
                if artefact is None:
                    reason = "echec_canal_laya"
                else:
                    trace["journal"] = record(laya_dir, args.task or issue, args.stack or projet.name, out)  # type: ignore[arg-type]
        new = decide(contract, artefact, reason, bool(truncated))
    verdict = merge(contract, prev, new, warnings)
    data = base_document(contract, issue, prev)
    data.update(verdict)
    data.update({"service": trace["service"], "sources": described, "avertissements": warnings})
    data["historique"].append({"le": data["genere_le"], "action": "evaluer", "verdict": verdict["verdict"],
                               "motif": verdict["motif"], "passage": new["motif"], "cadrage": bool(args.cadrage)})
    write_output(out_path, data)
    return report(data, out_path, trace.get("journal"))


def raise_verdict(args: argparse.Namespace) -> dict[str, Any]:
    projet, issue, out_path = project_and_path(args)
    contract = load_contract()
    unknown = [c for c in args.categorie if c not in contract["questions"]]
    if unknown:
        raise InputError(f"catégorie inconnue du contrat : {', '.join(unknown)}")
    motif = _CONTROL.sub(" ", args.motif).strip()
    if not motif or len(motif) > 200:
        raise InputError("--motif : texte d'une ligne, 200 caractères au plus")
    prev = existing_or_fail(out_path)
    data = base_document(contract, issue, prev)
    decisions = ordered(contract, set((prev or {}).get("decisions") or []) | set(args.categorie))
    doubts = ordered(contract, set((prev or {}).get("doutes") or []) - set(decisions))
    excluded = sorted(set((prev or {}).get("ecartees") or []) - set(args.categorie))
    data.update({"verdict": OUI, "motif": "decision:" + ",".join(decisions), "evalue": bool((prev or {}).get("evalue")),
                 "a_confirmer": False, "decisions": decisions, "doutes": doubts, "ecartees": excluded,
                 "service": (prev or {}).get("service"), "sources": (prev or {}).get("sources") or [], "avertissements": []})
    data["historique"].append({"le": data["genere_le"], "action": "relever", "verdict": OUI, "categories": list(args.categorie),
                               "motif_agent": motif})
    write_output(out_path, data)
    return report(data, out_path, None)


def lower(args: argparse.Namespace) -> dict[str, Any]:
    projet, issue, out_path = project_and_path(args)
    check_reference(args.reference)
    contract = load_contract()
    prev = existing_or_fail(out_path)
    if prev is None:
        raise InputError(f"{OUTPUT_NAME} absent : lancer `evaluer` avant d'abaisser")
    if prev["verdict"] == NON:
        raise InputError("verdict déjà `Non` : rien à abaisser")
    data = base_document(contract, issue, prev)
    excluded = ordered(contract, set(prev.get("ecartees") or []) | set(prev.get("decisions") or []) | set(prev.get("doutes") or []))
    data.update({"verdict": NON, "motif": f"abaisse_par_humain:{args.reference}", "evalue": bool(prev.get("evalue")),
                 "a_confirmer": False, "decisions": [], "doutes": [], "ecartees": excluded,
                 "service": prev.get("service"), "sources": prev.get("sources") or [], "avertissements": []})
    data["historique"].append({"le": data["genere_le"], "action": "abaisser", "verdict": NON, "reference": args.reference,
                               "avant": prev["motif"]})
    write_output(out_path, data)
    return report(data, out_path, None)


def check_reference(reference: str) -> str:
    if not reference or not _REF.match(reference):
        raise InputError("--reference : identifiant du commentaire de l'humain requis (3 à 80 caractères, sans espace)")
    return reference


def confirm(args: argparse.Namespace) -> dict[str, Any]:
    projet, issue, out_path = project_and_path(args)
    check_reference(args.reference)
    contract = load_contract()
    prev = existing_or_fail(out_path)
    if prev is None or prev["verdict"] != OUI or not prev.get("a_confirmer"):
        raise InputError("seul un verdict `Oui` à confirmer se confirme")
    data = base_document(contract, issue, prev)
    data.update({k: prev.get(k) for k in FIELDS})
    data.update({"a_confirmer": False, "service": prev.get("service"), "sources": prev.get("sources") or [], "avertissements": []})
    data["historique"].append({"le": data["genere_le"], "action": "confirmer", "verdict": OUI, "reference": args.reference,
                               "motif": prev["motif"]})
    write_output(out_path, data)
    return report(data, out_path, None)


def read_verdict(args: argparse.Namespace) -> tuple[int, dict[str, Any]]:
    projet = Path(args.projet).resolve()
    if not projet.is_dir():
        raise InputError(f"projet introuvable : {projet}")
    issue = review.check_issue(args.issue)
    try:
        out_path = review.output_path(projet, OUTPUT_NAME, issue)
    except review.ReviewError:
        return 1, {"verdict": OUI, "motif": "non_evalue:sortie_refusee", "evalue": False, "a_confirmer": True, "decisions": [],
                   "doutes": [], "ecartees": [], "sortie": None}
    data, cause = read_existing(out_path)
    if data is None:
        cause = cause or "fichier_absent"
        return 1, {"verdict": OUI, "motif": f"non_evalue:{cause}", "evalue": False, "a_confirmer": True, "decisions": [],
                   "doutes": [], "ecartees": [], "sortie": str(out_path)}
    return 0, report(data, out_path, None)


def report(data: dict[str, Any], out_path: Path, journal: str | None) -> dict[str, Any]:
    out = {k: data.get(k) for k in FIELDS}
    out.update({"sortie": str(out_path), "service": data.get("service"), "journal": journal,
                "avertissements": data.get("avertissements") or [], "calibration": NOTE})
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="commande", required=True)

    def common(p: argparse.ArgumentParser) -> None:
        p.add_argument("--projet", required=True, help="répertoire du projet")
        p.add_argument("--issue", default=review.DEFAULT_ISSUE, help="identifiant de l'issue (répertoire de relecture)")

    p = sub.add_parser("evaluer")
    common(p)
    p.add_argument("--demande", required=True, help="fichier de l'intention capturée ou de la demande, sous le projet")
    p.add_argument("--capacites", help="fichier des capacités touchées, sous le projet")
    p.add_argument("--cadrage", help="fichier de la demande cadrée (relance d'Inception), sous le projet")
    p.add_argument("--laya-dir", default=os.environ.get("LAYA_SCRIPTS_DIR"), help="répertoire `scripts/` de la skill `laya` ($LAYA_SCRIPTS_DIR)")
    p.add_argument("--delai", type=int, default=DEFAULT_DELAY, help="attente du service en secondes avant le mode dégradé")
    p.add_argument("--limite", type=int, default=DEFAULT_LIMIT, help="taille de l'extrait lu par Laya, en caractères")
    p.add_argument("--task", help="identifiant de la tâche (journal ; défaut : l'issue)")
    p.add_argument("--stack", help="nom du projet (journal)")
    p = sub.add_parser("relever")
    common(p)
    p.add_argument("--categorie", action="append", required=True, help="catégorie du contrat (répétable)")
    p.add_argument("--motif", required=True, help="justification de l'agent, une ligne")
    p = sub.add_parser("abaisser")
    common(p)
    p.add_argument("--reference", required=True, help="identifiant du commentaire de l'humain qui abaisse le verdict")
    p = sub.add_parser("confirmer")
    common(p)
    p.add_argument("--reference", required=True, help="identifiant du commentaire de l'humain qui garde le `Oui` à confirmer")
    p = sub.add_parser("lire")
    common(p)
    args = parser.parse_args(argv)
    try:
        if args.commande == "lire":
            code, result = read_verdict(args)
        else:
            code, result = 0, {"evaluer": evaluate, "relever": raise_verdict, "abaisser": lower, "confirmer": confirm}[args.commande](args)
    except (InputError, review.ReviewError) as exc:
        sys.stderr.write(f"structural_impact : {exc}\n")
        return 2
    sys.stdout.write(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
