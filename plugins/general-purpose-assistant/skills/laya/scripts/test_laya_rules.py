#!/usr/bin/env python3
"""Tests des évaluateurs de règle : réponses simulées, aucun réseau. Contrats génériques, sans workflow."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import laya_rules as rules  # noqa: E402

NAMES = ("a", "b", "c")


def answers(**values: float) -> dict:
    base = {name: 0.05 for name in NAMES}
    base.update(values)
    return {n: {"type": "noul", "noul": v, "abstention": "passed", "low_confidence": False} for n, v in base.items()}


def chain(**extra) -> dict:
    return {"type": "premier_oui", "artefact": "x", "cle": "valeur", "motif_aucun": "rien",
            "valeurs": {"a": "VA", "b": "VB", "c": "VC"}, **extra}


def best(**extra) -> dict:
    return {**chain(), "type": "plus_fort_score", **extra}


def contract(rule: dict, questions: tuple = NAMES) -> dict:
    return {"id": "t", "version": 1, "min_confidence": 0.8, "max_len": 8192,
            "questions": {name: {"type": "noul"} for name in questions}, "regle": rule}


class PremierOuiTests(unittest.TestCase):
    def test_premier_oui_dans_l_ordre_du_contrat(self):
        result = rules.decide(chain(), answers(a=0.4, b=0.9, c=0.99))
        self.assertEqual(result, {"valeur": "VB", "route": "auto", "motif": "b"})

    def test_aucun_oui_va_a_l_humain(self):
        self.assertEqual(rules.decide(chain(), answers()), {"valeur": "humain", "route": "review", "motif": "rien"})

    def test_abstention_avant_le_premier_oui_bloque(self):
        data = answers(b=0.96)
        data["a"]["abstention"] = "abstained"
        self.assertEqual(rules.decide(chain(), data)["motif"], "abstention_laya:a")
        data["a"]["abstention"] = "unevaluated"
        self.assertEqual(rules.decide(chain(), data)["valeur"], "humain")

    def test_abstention_apres_le_premier_oui_ne_bloque_pas(self):
        data = answers(a=0.96)
        data["b"]["abstention"] = "abstained"
        data["c"]["low_confidence"] = True
        self.assertEqual(rules.decide(chain(), data)["valeur"], "VA")

    def test_abstention_sur_la_derniere_question_sans_oui_avant(self):
        data = answers(c=0.96)
        data["c"]["abstention"] = "unevaluated"
        self.assertEqual(rules.decide(chain(), data)["motif"], "abstention_laya:c")

    def test_seuil_sur_answer_confidence(self):
        data = answers(a=0.96)
        data["a"]["answer_confidence"] = 0.7
        self.assertEqual(rules.decide(chain(), data, None, 0.8)["motif"], "abstention_laya:a")
        data["a"]["answer_confidence"] = 0.96
        self.assertEqual(rules.decide(chain(), data, None, 0.8)["valeur"], "VA")

    def test_question_sans_preuve_est_un_non_meme_en_abstention(self):
        data = answers(c=0.99)
        data["a"].update(noul=0.6, abstention="abstained", low_confidence=True)
        evidence = {"a": False, "b": False, "c": True}
        self.assertEqual(rules.decide(chain(), data, evidence)["valeur"], "VC")
        self.assertEqual(rules.decide(chain(), answers(a=0.99), {"a": False, "b": True, "c": True})["motif"], "rien")

    def test_probabilite_invalide_echec_ferme(self):
        with self.assertRaises(rules.LayaError):
            rules.decide(chain(), answers(a=1.2))

    def test_probabilite_apres_le_premier_oui_non_lue(self):
        self.assertEqual(rules.decide(chain(), answers(a=0.9, c=1.7))["valeur"], "VA")

    def test_reponses_incompletes_echec_ferme(self):
        data = answers()
        del data["b"]
        with self.assertRaises(rules.LayaError):
            rules.decide(chain(), data)

    def test_cle_de_decision_vient_de_la_regle(self):
        self.assertEqual(rules.decide(chain(cle="niveau"), answers(a=0.9))["niveau"], "VA")


class PlusFortScoreTests(unittest.TestCase):
    def test_plus_fort_score(self):
        result = rules.decide(best(), answers(a=0.85, b=0.99, c=0.9))
        self.assertEqual(result, {"valeur": "VB", "route": "auto", "motif": "b"})

    def test_egalite_premiere_question_du_contrat(self):
        self.assertEqual(rules.decide(best(), answers(b=0.9, c=0.9))["motif"], "b")

    def test_marge_prefere_la_premiere_question(self):
        rule = best(marge=0.05)
        self.assertEqual(rules.decide(rule, answers(b=0.93, c=0.97))["motif"], "b")
        self.assertEqual(rules.decide(rule, answers(b=0.91, c=0.97))["motif"], "c")
        self.assertEqual(rules.decide(rule, answers(a=0.92, b=0.95, c=0.93))["motif"], "a")

    def test_sans_marge_le_score_decide(self):
        self.assertEqual(rules.decide(best(), answers(b=0.93, c=0.94))["motif"], "c")

    def test_secondaires_du_meilleur_score_au_plus_faible(self):
        rule = best(marge=0.05, secondaires="autres")
        result = rules.decide(rule, answers(a=0.97, b=0.93, c=0.99))
        self.assertEqual((result["valeur"], result["autres"]), ("VA", ["VC", "VB"]))
        result = rules.decide(rule, answers(b=0.9, c=0.9))
        self.assertEqual((result["valeur"], result["autres"]), ("VB", ["VC"]))

    def test_secondaires_jamais_la_valeur_retenue_ni_les_non_ni_les_doutes(self):
        rule = best(secondaires="autres")
        data = answers(b=0.97, c=0.9)
        data["a"]["abstention"] = "abstained"
        result = rules.decide(rule, data)
        self.assertEqual((result["valeur"], result["autres"]), ("VB", ["VC"]))
        self.assertEqual(rules.decide(rule, answers(b=0.97))["autres"], [])
        self.assertEqual(rules.decide(rule, answers(b=0.97, c=0.99), {"a": True, "b": True, "c": False})["autres"], [])

    def test_secondaires_vides_si_renvoi_humain(self):
        rule = best(secondaires="autres")
        data = answers()
        data["b"]["low_confidence"] = True
        self.assertEqual(rules.decide(rule, data), {"valeur": "humain", "route": "review", "motif": "abstention_laya:b", "autres": []})
        self.assertEqual(rules.decide(rule, answers())["autres"], [])

    def test_sans_secondaires_la_cle_est_absente(self):
        self.assertNotIn("autres", rules.decide(best(), answers(a=0.9, b=0.9)))

    def test_doute_ecarte_si_un_oui_existe(self):
        data = answers(c=0.9)
        data["a"]["abstention"] = "abstained"
        data["b"]["low_confidence"] = True
        self.assertEqual(rules.decide(best(), data)["motif"], "c")

    def test_doute_sans_oui_va_a_l_humain_premier_doute(self):
        data = answers()
        data["b"]["abstention"] = "abstained"
        data["c"]["abstention"] = "abstained"
        self.assertEqual(rules.decide(best(), data)["motif"], "abstention_laya:b")

    def test_aucun_oui_motif_du_contrat(self):
        self.assertEqual(rules.decide(best(motif_aucun="aucun_niveau"), answers()),
                         {"valeur": "humain", "route": "review", "motif": "aucun_niveau"})

    def test_seuil_sur_answer_confidence_ecarte_la_question(self):
        data = answers(a=0.96, b=0.9)
        data["a"]["answer_confidence"] = 0.7
        self.assertEqual(rules.decide(best(), data, None, 0.8)["motif"], "b")

    def test_probabilite_invalide_echec_ferme_meme_en_abstention(self):
        data = answers(a=1.2)
        data["a"]["abstention"] = "abstained"
        with self.assertRaises(rules.LayaError):
            rules.decide(best(), data)

    def test_reponses_incompletes_echec_ferme(self):
        data = answers()
        del data["c"]
        with self.assertRaises(rules.LayaError):
            rules.decide(best(), data)


class CheckRuleTests(unittest.TestCase):
    def check(self, rule: dict, **kw) -> dict:
        return rules.check_rule(contract(rule, **kw))

    def test_regle_valide_normalisee(self):
        self.assertEqual(self.check(best())["marge"], 0.0)
        self.assertEqual(self.check(best(marge=1 - 0.95))["marge"], 1 - 0.95)

    def test_regle_absente_ou_type_inconnu(self):
        for rule in (None, {}, chain(type="autre")):
            with self.subTest(rule=rule), self.assertRaises(rules.LayaError):
                self.check(rule)

    def test_champs_obligatoires(self):
        for key in ("artefact", "cle", "motif_aucun", "valeurs"):
            rule = chain()
            del rule[key]
            with self.subTest(key=key), self.assertRaises(rules.LayaError):
                self.check(rule)

    def test_valeurs_derivent_des_questions(self):
        with self.assertRaises(rules.LayaError):
            self.check(chain(), questions=("a", "b"))
        with self.assertRaises(rules.LayaError):
            self.check(chain(), questions=("c", "b", "a"))
        with self.assertRaises(rules.LayaError):
            self.check(chain(valeurs={"a": "VA", "b": "VB", "c": ""}))

    def test_valeur_humain_reservee(self):
        with self.assertRaises(rules.LayaError):
            self.check(chain(valeurs={"a": "VA", "b": "humain", "c": "VC"}))

    def test_marge_et_secondaires_propres_a_plus_fort_score(self):
        for rule in (chain(marge=0.1), chain(secondaires="autres"), best(marge=-0.1), best(marge=1), best(marge="x"), best(secondaires="")):
            with self.subTest(rule=rule), self.assertRaises(rules.LayaError):
                self.check(rule)


class EvidenceTests(unittest.TestCase):
    def test_preuve_cherchee_sans_casse(self):
        self.assertTrue(rules.evidence_found("Supports PostgreSQL 15", {"preuve": "postgres|pgsql"}))
        self.assertFalse(rules.evidence_found("Supports MySQL", {"preuve": "postgres|pgsql"}))

    def test_sans_champ_preuve_aucune_garde(self):
        self.assertTrue(rules.evidence_found("n'importe quoi", {}))
        self.assertTrue(rules.evidence_found("", {"preuve": ""}))


if __name__ == "__main__":
    unittest.main()
