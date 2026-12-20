"""Tests de `scoring_plateformes.py` : `python3 -m unittest discover -s <skill>/scripts/tests`.

La skill `laya` est remplacée par de faux scripts (même ligne de commande). Aucun réseau, aucun vrai service.
"""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent
sys.path.insert(0, str(SCRIPTS))

import scoring_plateformes as sp  # noqa: E402

CONTRACT = json.loads(sp.CONTRACT.read_text(encoding="utf-8"))
ALL_PLATFORMES = sp.known_plateformes(CONTRACT)

STUB_ENSURE = '''import json, sys
from pathlib import Path
scenario = json.loads((Path(__file__).parent / "scenario.json").read_text())["ensure"]
print(json.dumps({"etat": scenario.get("etat", "deja_demarre")}))
sys.exit(scenario.get("code", 0))
'''

STUB_CALL = '''import json, sys
from pathlib import Path
here = Path(__file__).parent
args = sys.argv[1:]
contract = json.loads(Path(args[args.index("--contract") + 1]).read_text())
doc = sys.stdin.read()
scenario = json.loads((here / "scenario.json").read_text())
(here / "calls.jsonl").open("a").write(json.dumps({
    "questions": sorted(contract["questions"]), "doc_len": len(doc), "doc_head": doc[:120],
}) + "\\n")
if scenario.get("call_code"):
    sys.exit(scenario["call_code"])
reponses = scenario.get("reponses", {})
answers = {}
for name in contract["questions"]:
    raw = reponses.get(name, {"noul": 0.5, "answer_confidence": 1.0})
    if raw == "abstain":
        answers[name] = {"type": "noul", "noul": 0.5, "abstention": "abstained", "answer_confidence": 0.9}
    elif raw == "low":
        answers[name] = {"type": "noul", "noul": 0.8, "low_confidence": True, "answer_confidence": 0.9}
    else:
        answers[name] = {"type": "noul", "noul": raw["noul"], "answer_confidence": raw.get("answer_confidence", 1.0)}
if scenario.get("incomplete"):
    answers.pop(scenario["incomplete"])
print(json.dumps({"answers": answers, "usage": {}}))
sys.exit(0)
'''

def full_eval() -> dict:
    """Scénario où toutes les plateformes sont évaluées, Databricks en tête."""
    reponses = {}
    for name in ALL_PLATFORMES:
        base = {"snowflake": 0.85, "databricks": 0.95}.get(name, 0.4)
        for critere in ("usage", "simplicite", "securite"):
            reponses[f"{name}__{critere}"] = {"noul": base, "answer_confidence": 1.0}
    return {"reponses": reponses}


class Base(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.skill = self.root / "laya-skill"
        self.skill.mkdir()
        for name, text in (("laya_ensure.py", STUB_ENSURE), ("laya_call.py", STUB_CALL)):
            (self.skill / name).write_text(text, encoding="utf-8")
        self.contexte = self.root / "contexte.md"
        self.contexte.write_text(
            "Organisation Microsoft (M365, Azure). Besoins : analytics self-service Power BI, "
            "conformité RGPD. Équipe data restreinte.",
            encoding="utf-8",
        )
        self.scenario({"ensure": {"code": 0}, **full_eval()})

    def scenario(self, data: dict) -> None:
        (self.skill / "scenario.json").write_text(json.dumps(data), encoding="utf-8")

    def calls(self) -> list[dict]:
        path = self.skill / "calls.jsonl"
        if not path.exists():
            return []
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]

    def run_script(self, *extra: str) -> tuple[int, dict | None, str]:
        argv = ["--contexte", str(self.contexte), "--laya-dir", str(self.skill), *extra]
        out_file = self.root / "artefact.json"
        argv += ["--out", str(out_file)]
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = sp.main(argv)
        artefact = json.loads(out_file.read_text(encoding="utf-8")) if out_file.exists() else None
        return code, artefact, stderr.getvalue()


class TestScoringPlateformes(Base):
    def test_evaluation_complete(self) -> None:
        code, artefact, stderr = self.run_script()
        self.assertEqual(code, 0)
        self.assertIsNotNone(artefact)
        self.assertEqual(artefact["plateformes"], ALL_PLATFORMES)
        self.assertEqual(artefact["recommandation"], "databricks")
        self.assertEqual(artefact["motif"], "meilleur_total_pondere")
        # Total pondéré Databricks : 0.95 × (40+30+30)/100 = 0.95.
        self.assertAlmostEqual(artefact["scores"]["databricks"]["total_pondere"], 0.95, places=4)
        # Une seule passe, document = contexte + fiches.
        calls = self.calls()
        self.assertEqual(len(calls), 1)
        self.assertIn("Contexte client", calls[0]["doc_head"])
        self.assertGreater(calls[0]["doc_len"], 1000)
        self.assertEqual(len(calls[0]["questions"]), 18)
        self.assertIn("Plateforme", stderr)

    def test_doute_echec_ferme(self) -> None:
        scenario = full_eval()
        scenario["reponses"]["snowflake__securite"] = "low"
        self.scenario({"ensure": {"code": 0}, **scenario})
        code, artefact, _ = self.run_script()
        self.assertEqual(code, 0)
        self.assertEqual(artefact["scores"]["snowflake"]["statut"], "non_evalue")
        self.assertEqual(artefact["scores"]["snowflake"]["motifs"], ["doute_laya"])
        self.assertIsNone(artefact["scores"]["snowflake"]["total_pondere"])
        self.assertEqual(artefact["recommandation"], "humain")
        self.assertEqual(artefact["motif"], "plateformes_non_evaluees")

    def test_abstention_non_evaluee(self) -> None:
        scenario = full_eval()
        scenario["reponses"]["sap__usage"] = "abstain"
        self.scenario({"ensure": {"code": 0}, **scenario})
        code, artefact, _ = self.run_script()
        self.assertEqual(code, 0)
        self.assertEqual(artefact["scores"]["sap"]["statut"], "non_evalue")
        self.assertEqual(artefact["recommandation"], "humain")

    def test_service_indisponible(self) -> None:
        self.scenario({"ensure": {"code": 3}})
        code, artefact, stderr = self.run_script()
        self.assertEqual(code, 3)
        self.assertIsNone(artefact)
        self.assertIn("indisponible", stderr)
        self.assertEqual(self.calls(), [])

    def test_reponse_incomplete(self) -> None:
        scenario = full_eval()
        scenario["incomplete"] = "sap__usage"
        self.scenario({"ensure": {"code": 0}, **scenario})
        code, artefact, _ = self.run_script()
        self.assertEqual(code, 4)
        self.assertIsNone(artefact)

    def test_call_echoue(self) -> None:
        scenario = full_eval()
        scenario["call_code"] = 4
        self.scenario({"ensure": {"code": 0}, **scenario})
        code, artefact, _ = self.run_script()
        self.assertEqual(code, 4)
        self.assertIsNone(artefact)

    def test_poids_invalide_avant_appel(self) -> None:
        code, artefact, stderr = self.run_script("--poids", "usage=50,simplicite=30")
        self.assertEqual(code, 2)
        self.assertIsNone(artefact)
        self.assertIn("100", stderr)
        self.assertEqual(self.calls(), [])

    def test_poids_personnalises(self) -> None:
        code, artefact, _ = self.run_script("--poids", "usage=100,simplicite=0,securite=0")
        self.assertEqual(code, 0)
        # Total = probabilité « usage » seule.
        self.assertAlmostEqual(artefact["scores"]["databricks"]["total_pondere"], 0.95, places=4)
        self.assertEqual(artefact["poids"], {"usage": 100.0, "simplicite": 0.0, "securite": 0.0})

    def test_filtre_plateformes(self) -> None:
        code, artefact, _ = self.run_script("--plateformes", "snowflake,databricks")
        self.assertEqual(code, 0)
        self.assertEqual(artefact["plateformes"], ["snowflake", "databricks"])
        calls = self.calls()
        self.assertEqual(len(calls), 1)
        self.assertEqual(sorted(calls[0]["questions"]), [
            "databricks__securite", "databricks__simplicite", "databricks__usage",
            "snowflake__securite", "snowflake__simplicite", "snowflake__usage",
        ])

    def test_plateforme_inconnue(self) -> None:
        code, artefact, stderr = self.run_script("--plateformes", "oracle")
        self.assertEqual(code, 2)
        self.assertIsNone(artefact)
        self.assertIn("oracle", stderr)
        self.assertEqual(self.calls(), [])

    def test_contexte_manquant(self) -> None:
        argv = ["--contexte", str(self.root / "absent.md"), "--laya-dir", str(self.skill)]
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            code = sp.main(argv)
        self.assertEqual(code, 2)
        self.assertEqual(self.calls(), [])

    def test_ex_aequo_vers_humain(self) -> None:
        scenario = full_eval()
        for name in ALL_PLATFORMES:
            for critere in ("usage", "simplicite", "securite"):
                scenario["reponses"][f"{name}__{critere}"] = {"noul": 0.5, "answer_confidence": 1.0}
        self.scenario({"ensure": {"code": 0}, **scenario})
        code, artefact, _ = self.run_script()
        self.assertEqual(code, 0)
        self.assertEqual(artefact["recommandation"], "humain")
        self.assertIn("ex_aequo", artefact["motif"])


if __name__ == "__main__":
    unittest.main()