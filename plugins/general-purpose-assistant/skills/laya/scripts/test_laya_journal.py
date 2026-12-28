#!/usr/bin/env python3
"""Tests du journal Laya : consignation, verdict, rapport. Aucun réseau, répertoire temporaire, contrats génériques."""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import laya_journal as lj  # noqa: E402
import laya_rules as rules  # noqa: E402

PROOF = {"noul": 0.97, "answer_confidence": 0.97, "abstention": "passed", "low_confidence": False, "preuve_trouvee": True}


def contract(name="exemple", key="choix", artefact="choix_laya", values=None, rule_type="premier_oui") -> dict:
    values = values or {"q_oidc": "oidc", "q_saml": "saml", "q_local": "forwardauth"}
    return {"id": name, "version": 1, "min_confidence": 0.8, "max_len": 8192,
            "questions": {q: {"type": "noul"} for q in values},
            "regle": {"type": rule_type, "artefact": artefact, "cle": key, "motif_aucun": "rien", "valeurs": values}}


def artefact(value="oidc", route="auto", motif="q_oidc", confidence=0.97, proof=True, name="choix_laya", key="choix", fingerprint="f1"):
    return {
        "artefact": name, "source": {"sha256": "a" * 64, "caracteres": 100, "tronquee": False},
        "contrat": {"id": "exemple", "version": 1, "empreinte": fingerprint},
        "decision": {key: value, "route": route, "motif": motif},
        "preuve": {"min_confidence": 0.8, "routing_model": "multilingual", "reponses": {
            "q_oidc": {**PROOF, "answer_confidence": confidence, "preuve_trouvee": proof},
            "q_saml": {**PROOF, "noul": 0.1, "answer_confidence": 0.9, "preuve_trouvee": False}}},
    }


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = lj.main(list(argv))
    return code, out.getvalue(), err.getvalue()


class JournalTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.journal = str(self.root / "laya" / "journal.jsonl")
        self.contracts: dict[str, Path] = {}

    def contract_file(self, decision, **kwargs) -> Path:
        if decision not in self.contracts:
            path = self.root / f"{decision}.json"
            path.write_text(json.dumps(contract(**kwargs)), encoding="utf-8")
            self.contracts[decision] = path
        return self.contracts[decision]

    def record(self, task, stack, art, decision="auth", **kwargs):
        path = self.root / f"{task}-{stack}.json"
        path.write_text(json.dumps(art), encoding="utf-8")
        return run("--journal", self.journal, "record", "--task", task, "--stack", stack, "--decision", decision,
                   "--contract", str(self.contract_file(decision, **kwargs)), "--artefact", str(path))

    def verdict(self, task, stack, verdict, value=None, decision="auth"):
        extra = ["--valeur", value] if value else []
        return run("--journal", self.journal, "verdict", "--task", task, "--stack", stack, "--decision", decision, "--verdict", verdict, *extra)

    def test_passage_sans_extrait_ni_secret(self):
        self.assertEqual(self.record("T1", "stack-a", artefact())[0], 0)
        line = Path(self.journal).read_text(encoding="utf-8")
        entry = json.loads(line)
        self.assertEqual(entry["type"], "passage")
        self.assertEqual(entry["reponses"]["q_oidc"]["answer_confidence"], 0.97)
        self.assertEqual(entry["valeurs"], {"oidc": ["q_oidc"], "saml": ["q_saml"], "forwardauth": ["q_local"]})
        self.assertEqual(entry["resultat"], {"valeur": "oidc", "route": "auto", "motif": "q_oidc"})
        self.assertNotIn("documentation", line)
        self.assertEqual(entry["source"]["sha256"], "a" * 64)

    def test_decision_libre_cle_et_artefact_viennent_du_contrat(self):
        art = artefact(value="X", name="autre_laya", key="niveau")
        code, _, _ = self.record("T", "s", art, decision="n-importe-quel-nom", key="niveau", artefact="autre_laya", values={"q_oidc": "X"})
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(Path(self.journal).read_text(encoding="utf-8"))["resultat"]["valeur"], "X")

    def test_artefact_d_une_autre_decision_refuse(self):
        code, _, err = self.record("T1", "stack-a", artefact(name="autre_laya"))
        self.assertEqual(code, 2)
        self.assertIn("artefact attendu : choix_laya", err)
        self.assertFalse(Path(self.journal).exists())

    def test_contrat_illisible_ou_invalide_refuse(self):
        art = self.root / "a.json"
        art.write_text(json.dumps(artefact()), encoding="utf-8")
        for text in (None, "{", "{}"):
            bad = self.root / "bad.json"
            bad.unlink(missing_ok=True)
            if text is not None:
                bad.write_text(text, encoding="utf-8")
            code, _, err = run("--journal", self.journal, "record", "--task", "T", "--stack", "s", "--decision", "d",
                               "--contract", str(bad), "--artefact", str(art))
            self.assertEqual(code, 2, text)
            self.assertIn("contrat", err)
        self.assertFalse(Path(self.journal).exists())

    def test_verdict_invalide(self):
        self.record("T1", "stack-a", artefact())
        before = Path(self.journal).read_text(encoding="utf-8")
        self.assertEqual(self.verdict("T1", "stack-a", "corriger")[0], 2)  # corriger sans valeur
        self.assertEqual(self.verdict("T1", "stack-a", "accepter", "inconnu")[0], 2)
        self.assertEqual(Path(self.journal).read_text(encoding="utf-8"), before)

    def test_verdict_sans_passage_refuse(self):
        code, _, err = self.verdict("T1", "stack-a", "accepter")
        self.assertEqual(code, 2)
        self.assertIn("aucun passage", err)
        self.assertFalse(Path(self.journal).exists())

    def test_verdict_valide_la_valeur_sur_le_passage_de_la_decision(self):
        self.record("T", "s", artefact(), decision="auth")
        self.record("T", "s", artefact(value="X", name="autre_laya", key="niveau"), decision="niveau", key="niveau",
                    artefact="autre_laya", values={"q_oidc": "X"})
        self.assertEqual(self.verdict("T", "s", "corriger", "forwardauth", decision="auth")[0], 0)
        self.assertEqual(self.verdict("T", "s", "corriger", "forwardauth", decision="niveau")[0], 2)
        self.assertEqual(self.verdict("T", "s", "corriger", "X", decision="niveau")[0], 0)

    def test_ajout_seul(self):
        self.record("T1", "stack-a", artefact())
        self.verdict("T1", "stack-a", "accepter")
        self.verdict("T1", "stack-a", "corriger", "forwardauth")
        lines = Path(self.journal).read_text(encoding="utf-8").splitlines()
        self.assertEqual([json.loads(x)["type"] for x in lines], ["passage", "verdict", "verdict"])

    def test_dernier_verdict_prime(self):
        self.record("T1", "stack-a", artefact())
        self.verdict("T1", "stack-a", "accepter")
        self.verdict("T1", "stack-a", "corriger", "forwardauth")
        item = lj.joined(lj.read(Path(self.journal)))[0]
        self.assertEqual(lj.final_value(item), "forwardauth")

    def test_rapport_echantillon_insuffisant(self):
        self.record("T1", "stack-a", artefact())
        self.verdict("T1", "stack-a", "accepter")
        code, out, _ = run("--journal", self.journal, "report")
        self.assertEqual(code, 0)
        self.assertIn("échantillon insuffisant", out)
        self.assertIn("Propositions seulement", out)

    def test_seuil_propose_au_dessus_des_corrections(self):
        for i, confidence in enumerate((0.82, 0.88, 0.93, 0.95, 0.97, 0.99)):
            stack = f"s{i}"
            self.record("T", stack, artefact(confidence=confidence))
            wrong = confidence == 0.88
            self.verdict("T", stack, "corriger" if wrong else "accepter", "forwardauth" if wrong else None)
        code, out, _ = run("--journal", self.journal, "report", "--min-verdicts", "5", "--json")
        self.assertEqual(code, 0)
        threshold = json.loads(out)["auth"]["seuils"]["q_oidc"]
        self.assertEqual(threshold["proposition"], 0.89)
        self.assertEqual((threshold["corrections"], threshold["decisions_conservees"]), (1, 4))

    def test_aucune_correction_seuil_inchange(self):
        for i in range(5):
            self.record("T", f"s{i}", artefact())
            self.verdict("T", f"s{i}", "accepter")
        _, out, _ = run("--journal", self.journal, "report", "--min-verdicts", "5", "--json")
        self.assertIn("seuil inchangé", json.loads(out)["auth"]["seuils"]["q_oidc"]["motif"])

    def test_garde_a_revoir(self):
        self.record("T", "stackx", artefact(value="humain", route="review", motif="abstention_laya:q_oidc", proof=False))
        self.verdict("T", "stackx", "corriger", "oidc")
        _, out, _ = run("--journal", self.journal, "report", "--json")
        self.assertEqual(json.loads(out)["auth"]["gardes_a_revoir"], {"q_oidc": ["stackx"]})

    def test_garde_a_revoir_couvre_les_questions_de_la_valeur(self):
        values = {"a": "FATAL", "b": "FATAL", "c": "INFO"}
        art = artefact(value="humain", route="review", motif="rien", name="niveau_laya", key="niveau", proof=False)
        art["preuve"]["reponses"] = {n: {**PROOF, "preuve_trouvee": False} for n in values}
        self.record("T", "stackx", art, decision="niveau", key="niveau", artefact="niveau_laya", values=values)
        self.verdict("T", "stackx", "corriger", "FATAL", decision="niveau")
        _, out, _ = run("--journal", self.journal, "report", "--json")
        self.assertEqual(json.loads(out)["niveau"]["gardes_a_revoir"], {"a": ["stackx"], "b": ["stackx"]})

    def test_rapport_par_decision_dans_l_ordre_du_journal(self):
        self.record("T", "s", artefact(), decision="zeta")
        self.record("T", "s", artefact(), decision="alpha")
        self.verdict("T", "s", "accepter", decision="zeta")
        self.verdict("T", "s", "accepter", decision="alpha")
        _, out, _ = run("--journal", self.journal, "report", "--json")
        self.assertEqual(list(json.loads(out)), ["zeta", "alpha"])
        self.assertEqual(json.loads(out)["alpha"]["auto"], 1)

    def test_journal_ancien_sans_valeurs_ne_plante_pas(self):
        self.record("T", "s", artefact(value="humain", route="review", motif="x", proof=False))
        path = Path(self.journal)
        entry = json.loads(path.read_text(encoding="utf-8"))
        del entry["valeurs"]
        path.write_text(json.dumps(entry) + "\n" + json.dumps(
            {"type": "verdict", "horodatage": "2026-01-01T00:00:00", "tache": "T", "stack": "s", "decision": "auth", "verdict": "accepter", "valeur": None}) + "\n", encoding="utf-8")
        code, out, _ = run("--journal", self.journal, "report", "--json")
        self.assertEqual((code, json.loads(out)["auth"]["gardes_a_revoir"]), (0, {}))

    def test_verdicts_anciens_lus_comme_les_nouveaux(self):
        self.record("T", "s", artefact())
        for old, new in (("keep", "accepter"), ("modify", "corriger"), ("redo", "rejeter")):
            with self.subTest(old=old):
                with self.assertRaises(SystemExit):
                    self.verdict("T", "s", old)
                entry = {"type": "verdict", "tache": "T", "stack": "s", "decision": "auth", "verdict": old, "valeur": None}
                self.assertEqual(lj.joined(lj.read(Path(self.journal)) + [entry])[0]["verdict"]["verdict"], new)

    def test_passage_multi_etiquettes_hors_scoring_sans_plantage(self):
        values = {"q_oidc": "A", "q_saml": "B"}
        multi = artefact(value=["A"], route="review", motif="abstention_laya:q_saml", name="etiq_laya", key="etiq", proof=False)
        multi["decision"]["doutes"] = ["q_saml"]
        self.record("T", "multi", multi, decision="etiq", key="etiq", artefact="etiq_laya", values=values, rule_type="tous_les_oui")
        self.verdict("T", "multi", "accepter", decision="etiq")
        failed = artefact(value="humain", route="review", motif="echec_canal_laya", name="etiq_laya", key="etiq", proof=False)
        self.record("T", "simple", failed, decision="etiq", key="etiq", artefact="etiq_laya", values=values, rule_type="tous_les_oui")
        self.verdict("T", "simple", "accepter", decision="etiq")
        code, out, _ = run("--journal", self.journal, "report", "--json")
        summary = json.loads(out)["etiq"]
        self.assertEqual((code, summary["passages"], summary["multi_etiquettes"], summary["verdicts"], summary["renvois_humain"]),
                         (0, 2, 1, 1, 1))
        self.assertEqual((summary["seuils"], summary["gardes_a_revoir"]), ({}, {}))
        code, text, _ = run("--journal", self.journal, "report")
        self.assertIn("multi-étiquettes", text)

    def test_rapport_sans_multi_etiquettes_compte_zero(self):
        self.record("T", "s", artefact())
        self.verdict("T", "s", "accepter")
        _, out, _ = run("--journal", self.journal, "report", "--json")
        self.assertEqual(json.loads(out)["auth"]["multi_etiquettes"], 0)

    def test_journal_corrompu_signale(self):
        Path(self.journal).parent.mkdir(parents=True)
        Path(self.journal).write_text("pas du json\n", encoding="utf-8")
        code, _, err = run("--journal", self.journal, "report")
        self.assertEqual(code, 2)
        self.assertIn("ligne 1", err)

    def test_rapport_ignore_les_passages_d_un_autre_contrat(self):
        self.record("T", "ancien", artefact(fingerprint="f0"))
        self.verdict("T", "ancien", "corriger", "forwardauth")
        self.record("T", "recent", artefact(fingerprint="f1"))
        self.verdict("T", "recent", "accepter")
        _, out, _ = run("--journal", self.journal, "report", "--json")
        summary = json.loads(out)["auth"]
        self.assertEqual((summary["passages"], summary["autres_contrats"], summary["auto_corriges"]), (1, 1, 0))
        _, out, _ = run("--journal", self.journal, "report", "--json", "--all-contracts")
        self.assertEqual(json.loads(out)["auth"]["passages"], 2)


class ValueQuestionsTests(unittest.TestCase):
    def test_types_de_regle(self):
        self.assertEqual(rules.value_questions(rules.check_rule(contract(values={"a": "X", "b": "X", "c": "Y"}))),
                         {"X": ["a", "b"], "Y": ["c"]})
        steps = {"id": "e", "version": 1, "min_confidence": 0.8, "max_len": 1,
                 "questions": {"a": {}, "b": {}, "d": {}},
                 "regle": {"type": "etapes", "artefact": "x", "cle": "k", "defaut": {"valeur": "Z", "motif": "m"},
                           "etapes": [{"questions": ["a", "b"], "valeur": "A"},
                                      {"questions": ["d"], "valeur": "L", "affinage": {"question": "d", "valeur": "D"}}]}}
        steps["questions"] = {"a": {}, "b": {}, "d": {}, "e": {}}
        steps["regle"]["etapes"][1]["affinage"]["question"] = "e"
        steps["regle"]["etapes"][1]["questions"] = ["d"]
        self.assertEqual(rules.value_questions(rules.check_rule(steps)), {"A": ["a", "b"], "L": ["d"], "D": ["e"], "Z": []})


if __name__ == "__main__":
    unittest.main()
