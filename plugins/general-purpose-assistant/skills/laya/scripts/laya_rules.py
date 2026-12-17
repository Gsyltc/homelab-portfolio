#!/usr/bin/env python3
"""Évaluateurs de règle : réponses normalisées de Laya + bloc `regle` du contrat -> décision.

Quatre évaluateurs, paramétrés par le contrat de l'appelant (jamais par ce module) :

- ``premier_oui`` : chaîne ordonnée (ordre des questions du contrat) ; le premier « oui » donne la valeur.
  Une question en doute (abstention, confiance basse) bloque seulement si elle précède le premier « oui ».
- ``plus_fort_score`` : le « oui » de plus fort score donne la valeur ; à moins de ``marge`` du meilleur score,
  la question la plus tôt dans le contrat l'emporte. Une question en doute est écartée tant qu'un « oui » existe.
  ``secondaires`` (facultatif) : nom de la clé qui liste les autres « oui », du meilleur score au plus faible.
- ``etapes`` : étapes ordonnées, chacune sur une ou plusieurs questions. Le premier « oui » d'une étape donne sa valeur,
  ou un renvoi à l'humain (``renvoi``). Une étape peut être exclue (``exclusion``) quand le signal d'exclusion du contrat
  est présent près du terme de son mode, ou affinée (``affinage``) par une question de plus. Aucune étape ne tranche :
  ``defaut`` (valeur automatique) s'il existe, sinon ``humain``.

- ``tous_les_oui`` : usage multi-étiquettes. Tous les « oui » confiants donnent la liste des valeurs (ordre du contrat,
  sans doublon) ; ``doutes`` liste les questions en doute (ordre du contrat). Route ``auto`` sans doute, ``review`` sinon.
  Aucun « oui » ni doute : liste vide, ``auto``, motif ``motif_aucun``.

Sans ``defaut``, aucun « oui » : ``humain`` / ``review`` (échec fermé), sauf ``tous_les_oui`` (liste vide, ``auto``).
Laya ne choisit jamais.
Le seuil de confiance porte sur ``answer_confidence``, jamais sur ``confidence``.

Python >= 3.9, stdlib uniquement.
"""

from __future__ import annotations

import re
from typing import Any, Callable

HUMAIN = "humain"
YES_THRESHOLD = 0.5
DOUBT_STATES = ("abstained", "unevaluated")
DOUBTS_KEY = "doutes"
RESERVED_KEYS = (DOUBTS_KEY, "route", "motif", "exclusions")  # clés de décision que ``cle`` ne peut pas prendre (tous_les_oui)
ALL_YES_FORBIDDEN = ("sans_information", "secondaires", "marge", "defaut", "etapes")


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
    return True if not question.get("preuve") else _search(question["preuve"], doc) is not None


def _search(pattern: str, text: str) -> re.Match[str] | None:
    try:
        return re.search(pattern, text, re.IGNORECASE)
    except re.error as exc:
        raise LayaError(f"contrat invalide: expression régulière ({exc})") from exc


def paid_signals(doc: str, contract: dict[str, Any]) -> dict[str, bool]:
    """Pour chaque mode de ``exclusion_payante.termes`` : le signal figure-t-il près d'un terme du mode ?

    Règle du champ ``exclusion_payante`` du contrat : ``termes`` (une expression par mode), ``signal``, ``fenetre``
    (caractères de part et d'autre du terme). Laya ne distingue pas une offre gratuite d'une offre payante : la lecture
    est lexicale. Sans champ : aucun mode n'est exclu.
    """
    rule = contract.get("exclusion_payante")
    if not rule:
        return {}
    try:
        signal, window = re.compile(rule["signal"], re.IGNORECASE), int(rule["fenetre"])
        return {
            mode: any(signal.search(doc[max(0, m.start() - window): m.end() + window]) is not None
                      for m in re.finditer(terms, doc, re.IGNORECASE))
            for mode, terms in rule["termes"].items()
        }
    except (re.error, KeyError, TypeError, ValueError, AttributeError) as exc:
        raise LayaError(f"contrat invalide: exclusion_payante ({type(exc).__name__})") from exc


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


def outcome(rule: dict[str, Any], value: str, route: str, motif: str, others: list[str] | None = None) -> dict[str, Any]:
    result: dict[str, Any] = {rule["cle"]: value, "route": route, "motif": motif}
    if rule.get("secondaires"):
        result[rule["secondaires"]] = others or []
    return result


def refuse(rule: dict[str, Any], motif: str) -> dict[str, Any]:
    """Décision d'échec fermé : renvoi à l'humain."""
    return outcome(rule, HUMAIN, "review", motif)


def _skipped(evidence: dict[str, bool] | None, name: str) -> bool:
    """Terme de preuve absent de l'extrait : « non », quel que soit le score de Laya."""
    return evidence is not None and evidence.get(name) is False


def _is_yes(answers: dict[str, dict[str, Any]], evidence: dict[str, bool] | None, min_confidence: float | None,
            name: str) -> bool:
    """« Oui » confiant ; un doute renvoie à l'humain (``_Doubt``). Terme de preuve absent : « non »."""
    if _skipped(evidence, name):
        return False
    answer = answers[name]
    if _in_doubt(answer, min_confidence):
        raise _Doubt(name)
    return _probability(answer, name) >= YES_THRESHOLD


def premier_oui(rule: dict[str, Any], answers: dict[str, dict[str, Any]], evidence: dict[str, bool] | None,
                min_confidence: float | None, paid: dict[str, bool] | None = None) -> dict[str, Any]:
    try:
        for name, value in rule["valeurs"].items():
            if _is_yes(answers, evidence, min_confidence, name):
                return outcome(rule, value, "auto", name)
        return refuse(rule, rule["motif_aucun"])
    except _Doubt as doubt:
        return refuse(rule, f"abstention_laya:{doubt.name}")


def plus_fort_score(rule: dict[str, Any], answers: dict[str, dict[str, Any]], evidence: dict[str, bool] | None,
                    min_confidence: float | None, paid: dict[str, bool] | None = None) -> dict[str, Any]:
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
        return outcome(rule, rule["valeurs"][best], "auto", best, [rule["valeurs"][name] for _, name in others])
    if doubts:
        return refuse(rule, f"abstention_laya:{doubts[0]}")
    return refuse(rule, rule["motif_aucun"])


def etapes(rule: dict[str, Any], answers: dict[str, dict[str, Any]], evidence: dict[str, bool] | None,
           min_confidence: float | None, paid: dict[str, bool] | None = None) -> dict[str, Any]:
    paid = paid or {}
    exclusions: list[str] = []

    def done(decision: dict[str, Any]) -> dict[str, Any]:
        return {**decision, "exclusions": exclusions} if exclusions else decision

    try:
        for step in rule["etapes"]:
            for name in step["questions"]:
                if not _is_yes(answers, evidence, min_confidence, name):
                    continue
                if step.get("exclusion") and paid.get(step["exclusion"]):
                    exclusions.append(f"{step['exclusion']}_edition_payante")
                    break  # étape exclue : l'étape suivante décide
                if step.get("renvoi"):
                    return done(refuse(rule, step["renvoi"]))
                refined = step.get("affinage")
                if refined and _is_yes(answers, evidence, min_confidence, refined["question"]):
                    return done(outcome(rule, refined["valeur"], "auto", refined["question"]))
                return done(outcome(rule, step["valeur"], "auto", name))
        default = rule.get("defaut")
        return done(outcome(rule, default["valeur"], "auto", default["motif"]) if default else refuse(rule, rule["motif_aucun"]))
    except _Doubt as doubt:
        return done(refuse(rule, f"abstention_laya:{doubt.name}"))


def tous_les_oui(rule: dict[str, Any], answers: dict[str, dict[str, Any]], evidence: dict[str, bool] | None,
                 min_confidence: float | None, paid: dict[str, bool] | None = None) -> dict[str, Any]:
    """Tous les « oui » confiants (liste des valeurs) et les questions en doute ; ``review`` s'il y a un doute."""
    values: list[str] = []
    yes: list[str] = []
    doubts: list[str] = []
    for name, value in rule["valeurs"].items():
        if _skipped(evidence, name):
            continue
        answer = answers[name]
        score = _probability(answer, name)
        if _in_doubt(answer, min_confidence):
            doubts.append(name)
        elif score >= YES_THRESHOLD:
            yes.append(name)
            if value not in values:
                values.append(value)
    if doubts:
        return {rule["cle"]: values, DOUBTS_KEY: doubts, "route": "review", "motif": f"abstention_laya:{doubts[0]}"}
    return {rule["cle"]: values, DOUBTS_KEY: [], "route": "auto", "motif": ",".join(yes) if yes else rule["motif_aucun"]}


EVALUATORS: dict[str, Callable[..., dict[str, Any]]] = {
    "premier_oui": premier_oui, "plus_fort_score": plus_fort_score, "etapes": etapes, "tous_les_oui": tous_les_oui}


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value)


def _flat_questions(rule: dict[str, Any]) -> list[str]:
    """Questions dans l'ordre de consultation : valeurs, ou étapes (questions puis affinage)."""
    if rule["type"] != "etapes":
        return list(rule["valeurs"])
    names: list[str] = []
    for step in rule["etapes"]:
        names += step["questions"] + ([step["affinage"]["question"]] if step.get("affinage") else [])
    return names


def _check_steps(rule: dict[str, Any], contract: dict[str, Any]) -> None:
    steps = rule.get("etapes")
    if not isinstance(steps, list) or not steps:
        raise LayaError("contrat invalide: regle.etapes")
    modes = (contract.get("exclusion_payante") or {}).get("termes") or {}
    for step in steps:
        if not isinstance(step, dict) or not isinstance(step.get("questions"), list) or not step["questions"] \
                or not all(_text(name) for name in step["questions"]) or not _text(step.get("valeur")) \
                or step["valeur"] == HUMAIN:
            raise LayaError("contrat invalide: regle.etapes")
        for key in ("renvoi", "exclusion"):
            if key in step and not _text(step[key]):
                raise LayaError(f"contrat invalide: regle.etapes.{key}")
        if step.get("exclusion") and step["exclusion"] not in modes:
            raise LayaError("contrat invalide: regle.etapes.exclusion absente de exclusion_payante.termes")
        refined = step.get("affinage")
        if refined is not None and (step.get("renvoi") or not isinstance(refined, dict) or not _text(refined.get("question"))
                                    or not _text(refined.get("valeur")) or refined["valeur"] == HUMAIN):
            raise LayaError("contrat invalide: regle.etapes.affinage")
    default = rule.get("defaut")
    if default is not None and (not isinstance(default, dict) or not _text(default.get("valeur"))
                                or default["valeur"] == HUMAIN or not _text(default.get("motif"))):
        raise LayaError("contrat invalide: regle.defaut")
    if default is None and not _text(rule.get("motif_aucun")):
        raise LayaError("contrat invalide: regle.motif_aucun")
    if any(key in rule for key in ("valeurs", "marge", "secondaires")):
        raise LayaError("contrat invalide: regle.valeurs, marge et secondaires sont propres aux autres types")


def value_questions(rule: dict[str, Any]) -> dict[str, list[str]]:
    """Valeur émise -> questions qui la portent (règle normalisée). Sert au journal : garde de preuve à revoir."""
    values: dict[str, list[str]] = {}
    if rule["type"] == "etapes":
        for step in rule["etapes"]:
            values.setdefault(step["valeur"], []).extend(step["questions"])
            if step.get("affinage"):
                values.setdefault(step["affinage"]["valeur"], []).append(step["affinage"]["question"])
        if rule.get("defaut"):
            values.setdefault(rule["defaut"]["valeur"], [])
    else:
        for question, value in rule["valeurs"].items():
            values.setdefault(value, []).append(question)
    return values


def check_rule(contract: dict[str, Any]) -> dict[str, Any]:
    """Valide le bloc ``regle`` face au contrat ; retourne la règle normalisée.

    Le contrat est l'unique source : les questions de la règle (``valeurs`` ou ``etapes``) doivent être exactement
    celles du contrat, dans leur ordre. Toute dérive échoue fermé.
    """
    rule = contract.get("regle")
    if not isinstance(rule, dict):
        raise LayaError("contrat invalide: regle absente")
    if rule.get("type") not in EVALUATORS:
        raise LayaError(f"contrat invalide: regle.type parmi {', '.join(EVALUATORS)}")
    for key in ("artefact", "cle"):
        if not _text(rule.get(key)):
            raise LayaError(f"contrat invalide: regle.{key}")
    if rule["type"] == "etapes":
        _check_steps(rule, contract)
    else:
        if not _text(rule.get("motif_aucun")):
            raise LayaError("contrat invalide: regle.motif_aucun")
        values = rule.get("valeurs")
        if not isinstance(values, dict) or not all(_text(value) for value in values.values()):
            raise LayaError("contrat invalide: regle.valeurs")
        if HUMAIN in values.values():
            raise LayaError(f"contrat invalide: valeur réservée « {HUMAIN} »")
        if "defaut" in rule or "etapes" in rule:
            raise LayaError("contrat invalide: regle.defaut et etapes sont propres au type etapes")
    if rule["type"] == "tous_les_oui":
        if rule["cle"] in RESERVED_KEYS:
            raise LayaError(f"contrat invalide: regle.cle ne peut pas être {rule['cle']}")
        if any(key in rule for key in ALL_YES_FORBIDDEN) or contract.get("information_minimale"):
            raise LayaError("contrat invalide: tous_les_oui n'accepte ni sans_information, secondaires, marge, defaut, "
                            "etapes ni information_minimale")
    if _flat_questions(rule) != list(contract["questions"]):
        raise LayaError("contrat invalide: la règle diffère des questions (noms ou ordre)")
    secondaires = rule.get("secondaires")
    if secondaires is not None and (rule["type"] != "plus_fort_score" or not _text(secondaires)):
        raise LayaError("contrat invalide: regle.secondaires")
    if bool(contract.get("information_minimale")) != ("sans_information" in rule):
        raise LayaError("contrat invalide: information_minimale et regle.sans_information vont ensemble")
    if "sans_information" in rule:
        without = rule["sans_information"]
        if not isinstance(without, dict) or not _text(without.get("valeur")) or without["valeur"] == HUMAIN \
                or not _text(without.get("motif")) or not _text(contract["information_minimale"]):
            raise LayaError("contrat invalide: regle.sans_information")
        _search(contract["information_minimale"], "")
    if rule["type"] != "plus_fort_score":
        if "marge" in rule:
            raise LayaError("contrat invalide: regle.marge")
        return dict(rule)
    margin = rule.get("marge", 0.0)
    if isinstance(margin, bool) or not isinstance(margin, (int, float)) or not 0.0 <= margin < 1.0:
        raise LayaError("contrat invalide: regle.marge")
    return {**rule, "marge": float(margin)}


def decide(rule: dict[str, Any], answers: dict[str, dict[str, Any]], evidence: dict[str, bool] | None = None,
           min_confidence: float | None = None, paid: dict[str, bool] | None = None) -> dict[str, Any]:
    """Décision pour une règle normalisée (``check_rule``). Réponses incomplètes : échec fermé.

    ``paid`` : modes dont le signal d'exclusion est présent dans l'extrait (``paid_signals``), lus par ``etapes``.
    """
    missing = set(_flat_questions(rule)) - set(answers)
    if missing:
        raise LayaError(f"réponses Laya incomplètes: {sorted(missing)}")
    return EVALUATORS[rule["type"]](rule, answers, evidence, min_confidence, paid)
