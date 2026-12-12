#!/usr/bin/env python3
"""Tests du journal Laya : consignation, verdict, rapport. Aucun réseau, répertoire temporaire."""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import laya_journal as lj  # noqa: E402


def artefact(value="oidc", route="auto", motif="oidc_disponible", confidence=0.97, proof=True, name="auth_type_preselectionne_laya", key="auth_type", fingerprint="f1"):
    return {
        "artefact": name, "source": {"sha256": "a" * 64, "caracteres": 100, "tronquee": False},
        "contrat": {"id": "auth-preselection", "version": 5, "empreinte": fingerprint},
        "decision": {key: value, "route": route, "motif": motif},
        "preuve": {"min_confidence": 0.8, "routing_model": "multilingual", "reponses": {
            "oidc_disponible": {"noul": 0.97, "answer_confidence": confidence, "abstention": "passed", "low_confidence": False, "preuve_trouvee": proof},
            "saml_disponible": {"noul": 0.1, "answer_confidence": 0.9, "abstention": "passed", "low_confidence": False, "preuve_trouvee": False}}},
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
        self.journal = str(Path(self.tmp.name) / "laya" / "journal.jsonl")

    def record(self, task, stack, art, decision="auth"):
        path = Path(self.tmp.name) / f"{task}-{stack}.json"
        path.write_text(json.dumps(art), encoding="utf-8")
        return run("--journal", self.journal, "record", "--task", task, "--stack", stack, "--decision", decision, "--artefact", str(path))

    def verdict(self, task, stack, verdict, value=None, decision="auth"):
        extra = ["--valeur", value] if value else []
        return run("--journal", self.journal, "verdict", "--task", task, "--stack", stack, "--decision", decision, "--verdict", verdict, *extra)

    def test_passage_sans_extrait_ni_secret(self):
        self.assertEqual(self.record("T1", "stack-a", artefact())[0], 0)
        line = Path(self.journal).read_text(encoding="utf-8")
        entry = json.loads(line)
        self.assertEqual(entry["type"], "passage")
        self.assertEqual(entry["reponses"]["oidc_disponible"]["answer_confidence"], 0.97)
        self.assertNotIn("documentation", line)
        self.assertEqual(entry["source"]["sha256"], "a" * 64)

    def test_decisions_derivees_des_contrats(self):
        self.assertEqual(lj.DECISIONS["database"], {"key": "database_type", "artefact": "database_type_preselectionne_laya", "values": {
            "postgres": ["postgres_disponible"], "mysql": ["mysql_disponible"], "mariadb": ["mariadb_disponible"],
            "mongodb": ["mongodb_disponible"], "none": ["stockage_embarque"]}})
        self.assertEqual(lj.DECISIONS["kuma"]["values"]["FATAL"], ["dependance_multiple", "domotique_critique"])
        self.assertEqual(lj.DECISIONS["kuma"]["key"], "kuma_level")
        self.assertEqual(lj.DECISIONS["groupe"]["values"], {
            "Gestion Gaston": ["administratif_technique"], "Développeurs": ["developpement"], "Canada": ["usage_courant"]})

    def test_artefact_d_une_autre_decision_refuse(self):
        code, _, err = self.record("T1", "stack-a", artefact(), decision="database")
        self.assertEqual(code, 2)
        self.assertIn("artefact attendu", err)
        self.assertFalse(Path(self.journal).exists())

    def test_verdict_invalide(self):
        self.assertEqual(self.verdict("T1", "stack-a", "modify")[0], 2)  # modify sans valeur
        self.assertEqual(self.verdict("T1", "stack-a", "keep", "inconnu")[0], 2)
        self.assertFalse(Path(self.journal).exists())

    def test_ajout_seul(self):
        self.record("T1", "stack-a", artefact())
        self.verdict("T1", "stack-a", "keep")
        self.verdict("T1", "stack-a", "modify", "forwardauth")
        lines = Path(self.journal).read_text(encoding="utf-8").splitlines()
        self.assertEqual([json.loads(x)["type"] for x in lines], ["passage", "verdict", "verdict"])

    def test_dernier_verdict_prime(self):
        self.record("T1", "stack-a", artefact())
        self.verdict("T1", "stack-a", "keep")
        self.verdict("T1", "stack-a", "modify", "forwardauth")
        item = lj.joined(lj.read(Path(self.journal)))[0]
        self.assertEqual(lj.final_value(item), "forwardauth")

    def test_rapport_echantillon_insuffisant(self):
        self.record("T1", "stack-a", artefact())
        self.verdict("T1", "stack-a", "keep")
        code, out, _ = run("--journal", self.journal, "report")
        self.assertEqual(code, 0)
        self.assertIn("échantillon insuffisant", out)
        self.assertIn("Propositions seulement", out)

    def test_seuil_propose_au_dessus_des_corrections(self):
        for i, confidence in enumerate((0.82, 0.88, 0.93, 0.95, 0.97, 0.99)):
            stack = f"s{i}"
            self.record("T", stack, artefact(confidence=confidence))
            wrong = confidence == 0.88
            self.verdict("T", stack, "modify" if wrong else "keep", "forwardauth" if wrong else None)
        code, out, _ = run("--journal", self.journal, "report", "--min-verdicts", "5", "--json")
        self.assertEqual(code, 0)
        threshold = json.loads(out)["auth"]["seuils"]["oidc_disponible"]
        self.assertEqual(threshold["proposition"], 0.89)
        self.assertEqual((threshold["corrections"], threshold["decisions_conservees"]), (1, 4))

    def test_aucune_correction_seuil_inchange(self):
        for i in range(5):
            self.record("T", f"s{i}", artefact())
            self.verdict("T", f"s{i}", "keep")
        _, out, _ = run("--journal", self.journal, "report", "--min-verdicts", "5", "--json")
        self.assertIn("seuil inchangé", json.loads(out)["auth"]["seuils"]["oidc_disponible"]["motif"])

    def test_garde_a_revoir(self):
        self.record("T", "stackx", artefact(value="humain", route="review", motif="abstention_laya:oidc_disponible", proof=False))
        self.verdict("T", "stackx", "modify", "oidc")
        _, out, _ = run("--journal", self.journal, "report", "--json")
        self.assertEqual(json.loads(out)["auth"]["gardes_a_revoir"], {"oidc_disponible": ["stackx"]})

    def test_journal_corrompu_signale(self):
        Path(self.journal).parent.mkdir(parents=True)
        Path(self.journal).write_text("pas du json\n", encoding="utf-8")
        code, _, err = run("--journal", self.journal, "report")
        self.assertEqual(code, 2)
        self.assertIn("ligne 1", err)

    def test_database(self):
        art = artefact(value="postgres", motif="postgres_disponible", name="database_type_preselectionne_laya", key="database_type")
        art["preuve"]["reponses"] = {"postgres_disponible": {"noul": 0.97, "answer_confidence": 0.97, "abstention": "passed", "low_confidence": False, "preuve_trouvee": True}}
        self.assertEqual(self.record("T", "stack-a", art, "database")[0], 0)
        self.assertEqual(self.verdict("T", "stack-a", "keep", decision="database")[0], 0)
        _, out, _ = run("--journal", self.journal, "report", "--json")
        self.assertEqual(json.loads(out)["database"]["auto"], 1)

    def kuma_artefact(self, value="WARN", motif="sauvegarde", proof=True):
        art = artefact(value=value, motif=motif, name="kuma_level_preselectionne_laya", key="kuma_level")
        art["preuve"]["reponses"] = {
            "sauvegarde": {"noul": 0.97, "answer_confidence": 0.97, "abstention": "passed", "low_confidence": False, "preuve_trouvee": proof},
            "dependance_multiple": {"noul": 0.1, "answer_confidence": 0.9, "abstention": "passed", "low_confidence": False, "preuve_trouvee": proof},
        }
        return art

    def test_kuma(self):
        self.assertEqual(self.record("T", "stack-a", self.kuma_artefact(), "kuma")[0], 0)
        self.assertEqual(self.verdict("T", "stack-a", "modify", "FATAL", decision="kuma")[0], 0)
        self.assertEqual(self.verdict("T", "stack-a", "modify", "CRITICAL", decision="kuma")[0], 2)
        _, out, _ = run("--journal", self.journal, "report", "--json")
        self.assertEqual(json.loads(out)["kuma"]["auto_corriges"], 1)

    def test_kuma_garde_a_revoir_couvre_les_questions_du_niveau(self):
        art = self.kuma_artefact(value="humain", motif="aucun_niveau_determine", proof=False)
        art["decision"]["route"] = "review"
        self.record("T", "stackx", art, "kuma")
        self.verdict("T", "stackx", "modify", "FATAL", decision="kuma")
        _, out, _ = run("--journal", self.journal, "report", "--json")
        self.assertEqual(json.loads(out)["kuma"]["gardes_a_revoir"], {"dependance_multiple": ["stackx"]})

    def test_groupe(self):
        art = artefact(value="Canada", motif="usage_courant", name="main_group_preselectionne_laya", key="main_group")
        art["preuve"]["reponses"] = {"usage_courant": {"noul": 0.97, "answer_confidence": 0.97, "abstention": "passed", "low_confidence": False, "preuve_trouvee": True}}
        self.assertEqual(self.record("T", "stack-a", art, "groupe")[0], 0)
        self.assertEqual(self.verdict("T", "stack-a", "modify", "Développeurs", decision="groupe")[0], 0)
        self.assertEqual(self.verdict("T", "stack-a", "modify", "Admins", decision="groupe")[0], 2)
        _, out, _ = run("--journal", self.journal, "report", "--json")
        self.assertEqual(json.loads(out)["groupe"]["auto_corriges"], 1)

    def test_rapport_ignore_les_passages_d_un_autre_contrat(self):
        self.record("T", "ancien", artefact(fingerprint="f0"))
        self.verdict("T", "ancien", "modify", "forwardauth")
        self.record("T", "recent", artefact(fingerprint="f1"))
        self.verdict("T", "recent", "keep")
        _, out, _ = run("--journal", self.journal, "report", "--json")
        summary = json.loads(out)["auth"]
        self.assertEqual((summary["passages"], summary["autres_contrats"], summary["auto_corriges"]), (1, 1, 0))
        _, out, _ = run("--journal", self.journal, "report", "--json", "--all-contracts")
        self.assertEqual(json.loads(out)["auth"]["passages"], 2)


if __name__ == "__main__":
    unittest.main()
