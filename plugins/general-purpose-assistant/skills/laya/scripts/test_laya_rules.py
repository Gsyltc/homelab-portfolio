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


def all_yes(**extra) -> dict:
    return {**chain(), "type": "tous_les_oui", "cle": "etiquettes", **extra}


class TousLesOuiTests(unittest.TestCase):
    rule = all_yes()

    def d(self, rule=None, evidence=None, min_confidence=None, **scores) -> dict:
        return rules.decide(rule or self.rule, answers(**scores), evidence, min_confidence)

    def test_tous_les_oui_dans_l_ordre_du_contrat(self):
        decision = self.d(c=0.9, a=0.8)
        self.assertEqual(decision, {"etiquettes": ["VA", "VC"], "doutes": [], "route": "auto", "motif": "a,c"})

    def test_un_seul_oui(self):
        self.assertEqual(self.d(b=0.9)["etiquettes"], ["VB"])

    def test_aucun_oui_liste_vide_automatique(self):
        self.assertEqual(self.d(), {"etiquettes": [], "doutes": [], "route": "auto", "motif": "rien"})

    def test_seuil_de_oui_a_un_demi(self):
        self.assertEqual(self.d(a=0.5, b=0.49)["etiquettes"], ["VA"])

    def test_valeur_en_double_emise_une_fois(self):
        rule = all_yes(valeurs={"a": "V", "b": "W", "c": "V"})
        decision = self.d(rule, a=0.9, b=0.9, c=0.9)
        self.assertEqual(decision["etiquettes"], ["V", "W"])
        self.assertEqual(decision["motif"], "a,b,c")

    def doubt(self, name: str, **fields) -> dict:
        data = answers(a=0.9, b=0.9, c=0.9)
        data[name].update(fields)
        return rules.decide(self.rule, data, None, 0.8)

    def test_abstention_est_un_doute(self):
        for state in ("abstained", "unevaluated"):
            with self.subTest(state=state):
                decision = self.doubt("b", abstention=state)
                self.assertEqual(decision, {"etiquettes": ["VA", "VC"], "doutes": ["b"], "route": "review",
                                            "motif": "abstention_laya:b"})

    def test_low_confidence_est_un_doute(self):
        self.assertEqual(self.doubt("a", low_confidence=True)["doutes"], ["a"])

    def test_answer_confidence_sous_le_seuil_est_un_doute(self):
        decision = self.doubt("c", answer_confidence=0.79)
        self.assertEqual((decision["doutes"], decision["route"], decision["etiquettes"]), (["c"], "review", ["VA", "VB"]))
        self.assertEqual(self.doubt("c", answer_confidence=0.8)["route"], "auto")
        self.assertEqual(self.doubt("c", confidence=0.1)["route"], "auto")  # jamais `confidence`

    def test_doutes_dans_l_ordre_du_contrat_et_motif_du_premier(self):
        data = answers(a=0.9)
        data["c"]["low_confidence"] = True
        data["b"]["abstention"] = "abstained"
        decision = rules.decide(self.rule, data, None, None)
        self.assertEqual((decision["doutes"], decision["motif"], decision["etiquettes"]), (["b", "c"], "abstention_laya:b", ["VA"]))

    def test_doute_sans_aucun_oui_liste_vide_et_renvoi(self):
        data = answers()
        data["a"]["abstention"] = "abstained"
        decision = rules.decide(self.rule, data, None, None)
        self.assertEqual((decision["etiquettes"], decision["route"]), ([], "review"))

    def test_une_question_en_doute_n_est_jamais_un_oui(self):
        data = answers(a=0.99)
        data["a"]["low_confidence"] = True
        self.assertEqual(rules.decide(self.rule, data, None, None)["etiquettes"], [])

    def test_terme_de_preuve_absent_vaut_non_sans_doute(self):
        data = answers(a=0.9, b=0.9)
        data["a"]["abstention"] = "abstained"
        decision = rules.decide(self.rule, data, {"a": False, "b": False}, None)
        self.assertEqual(decision, {"etiquettes": [], "doutes": [], "route": "auto", "motif": "rien"})
        self.assertEqual(rules.decide(self.rule, answers(a=0.9, b=0.9), {"a": True, "b": False}, None)["etiquettes"], ["VA"])

    def test_probabilite_invalide_echec_ferme(self):
        for bad in (None, "0.9", 1.2, -0.1):
            with self.subTest(bad=bad), self.assertRaises(rules.LayaError):
                self.d(a=bad)

    def test_probabilite_invalide_meme_en_doute(self):
        data = answers()
        data["b"].update(noul=2, abstention="abstained")
        with self.assertRaises(rules.LayaError):
            rules.decide(self.rule, data, None, None)

    def test_reponses_incompletes_echec_ferme(self):
        data = answers(a=0.9)
        del data["c"]
        with self.assertRaises(rules.LayaError):
            rules.decide(self.rule, data)

    def test_cle_de_decision_vient_de_la_regle(self):
        self.assertIn("valeur", self.d(all_yes(cle="valeur"), a=0.9))

    def test_autres_evaluateurs_inchanges(self):
        self.assertEqual(self.d(chain(), a=0.9, c=0.9), {"valeur": "VA", "route": "auto", "motif": "a"})
        self.assertNotIn("doutes", self.d(best(), a=0.9))


class TousLesOuiContractTests(unittest.TestCase):
    def check(self, rule: dict, **extra) -> dict:
        return rules.check_rule({**contract(rule), **extra})

    def test_regle_valide_normalisee(self):
        self.assertEqual(self.check(all_yes())["type"], "tous_les_oui")

    def test_champs_obligatoires(self):
        for key in ("artefact", "cle", "motif_aucun", "valeurs"):
            rule = all_yes()
            del rule[key]
            with self.subTest(key=key), self.assertRaises(rules.LayaError):
                self.check(rule)

    def test_valeurs_derivent_des_questions(self):
        for rule in (all_yes(valeurs={"a": "VA", "b": "VB"}), all_yes(valeurs={"c": "VC", "b": "VB", "a": "VA"}),
                     all_yes(valeurs={"a": "VA", "b": "VB", "d": "VD"})):
            with self.subTest(rule=rule), self.assertRaises(rules.LayaError):
                self.check(rule)

    def test_valeur_humain_reservee(self):
        with self.assertRaises(rules.LayaError):
            self.check(all_yes(valeurs={"a": "humain", "b": "VB", "c": "VC"}))

    def test_cle_reservee(self):
        for key in rules.RESERVED_KEYS:
            with self.subTest(key=key), self.assertRaises(rules.LayaError):
                self.check(all_yes(cle=key))

    def test_options_des_autres_types_refusees(self):
        for extra in ({"secondaires": "autres"}, {"marge": 0.1}, {"defaut": {"valeur": "Z", "motif": "m"}},
                      {"etapes": []}, {"sans_information": {"valeur": "Z", "motif": "m"}}):
            with self.subTest(extra=extra), self.assertRaises(rules.LayaError):
                self.check(all_yes(**extra))

    def test_information_minimale_refusee(self):
        with self.assertRaises(rules.LayaError):
            self.check(all_yes(), information_minimale="mot")

    def test_type_inconnu_refuse(self):
        with self.assertRaises(rules.LayaError):
            self.check({**all_yes(), "type": "inconnu"})


class EvidenceTests(unittest.TestCase):
    def test_preuve_cherchee_sans_casse(self):
        self.assertTrue(rules.evidence_found("Supports PostgreSQL 15", {"preuve": "postgres|pgsql"}))
        self.assertFalse(rules.evidence_found("Supports MySQL", {"preuve": "postgres|pgsql"}))

    def test_sans_champ_preuve_aucune_garde(self):
        self.assertTrue(rules.evidence_found("n'importe quoi", {}))
        self.assertTrue(rules.evidence_found("", {"preuve": ""}))


STEP_NAMES = ("f1", "f2", "g", "h", "l", "d")
PAID = {"signal": "premium|payant", "fenetre": 20, "termes": {"m1": "alpha", "m2": "beta"}}


def steps_rule(**extra) -> dict:
    return {"type": "etapes", "artefact": "x", "cle": "valeur", "defaut": {"valeur": "Z", "motif": "defaut_z"},
            "etapes": [
                {"questions": ["f1", "f2"], "valeur": "F", "exclusion": "m1"},
                {"questions": ["g"], "valeur": "G", "renvoi": "g_indisponible", "exclusion": "m2"},
                {"questions": ["h"], "valeur": "H", "renvoi": "h_indisponible"},
                {"questions": ["l"], "valeur": "L", "affinage": {"question": "d", "valeur": "D"}},
            ], **extra}


def steps_contract(rule: dict | None = None, **extra) -> dict:
    return {"id": "t", "version": 1, "min_confidence": 0.8, "max_len": 8192, "exclusion_payante": PAID,
            "questions": {name: {"type": "noul"} for name in STEP_NAMES}, "regle": rule or steps_rule(), **extra}


def step_answers(**values: float) -> dict:
    base = {name: 0.05 for name in STEP_NAMES}
    base.update(values)
    return {n: {"type": "noul", "noul": v, "abstention": "passed", "low_confidence": False} for n, v in base.items()}


class EtapesTests(unittest.TestCase):
    rule = steps_rule()

    def d(self, paid=None, evidence=None, **scores) -> dict:
        return rules.decide(self.rule, step_answers(**scores), evidence, None, paid)

    def test_premiere_etape_prioritaire_et_deuxieme_question_du_groupe(self):
        self.assertEqual(self.d(f1=0.9, g=0.99, l=0.99), {"valeur": "F", "route": "auto", "motif": "f1"})
        self.assertEqual(self.d(f2=0.9)["motif"], "f2")

    def test_renvoi_a_l_humain_avec_motif_de_l_etape(self):
        self.assertEqual(self.d(g=0.9), {"valeur": "humain", "route": "review", "motif": "g_indisponible"})
        self.assertEqual(self.d(h=0.9, l=0.9)["motif"], "h_indisponible")

    def test_affinage(self):
        self.assertEqual(self.d(l=0.9), {"valeur": "L", "route": "auto", "motif": "l"})
        self.assertEqual(self.d(l=0.9, d=0.9), {"valeur": "D", "route": "auto", "motif": "d"})
        self.assertEqual(self.d(d=0.9)["motif"], "defaut_z")  # l'affinage seul ne décide pas

    def test_defaut_automatique(self):
        self.assertEqual(self.d(), {"valeur": "Z", "route": "auto", "motif": "defaut_z"})

    def test_sans_defaut_aucun_oui_va_a_l_humain(self):
        rule = steps_rule(motif_aucun="rien")
        del rule["defaut"]
        self.assertEqual(rules.decide(rule, step_answers()), {"valeur": "humain", "route": "review", "motif": "rien"})

    def test_etape_exclue_ecarte_tout_le_groupe_et_consigne(self):
        result = self.d(paid={"m1": True}, f1=0.9, f2=0.9, l=0.9)
        self.assertEqual(result, {"valeur": "L", "route": "auto", "motif": "l", "exclusions": ["m1_edition_payante"]})

    def test_etape_exclue_ne_consulte_pas_la_suite_du_groupe(self):
        data = step_answers(f1=0.9)
        data["f2"]["abstention"] = "abstained"
        result = rules.decide(self.rule, data, None, None, {"m1": True})
        self.assertEqual((result["valeur"], result["exclusions"]), ("Z", ["m1_edition_payante"]))

    def test_exclusion_puis_renvoi_et_exclusions_cumulees(self):
        result = self.d(paid={"m1": True, "m2": True}, f1=0.9, g=0.9, h=0.9)
        self.assertEqual((result["motif"], result["exclusions"]), ("h_indisponible", ["m1_edition_payante", "m2_edition_payante"]))

    def test_signal_sans_oui_n_exclut_rien(self):
        self.assertNotIn("exclusions", self.d(paid={"m1": True, "m2": True}, l=0.9))

    def test_doute_bloque_et_conserve_les_exclusions(self):
        data = step_answers(f1=0.9)
        data["g"]["abstention"] = "abstained"
        result = rules.decide(self.rule, data, None, None, {"m1": True})
        self.assertEqual(result, {"valeur": "humain", "route": "review", "motif": "abstention_laya:g",
                                  "exclusions": ["m1_edition_payante"]})

    def test_doute_en_aval_d_un_oui_ne_bloque_pas(self):
        data = step_answers(f1=0.9)
        data["h"]["abstention"] = "abstained"
        self.assertEqual(rules.decide(self.rule, data)["valeur"], "F")

    def test_doute_sur_l_affinage_bloque(self):
        data = step_answers(l=0.9)
        data["d"]["low_confidence"] = True
        self.assertEqual(rules.decide(self.rule, data)["motif"], "abstention_laya:d")

    def test_question_sans_preuve_est_un_non(self):
        self.assertEqual(self.d(evidence={"f1": False}, f1=0.99)["motif"], "defaut_z")

    def test_incomplet_ou_invalide_echec_ferme(self):
        data = step_answers()
        del data["d"]
        with self.assertRaises(rules.LayaError):
            rules.decide(self.rule, data)
        with self.assertRaises(rules.LayaError):
            self.d(f1=1.5)

    def test_regle_valide_et_derive(self):
        rules.check_rule(steps_contract())
        for mutate in (lambda c: c["regle"]["etapes"].reverse(),
                       lambda c: c["regle"]["etapes"].pop(),
                       lambda c: c["regle"]["etapes"][0].update(exclusion="inconnu"),
                       lambda c: c["regle"]["etapes"][0].update(valeur="humain"),
                       lambda c: c["regle"]["etapes"][1].update(affinage={"question": "d", "valeur": "D"}),
                       lambda c: c["regle"].update(valeurs={}),
                       lambda c: c["regle"].update(defaut={"valeur": "Z"}),
                       lambda c: c["regle"].pop("defaut"),
                       lambda c: c["regle"].update(etapes=[])):
            contract = steps_contract()
            mutate(contract)
            with self.subTest(mutate=mutate), self.assertRaises(rules.LayaError):
                rules.check_rule(contract)

    def test_information_minimale_et_sans_information_vont_ensemble(self):
        with self.assertRaises(rules.LayaError):
            rules.check_rule(steps_contract(information_minimale="mot"))
        ok = steps_contract(information_minimale="mot")
        ok["regle"]["sans_information"] = {"valeur": "Z", "motif": "sans_information"}
        self.assertEqual(rules.check_rule(ok)["sans_information"]["motif"], "sans_information")
        bad = steps_contract(information_minimale="(")
        bad["regle"]["sans_information"] = {"valeur": "Z", "motif": "m"}
        with self.assertRaises(rules.LayaError):
            rules.check_rule(bad)


class PaidSignalsTests(unittest.TestCase):
    contract = {"exclusion_payante": PAID}

    def test_signal_pres_du_terme_du_mode(self):
        self.assertEqual(rules.paid_signals("Alpha est premium.", self.contract), {"m1": True, "m2": False})

    def test_signal_loin_du_terme_ignore(self):
        self.assertEqual(rules.paid_signals("alpha" + " x" * 40 + " premium", self.contract), {"m1": False, "m2": False})

    def test_sans_champ_aucun_mode_exclu(self):
        self.assertEqual(rules.paid_signals("alpha premium", {}), {})

    def test_regle_invalide_echec_ferme(self):
        with self.assertRaises(rules.LayaError):
            rules.paid_signals("x", {"exclusion_payante": {"signal": "(", "fenetre": 5, "termes": {"m": "x"}}})
        with self.assertRaises(rules.LayaError):
            rules.paid_signals("x", {"exclusion_payante": {"signal": "a"}})

    def test_expression_de_preuve_invalide_echec_ferme(self):
        with self.assertRaises(rules.LayaError):
            rules.evidence_found("x", {"preuve": "("})


if __name__ == "__main__":
    unittest.main()
