#!/usr/bin/env python3
"""Évaluateurs de règle : réponses normalisées de Laya + bloc `regle` du contrat -> décision.

Deux évaluateurs, paramétrés par le contrat de l'appelant (jamais par ce module) :

- ``premier_oui`` : chaîne ordonnée (ordre des questions du contrat) ; le premier « oui » donne la valeur.
  Une question en doute (abstention, confiance basse) bloque seulement si elle précède le premier « oui ».
- ``plus_fort_score`` : le « oui » de plus fort score donne la valeur ; à moins de ``marge`` du meilleur score,
  la question la plus tôt dans le contrat l'emporte. Une question en doute est écartée tant qu'un « oui » existe.
  ``secondaires`` (facultatif) : nom de la clé qui liste les autres « oui », du meilleur score au plus faible.

Aucun « oui » : ``humain`` / ``review`` (échec fermé), jamais de valeur par défaut. Laya ne choisit jamais.
Le seuil de confiance porte sur ``answer_confidence``, jamais sur ``confidence``.

Python >= 3.9, stdlib uniquement.
"""

from __future__ import annotations

import re
from typing import Any, Callable

HUMAIN = "humain"
YES_THRESHOLD = 0.5
DOUBT_STATES = ("abstained", "unevaluated")


class LayaError(RuntimeError):
    """Règle, réponse ou contrat inutilisable : l'appelant échoue fermé."""


class _Doubt(Exception):
    """Abstention sur une question dont la décision dépend (``premier_oui``)."""

    def __init__(self, name: str):
        self.name = name


def evidence_found(doc: str, question: dict[str, Any]) -> bool:
    """Vrai si l'extrait contient le terme de preuve de la question (champ ``preuve``, expression régulière).

    Sans champ ``preuve``, la question n'est pas soumise à la garde. Laya reconnaît un thème, pas la présence
    d'un terme précis : un « oui » sans le terme dans l'extrait lu n'est pas retenu.
    """
    pattern = question.get("preuve")
    return True if not pattern else re.search(pattern, doc, re.IGNORECASE) is not None


def _in_doubt(answer: dict[str, Any], min_confidence: float | None) -> bool:
    certainty = answer.get("answer_confidence")
    return (
        answer.get("abstention") in DOUBT_STATES
        or answer.get("low_confidence") is True
        or (min_confidence is not None and isinstance(certainty, (int, float)) and certainty < min_confidence)
    )


def _probability(answer: dict[str, Any], name: str) -> float:
    value = answer.get("noul")
    if not isinstance(value, (int, float)) or not 0.0 <= float(value) <= 1.0:
        raise LayaError(f"probabilité invalide pour {name}")
    return float(value)


def _outcome(rule: dict[str, Any], value: str, route: str, motif: str, others: list[str] | None = None) -> dict[str, Any]:
    result: dict[str, Any] = {rule["cle"]: value, "route": route, "motif": motif}
    if rule.get("secondaires"):
        result[rule["secondaires"]] = others or []
    return result


def refuse(rule: dict[str, Any], motif: str) -> dict[str, Any]:
    """Décision d'échec fermé : renvoi à l'humain."""
    return _outcome(rule, HUMAIN, "review", motif)


def _skipped(evidence: dict[str, bool] | None, name: str) -> bool:
    """Terme de preuve absent de l'extrait : « non », quel que soit le score de Laya."""
    return evidence is not None and evidence.get(name) is False


def premier_oui(rule: dict[str, Any], answers: dict[str, dict[str, Any]], evidence: dict[str, bool] | None,
                min_confidence: float | None) -> dict[str, Any]:
    try:
        for name, value in rule["valeurs"].items():
            if _skipped(evidence, name):
                continue
            answer = answers[name]
            if _in_doubt(answer, min_confidence):
                raise _Doubt(name)
            if _probability(answer, name) >= YES_THRESHOLD:
                return _outcome(rule, value, "auto", name)
        return refuse(rule, rule["motif_aucun"])
    except _Doubt as doubt:
        return refuse(rule, f"abstention_laya:{doubt.name}")


def plus_fort_score(rule: dict[str, Any], answers: dict[str, dict[str, Any]], evidence: dict[str, bool] | None,
                    min_confidence: float | None) -> dict[str, Any]:
    order = list(rule["valeurs"])
    yes: list[tuple[float, str]] = []
    doubts: list[str] = []
    for name in order:
        if _skipped(evidence, name):
            continue
        answer = answers[name]
        score = _probability(answer, name)
        if _in_doubt(answer, min_confidence):
            doubts.append(name)
        elif score >= YES_THRESHOLD:
            yes.append((score, name))
    if yes:
        top = max(score for score, _ in yes)
        best = min((name for score, name in yes if score >= top - rule.get("marge", 0.0)), key=order.index)
        others = sorted((item for item in yes if item[1] != best), key=lambda item: (-item[0], order.index(item[1])))
        return _outcome(rule, rule["valeurs"][best], "auto", best, [rule["valeurs"][name] for _, name in others])
    if doubts:
        return refuse(rule, f"abstention_laya:{doubts[0]}")
    return refuse(rule, rule["motif_aucun"])


EVALUATORS: dict[str, Callable[..., dict[str, Any]]] = {"premier_oui": premier_oui, "plus_fort_score": plus_fort_score}


def check_rule(contract: dict[str, Any]) -> dict[str, Any]:
    """Valide le bloc ``regle`` face aux questions du contrat ; retourne la règle normalisée.

    Le contrat est l'unique source : ``valeurs`` doit nommer exactement les questions, dans leur ordre.
    Toute dérive échoue fermé.
    """
    rule = contract.get("regle")
    if not isinstance(rule, dict):
        raise LayaError("contrat invalide: regle absente")
    if rule.get("type") not in EVALUATORS:
        raise LayaError(f"contrat invalide: regle.type parmi {', '.join(EVALUATORS)}")
    for key in ("artefact", "cle", "motif_aucun"):
        if not isinstance(rule.get(key), str) or not rule[key]:
            raise LayaError(f"contrat invalide: regle.{key}")
    values = rule.get("valeurs")
    if not isinstance(values, dict) or not all(isinstance(value, str) and value for value in values.values()):
        raise LayaError("contrat invalide: regle.valeurs")
    if list(values) != list(contract["questions"]):
        raise LayaError("contrat invalide: regle.valeurs différent des questions (noms ou ordre)")
    if HUMAIN in values.values():
        raise LayaError(f"contrat invalide: valeur réservée « {HUMAIN} »")
    secondaires = rule.get("secondaires")
    if secondaires is not None and (rule["type"] != "plus_fort_score" or not isinstance(secondaires, str) or not secondaires):
        raise LayaError("contrat invalide: regle.secondaires")
    if rule["type"] != "plus_fort_score":
        if "marge" in rule:
            raise LayaError("contrat invalide: regle.marge")
        return dict(rule)
    margin = rule.get("marge", 0.0)
    if isinstance(margin, bool) or not isinstance(margin, (int, float)) or not 0.0 <= margin < 1.0:
        raise LayaError("contrat invalide: regle.marge")
    return {**rule, "marge": float(margin)}


def decide(rule: dict[str, Any], answers: dict[str, dict[str, Any]], evidence: dict[str, bool] | None = None,
           min_confidence: float | None = None) -> dict[str, Any]:
    """Décision pour une règle normalisée (``check_rule``). Réponses incomplètes : échec fermé."""
    missing = set(rule["valeurs"]) - set(answers)
    if missing:
        raise LayaError(f"réponses Laya incomplètes: {sorted(missing)}")
    return EVALUATORS[rule["type"]](rule, answers, evidence, min_confidence)
