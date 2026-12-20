#!/usr/bin/env python3
"""Scoring Laya des plateformes data : contrat de questions, appel au service, agrégation pondérée déterministe.

  scoring_plateformes.py --contexte F [--plateformes p1,p2] [--poids usage=40,simplicite=30,securite=30]
                          [--contract C] [--laya-dir D] [--delai 180] [--max-len N] [--out F]

Ordre :
  1. le contexte client (fichier `--contexte`, obligatoire) décrit l'organisation : écosystème existant, cas d'usage
     principaux, contraintes (budget, réglementation, compétences) ;
  2. les fiches `plateformes/<nom>.md` de la skill sont jointes au contexte pour former le document ;
  3. le contrat `plateformes/scoring-plateformes.questions.json` est filtré sur les plateformes demandées, le service
     Laya est démarré une fois (skill `laya`, `--laya-dir` = son répertoire `scripts/`, sinon `$LAYA_SCRIPTS_DIR`) et
     appelé en une seule passe ;
  4. l'agrégation est déterministe côté script : score d'un critère = probabilité du « oui » de Laya (0 à 1), total
     pondéré par plateforme, classement. Laya ne choisit jamais : le script classe, l'humain décide.

Échec fermé : service indisponible, réponse incomplète, réponse en doute (`abstention`, `low_confidence`, confiance
sous le seuil du contrat) → plateforme `non_evalue`, jamais de score implicite ni de recommandation sur données
partielles (`recommandation: humain`). Le TCO (`cout_plateformes.py`) et la matrice pondérée
(`gabarits/matrice-decision-donnees.md`) restent la source de vérité : les scores Laya sont indicatifs
(calibration du seuil différée).

Écrit le JSON d'artefact sur stdout ou dans `--out` ; le tableau lisible va sur stderr. Aucune écriture ailleurs.
L'arrêt du service est fait par l'appelant (`laya_ensure.py stop`).

Codes retour : 0 (évaluation faite, y compris `non_evalue`) ; 2 (entrée invalide, rien d'appelé) ;
3 (service indisponible ou délai dépassé pendant l'attente) ; 4 (contrat ou réponse invalide).
Python >= 3.9, bibliothèque standard.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
CONTRACT = HERE / "plateformes" / "scoring-plateformes.questions.json"
PLATEFORMES_DIR = HERE.parent / "plateformes"
DOUBT_STATES = ("abstained", "unevaluated")
MAX_CONTEXT_CHARS = 20_000
ENSURE_TIMEOUT = 60
CALL_TIMEOUT = 300


class InputError(Exception):
    """Entrée ou appel invalide ; `code` : 2 (entrée), 3 (service), 4 (contrat/réponse)."""

    def __init__(self, message: str, code: int = 2):
        super().__init__(message)
        self.code = code


def load_contract(path: Path) -> dict[str, Any]:
    """Contrat JSON valide : questions non vides de type `noul`, seuil et max_len cohérents."""
    try:
        contract = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise InputError(f"contrat illisible : {path} ({exc})", 4)
    questions = contract.get("questions")
    if not isinstance(questions, dict) or not questions:
        raise InputError("contrat invalide : questions absentes ou vides", 4)
    for name, question in questions.items():
        if not isinstance(question, dict) or question.get("type") != "noul" or not question.get("instructions"):
            raise InputError(f"contrat invalide : question {name} (type noul + instructions requis)", 4)
    min_confidence = contract.get("min_confidence")
    if not isinstance(min_confidence, (int, float)) or not 0.0 <= float(min_confidence) <= 1.0:
        raise InputError("contrat invalide : min_confidence dans [0, 1]", 4)
    if not isinstance(contract.get("max_len"), int) or contract["max_len"] <= 0:
        raise InputError("contrat invalide : max_len entier positif", 4)
    return contract


def parse_poids(raw: str | None, contract: dict[str, Any]) -> dict[str, float]:
    """Poids par critère en pourcentages ; défaut = poids_defaut du contrat ; la somme doit valoir 100."""
    criteres = contract.get("meta", {}).get("criteres")
    if not isinstance(criteres, dict) or not criteres:
        raise InputError("contrat invalide : meta.criteres absent ou vide", 4)
    poids = {name: float(info.get("poids_defaut", 0)) for name, info in criteres.items()}
    if raw:
        for part in raw.split(","):
            part = part.strip()
            if not part or "=" not in part:
                raise InputError(f"poids invalide : {part!r} (format critere=pourcentage)")
            name, _, value = part.partition("=")
            name = name.strip()
            if name not in criteres:
                raise InputError(f"poids invalide : critère inconnu {name!r} (connus : {', '.join(criteres)})")
            try:
                poids[name] = float(value)
            except ValueError:
                raise InputError(f"poids invalide : {value!r} (nombre attendu)")
    if any(value < 0 for value in poids.values()) or abs(sum(poids.values()) - 100.0) > 1e-6:
        raise InputError(f"poids invalides : la somme doit valoir 100 (reçu : {sum(poids.values()):g})")
    return poids


def known_plateformes(contract: dict[str, Any]) -> list[str]:
    """Plateformes du contrat, déduites des clés de questions `<plateforme>__<critere>`."""
    found: list[str] = []
    for name in contract["questions"]:
        platform = name.rsplit("__", 1)[0]
        if platform not in found:
            found.append(platform)
    return found


def select_plateformes(raw: str | None, contract: dict[str, Any]) -> list[str]:
    """Sous-ensemble de plateformes demandé ; défaut = toutes celles du contrat."""
    all_platforms = known_plateformes(contract)
    if not raw:
        return all_platforms
    asked = [part.strip() for part in raw.split(",") if part.strip()]
    unknown = [name for name in asked if name not in all_platforms]
    if unknown:
        raise InputError(f"plateformes inconnues : {', '.join(unknown)} (connues : {', '.join(all_platforms)})")
    return asked


def read_context(path: Path) -> str:
    """Contexte client : fichier lisible, non vide, borné (le serveur tronque le document au-delà de 50 000 caractères)."""
    if path.is_symlink() or not path.is_file():
        raise InputError(f"contexte refusé (lien symbolique ou absent) : {path}")
    if path.stat().st_size > 2_097_152:
        raise InputError(f"contexte trop gros : {path}")
    text = path.read_text(encoding="utf-8", errors="replace").strip()
    if not text:
        raise InputError(f"contexte vide : {path}")
    if len(text) > MAX_CONTEXT_CHARS:
        raise InputError(f"contexte trop long ({len(text)} > {MAX_CONTEXT_CHARS} caractères) : {path}")
    return text


def build_document(context: str, plateformes: list[str]) -> str:
    """Contexte client + fiches des plateformes sélectionnées (une seule passe Laya)."""
    parts = ["# Contexte client", context]
    for name in plateformes:
        card = PLATEFORMES_DIR / f"{name}.md"
        if card.is_symlink() or not card.is_file():
            raise InputError(f"fiche plateforme absente : {card}")
        parts.append(f"# Plateforme — {name}\n" + card.read_text(encoding="utf-8", errors="replace"))
    return "\n\n".join(parts)


def select_questions(contract: dict[str, Any], plateformes: list[str]) -> dict[str, Any]:
    """Copie du contrat restreinte aux questions des plateformes sélectionnées."""
    prefixes = tuple(f"{name}__" for name in plateformes)
    questions = {name: question for name, question in contract["questions"].items() if name.startswith(prefixes)}
    missing = [name for name in plateformes if not any(key.startswith(f"{name}__") for key in questions)]
    if missing:
        raise InputError(f"aucune question au contrat pour : {', '.join(missing)}", 4)
    return {**contract, "questions": questions}


def laya_dir_from(args: argparse.Namespace) -> Path:
    raw = args.laya_dir or os.environ.get("LAYA_SCRIPTS_DIR")
    if not raw:
        raise InputError("skill laya introuvable : passer --laya-dir ou définir $LAYA_SCRIPTS_DIR")
    path = Path(raw).expanduser().resolve()
    if not (path / "laya_ensure.py").is_file() or not (path / "laya_call.py").is_file():
        raise InputError(f"répertoire de scripts laya invalide : {path}")
    return path


def ensure_service(laya_dir: Path, delai: int) -> None:
    """Démarre ou attend le service (skill `laya`) ; code 3 si indisponible — jamais de score par défaut."""
    script = laya_dir / "laya_ensure.py"
    if not script.is_file():
        raise InputError(f"skill laya introuvable : {script}")
    try:
        result = subprocess.run([sys.executable, str(script), "ensure"], capture_output=True, text=True, timeout=delai + ENSURE_TIMEOUT)
    except subprocess.TimeoutExpired:
        raise InputError(f"laya_ensure.py : délai dépassé ({delai} s)", 3)
    if result.returncode == 3:
        raise InputError("laya-serve indisponible : échec fermé, jamais de score par défaut", 3)
    if result.returncode != 0:
        raise InputError(f"laya_ensure.py : code {result.returncode} — {result.stderr.strip()[:200]}", 3)


def call_laya(laya_dir: Path, contract: dict[str, Any], document: str) -> dict[str, Any]:
    """Appel `/v1/systemone` via `laya_call.py` (contrat en fichier temporaire, document sur stdin)."""
    script = laya_dir / "laya_call.py"
    if not script.is_file():
        raise InputError(f"skill laya introuvable : {script}")
    with tempfile.NamedTemporaryFile("w", suffix=".questions.json", delete=False, encoding="utf-8") as tmp:
        json.dump(contract, tmp, ensure_ascii=False)
        contract_path = Path(tmp.name)
    try:
        try:
            result = subprocess.run(
                [sys.executable, str(script), "--contract", str(contract_path), "--doc", "-"],
                input=document, capture_output=True, text=True, timeout=CALL_TIMEOUT,
            )
        except subprocess.TimeoutExpired:
            raise InputError(f"laya_call.py : délai dépassé ({CALL_TIMEOUT} s)", 3)
        if result.returncode == 3:
            raise InputError("laya-serve indisponible pendant l'appel : échec fermé", 3)
        if result.returncode != 0:
            raise InputError(f"laya_call.py : code {result.returncode} — {result.stderr.strip()[:200]}", 4)
        try:
            payload = json.loads(result.stdout)
        except json.JSONDecodeError as exc:
            raise InputError(f"réponse Laya non JSON : {exc}", 4)
    finally:
        contract_path.unlink(missing_ok=True)
    answers = payload.get("answers") if isinstance(payload, dict) else None
    if not isinstance(answers, dict) or set(contract["questions"]) - set(answers):
        raise InputError("réponse Laya incomplète : questions manquantes", 4)
    return answers


def in_doubt(answer: Any, min_confidence: float) -> bool:
    """Doute (miroir de `laya_rules._in_doubt`) : abstention, faible confiance déclarée ou confiance sous le seuil."""
    if not isinstance(answer, dict):
        return True
    if answer.get("abstention") in DOUBT_STATES or answer.get("low_confidence") is True:
        return True
    certainty = answer.get("answer_confidence")
    return isinstance(certainty, (int, float)) and float(certainty) < min_confidence


def probability(answer: Any) -> float | None:
    """Probabilité du « oui » (champ `noul`, 0 à 1) ; None si absente ou invalide."""
    if not isinstance(answer, dict):
        return None
    value = answer.get("noul")
    if not isinstance(value, (int, float)) or not 0.0 <= float(value) <= 1.0:
        return None
    return float(value)


def aggregate(answers: dict[str, Any], contract: dict[str, Any], plateformes: list[str], poids: dict[str, float]) -> dict[str, Any]:
    """Scores par critère et total pondéré par plateforme ; échec fermé critère par critère."""
    min_confidence = float(contract["min_confidence"])
    result: dict[str, Any] = {}
    for name in plateformes:
        scores: dict[str, Any] = {}
        for critere in poids:
            answer = answers.get(f"{name}__{critere}")
            if in_doubt(answer, min_confidence):
                scores[critere] = {"score": None, "statut": "non_evalue", "motif": "doute_laya"}
            elif probability(answer) is None:
                scores[critere] = {"score": None, "statut": "non_evalue", "motif": "reponse_invalide"}
            else:
                scores[critere] = {"score": probability(answer), "statut": "evalue"}
        if all(entry["statut"] == "evalue" for entry in scores.values()):
            total = round(sum(poids[critere] * scores[critere]["score"] for critere in poids) / 100.0, 4)
            result[name] = {"statut": "evalue", "scores": scores, "total_pondere": total}
        else:
            motifs = sorted({entry["motif"] for entry in scores.values() if entry["statut"] != "evalue"})
            result[name] = {"statut": "non_evalue", "motifs": motifs, "scores": scores, "total_pondere": None}
    return result


def _classement(evaluated: dict[str, float]) -> list[dict[str, Any]]:
    return [{"plateforme": name, "total_pondere": total} for name, total in sorted(evaluated.items(), key=lambda item: (-item[1], item[0]))]


def recommandation(scores: dict[str, Any], plateformes: list[str]) -> dict[str, Any]:
    """Classement déterministe ; `humain` si au moins une plateforme `non_evalue` ou ex æquo en tête (échec fermé)."""
    evaluated = {name: scores[name]["total_pondere"] for name in plateformes if scores[name]["statut"] == "evalue"}
    if len(evaluated) != len(plateformes):
        return {"recommandation": "humain", "motif": "plateformes_non_evaluees", "classement": _classement(evaluated)}
    if not evaluated:
        return {"recommandation": "humain", "motif": "aucune_plateforme_evaluee", "classement": []}
    top = max(evaluated.values())
    leaders = sorted(name for name, total in evaluated.items() if abs(total - top) < 1e-9)
    if len(leaders) > 1:
        return {"recommandation": "humain", "motif": f"ex_aequo:{','.join(leaders)}", "classement": _classement(evaluated)}
    return {"recommandation": leaders[0], "motif": "meilleur_total_pondere", "classement": _classement(evaluated)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--contexte", type=Path, required=True, help="fichier de contexte client (obligatoire)")
    parser.add_argument("--plateformes", help="plateformes à évaluer (séparées par des virgules ; défaut = toutes)")
    parser.add_argument("--poids", help="poids par critère, ex. usage=40,simplicite=30,securite=30 (défaut = contrat, somme 100)")
    parser.add_argument("--contract", type=Path, default=CONTRACT, help="contrat de questions (défaut = contrat de la skill)")
    parser.add_argument("--laya-dir", help="répertoire scripts/ de la skill laya (défaut = $LAYA_SCRIPTS_DIR)")
    parser.add_argument("--delai", type=int, default=180, help="délai d'attente du service en secondes (défaut 180)")
    parser.add_argument("--max-len", type=int, default=None, help="max_len du contrat (défaut = contrat)")
    parser.add_argument("--out", type=Path, help="fichier de sortie JSON (défaut = stdout)")
    args = parser.parse_args(argv)

    try:
        contract = load_contract(args.contract)
        poids = parse_poids(args.poids, contract)
        plateformes = select_plateformes(args.plateformes, contract)
        context = read_context(args.contexte)
        document = build_document(context, plateformes)
        restricted = select_questions(contract, plateformes)
        if args.max_len is not None:
            if args.max_len <= 0:
                raise InputError("--max-len doit être un entier positif")
            restricted["max_len"] = args.max_len
        laya_dir = laya_dir_from(args)
        ensure_service(laya_dir, args.delai)
        answers = call_laya(laya_dir, restricted, document)
    except InputError as exc:
        print(f"scoring_plateformes : {exc}", file=sys.stderr)
        return exc.code

    scores = aggregate(answers, contract, plateformes, poids)
    decision = recommandation(scores, plateformes)
    artefact = {
        "contrat": contract.get("id", "scoring-plateformes"),
        "version_contrat": contract.get("version"),
        "plateformes": plateformes,
        "poids": poids,
        "min_confidence": contract["min_confidence"],
        "note": "scores indicatifs (calibration du seuil différée) ; le TCO et la matrice pondérée restent la source de vérité",
        "scores": scores,
        **decision,
    }
    payload = json.dumps(artefact, ensure_ascii=False, indent=2)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(payload + "\n", encoding="utf-8")
    else:
        print(payload)
    lignes = ["Plateforme".ljust(20) + "Total".ljust(10) + "Statut"]
    for name in plateformes:
        total = scores[name]["total_pondere"]
        lignes.append(name.ljust(20) + (("—" if total is None else f"{total:.3f}").ljust(10) + scores[name]["statut"]))
    lignes.append(f"Recommandation : {decision['recommandation']} ({decision['motif']})")
    print("\n".join(lignes), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())