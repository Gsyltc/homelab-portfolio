"""Tests de `security_impact.py` : `python3 -m unittest discover -s core/scripts/tests`.

La skill `laya` est remplacée par de faux scripts (même ligne de commande) ; un test fait tourner les vrais
`laya_measure.py` et `laya_journal.py` contre un faux serveur HTTP local. Aucun réseau externe, aucun vrai service.
"""

from __future__ import annotations

import io
import json
import os
import sys
import tempfile
import threading
import unittest
from contextlib import redirect_stderr, redirect_stdout
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent
REAL_SKILL = SCRIPTS.parents[1] / "plugins" / "general-purpose-assistant" / "skills" / "laya" / "scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(REAL_SKILL))

os.environ.setdefault("SENSORS_SOURCE_COMMIT", "test")

import laya_rules  # noqa: E402
import security_impact as si  # noqa: E402
import sensor  # noqa: E402

STUB_ENSURE = '''import json, sys
from pathlib import Path
scenario = json.loads((Path(__file__).parent / "scenario.json").read_text())["ensure"]
print(json.dumps({"etat": scenario["etat"]}))
sys.exit(scenario["code"])
'''

STUB_MEASURE = '''import json, sys
from pathlib import Path
here = Path(__file__).parent
args = sys.argv[1:]
contract = json.loads(Path(args[args.index("--contract") + 1]).read_text())
out = Path(args[args.index("--out") + 1])
doc = Path(args[args.index("--doc") + 1]).read_text()
with (here / "calls.jsonl").open("a") as f:
    f.write(json.dumps({"cmd": "measure", "contract": contract["id"], "doc": doc, "pages": "--page" in args}) + "\\n")
scenario = json.loads((here / "scenario.json").read_text())["artefacts"]
if scenario.get(contract["id"]) == "echec":
    sys.exit(4)
out.write_text(json.dumps(scenario.get(contract["id"]) or {"decision": {"categories": [], "doutes": [], "route": "auto", "motif": "aucun_impact_possible"}, "preuve": {"reponses": {}}}))
'''

STUB_JOURNAL = '''import json, sys
from pathlib import Path
here = Path(__file__).parent
with (here / "calls.jsonl").open("a") as f:
    f.write(json.dumps({"cmd": "journal", "args": sys.argv[1:]}) + "\\n")
sys.exit(json.loads((here / "scenario.json").read_text()).get("journal", 0))
'''

CLASSIFICATION = """# Données

## Classification des données

| ID | Nom | Description | Taxonomie | Renseignement personnel | Confidentialité |
| --- | --- | --- | --- | --- | --- |
| DON-001 | {name} | commandes | interne | {personal} | faible |
"""
REGISTRE = """## Registre des besoins et exigences

| ID | Type | Intitulé | Énoncé | Parent | MoSCoW | Domaine | Statut | Issue d'origine |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BA-001 | BA | Commander | Le client commande | | Must | affaires | actif | HOM-1 |
| EX-001 | EX | Authentifier | Le système SHALL authentifier | BA-001 | Must | securite | actif | HOM-1 |
"""
MERMAID = "# Contexte\n\n```mermaid\nflowchart LR\n  U[Client externe] --> W[Portail]\n  W --> D[(Base)]\n```\n"
INTERNAL = "# Contexte\n\n```mermaid\nflowchart LR\n  W[Portail] --> D[(Base)]\n```\n"
DEMANDE = "Portail de commandes pour des clients, avec authentification et base de données."


def contract(pack: str) -> dict:
    return json.loads((si.CONTRACTS / f"{pack}.questions.json").read_text(encoding="utf-8"))


def question_of(pack: str, value: str) -> str:
    return {v: q for q, v in contract(pack)["regle"]["valeurs"].items()}[value]


def artefact(pack: str, yes: tuple[str, ...] = (), doubts: tuple[str, ...] = (), confidence: float = 0.95) -> dict:
    """Artefact d'un passage `tous_les_oui` : `yes` en valeurs (`STRIDE-S`), `doubts` en valeurs."""
    rule = contract(pack)["regle"]
    answers = {question_of(pack, v): {"noul": 0.9, "answer_confidence": confidence} for v in yes}
    answers.update({question_of(pack, v): {"noul": 0.5, "abstention": "x", "answer_confidence": 0.4} for v in doubts})
    return {"decision": {rule["cle"]: list(yes), "doutes": [question_of(pack, v) for v in doubts], "route": "review" if doubts else "auto",
                         "motif": "x"}, "preuve": {"reponses": answers}}


class Base(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.projet = self.root / "acme" / "odc"
        self.skill = self.root / "skill"
        self.skill.mkdir()
        for name, text in (("laya_ensure.py", STUB_ENSURE), ("laya_measure.py", STUB_MEASURE), ("laya_journal.py", STUB_JOURNAL)):
            (self.skill / name).write_text(text, encoding="utf-8")
        self.write("documentation/10-cycle_vie_donnees.md", CLASSIFICATION.format(name="Commande", personal="Non"))
        self.write("documentation/06-vues.md", INTERNAL)
        self.write("documentation/03-besoins_affaires_exigences.md", REGISTRE)
        self.write(".a-valider/HOM-1/demande.txt", DEMANDE)
        self.scenario({})

    def write(self, rel: str, text: str) -> Path:
        path = self.projet / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def scenario(self, artefacts: dict, code: int = 0, etat: str = "deja_demarre", **extra: object) -> None:
        data = {"ensure": {"code": code, "etat": etat}, "artefacts": artefacts, **extra}
        (self.skill / "scenario.json").write_text(json.dumps(data), encoding="utf-8")

    def run_cmd(self, command: str, *extra: str, issue: str = "HOM-1") -> tuple[int, dict, str]:
        argv = [command, "--projet", str(self.projet), "--issue", issue, *extra]
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = si.main(argv)
        return code, (json.loads(out.getvalue()) if out.getvalue() else {}), err.getvalue()

    def launch(self, *extra: str, laya: bool = True, issue: str = "HOM-1") -> tuple[int, dict, str]:
        args = ["--demande", ".a-valider/HOM-1/demande.txt", "--delai", "5"]
        if laya:
            args += ["--laya-dir", str(self.skill)]
        return self.run_cmd("lancer", *args, *extra, issue=issue)

    def output(self, issue: str = "HOM-1") -> dict:
        return json.loads((self.projet / ".a-valider" / issue / si.OUTPUT_NAME).read_text(encoding="utf-8"))

    def impacts(self) -> dict[str, dict]:
        return {i["categorie"]: i for i in self.output()["impacts"]}

    def calls(self) -> list[dict]:
        path = self.skill / "calls.jsonl"
        return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []

    def measured(self) -> list[str]:
        return [c["contract"] for c in self.calls() if c["cmd"] == "measure"]


class ContractTests(unittest.TestCase):
    def test_contrats_valides_pour_la_skill(self):
        for pack in (*si.CORE_PACKS, *si.RISK_PACKS, *si.NORM_PACKS):
            data = contract(pack)
            rule = laya_rules.check_rule(data)
            self.assertEqual(rule["type"], "tous_les_oui", pack)
            self.assertEqual(data["model"], "multilingual", pack)
            self.assertEqual(data["id"], pack)
            self.assertEqual(set(data["intitules"]), set(data["questions"]), pack)
            self.assertIn(pack, si.LABELS)

    def test_tailles_des_packs(self):
        sizes = {p: len(contract(p)["questions"]) for p in (*si.CORE_PACKS, *si.RISK_PACKS, *si.NORM_PACKS)}
        self.assertEqual((sizes["stride"], sizes["owasp-top10"]), (6, 10))
        self.assertEqual((sizes["nist-csf"], sizes["pci-dss"], sizes["gdpr"], sizes["lprpde"]), (6, 12, 7, 10))

    def test_categories(self):
        self.assertEqual(sorted(contract("stride")["regle"]["valeurs"].values()),
                         [f"STRIDE-{c}" for c in "DEIRST"])
        self.assertEqual(list(contract("owasp-top10")["regle"]["valeurs"].values()), [f"OWASP-A{n:02d}" for n in range(1, 11)])

    def test_stride_sans_terme_de_preuve(self):
        self.assertFalse(any("preuve" in q for q in contract("stride")["questions"].values()))

    def test_questions_demandent_un_impact_possible(self):
        for pack in (*si.CORE_PACKS, *si.RISK_PACKS, *si.NORM_PACKS):
            for name, question in contract(pack)["questions"].items():
                self.assertIn("possible", question["instructions"], f"{pack}/{name}")
                self.assertTrue(question["instructions"].endswith("?"), f"{pack}/{name}")

    def test_contrats_sans_secret_ni_workflow(self):
        for pack in si.LABELS:
            self.assertNotRegex((si.CONTRACTS / f"{pack}.questions.json").read_text(encoding="utf-8"), r"(?i)adr-\d|password=|secret=")


class PacksTests(Base):
    def test_socle_seul_par_defaut(self):
        code, trace, _ = self.launch()
        self.assertEqual(code, 0)
        self.assertEqual(self.measured(), ["stride", "owasp-top10"])
        self.assertEqual(trace["mode"], "nominal")
        self.assertEqual([p["nom"] for p in self.output()["packs"]], ["stride", "owasp-top10"])

    def test_risques_documentes_ajoute_nist_et_cobit(self):
        self.launch("--risques-documentes")
        self.assertEqual(self.measured(), ["stride", "owasp-top10", "nist-csf", "cobit"])

    def test_norme_avec_reference(self):
        code, _, _ = self.launch("--norme", "loi-25=COM-0123", "--norme", "gdpr=COM-0123")
        self.assertEqual(code, 0)
        packs = {p["nom"]: p for p in self.output()["packs"]}
        self.assertEqual(packs["loi-25"], {"nom": "loi-25", "activation": "norme", "reference": "COM-0123"})
        self.assertEqual(self.measured(), ["stride", "owasp-top10", "loi-25", "gdpr"])

    def test_norme_sans_reference_refusee_sans_rien_ecrire(self):
        for value in ("pci-dss", "pci-dss=", "pci-dss= "):
            code, _, err = self.launch("--norme", value)
            self.assertEqual(code, 2, value)
            self.assertIn("référence", err)
        self.assertFalse((self.projet / ".a-valider" / "HOM-1" / si.OUTPUT_NAME).exists())
        self.assertEqual(self.calls(), [])

    def test_norme_inconnue_ou_du_socle_refusee(self):
        for value in ("stride=COM-1", "ssi=COM-1"):
            self.assertEqual(self.launch("--norme", value)[0], 2)

    def test_aucune_norme_sans_demande_explicite(self):
        self.launch("--risques-documentes")
        self.assertFalse(set(self.measured()) & set(si.NORM_PACKS))


class DetectionTests(Base):
    def test_oui_de_laya_cree_un_impact_detecte(self):
        self.scenario({"stride": artefact("stride", yes=("STRIDE-I", "STRIDE-E")), "owasp-top10": artefact("owasp-top10", yes=("OWASP-A01",))})
        self.launch()
        data = self.output()
        self.assertEqual([i["id"] for i in data["impacts"]][:3], ["SI-001", "SI-002", "SI-003"])
        impacts = self.impacts()
        self.assertEqual(impacts["STRIDE-I"]["statut"], si.DETECTED)
        self.assertEqual(impacts["STRIDE-I"]["mode"], "laya")
        self.assertEqual(impacts["STRIDE-I"]["confiance"], 0.95)
        self.assertEqual(impacts["OWASP-A01"]["intitule"], "Contrôle d'accès défaillant")
        self.assertEqual(impacts["OWASP-A01"]["pack"], "owasp-top10")
        self.assertEqual(set(impacts["STRIDE-E"]["source"]), {"entree", "empreinte"})

    def test_un_seul_oui_suffit(self):
        self.scenario({"owasp-top10": artefact("owasp-top10", yes=("OWASP-A07",))})
        self.launch()
        self.assertEqual([i["categorie"] for i in self.output()["impacts"]], ["OWASP-A07"])

    def test_aucun_oui_aucun_impact(self):
        code, trace, _ = self.launch()
        self.assertEqual(code, 0)
        self.assertEqual(self.output()["impacts"], [])
        self.assertEqual(trace["a_confirmer"], 0)

    def test_doute_devient_a_confirmer(self):
        self.scenario({"stride": artefact("stride", yes=("STRIDE-S",), doubts=("STRIDE-R",))})
        self.launch()
        impacts = self.impacts()
        self.assertEqual(impacts["STRIDE-S"]["statut"], si.DETECTED)
        self.assertEqual(impacts["STRIDE-R"]["statut"], si.TO_CONFIRM)
        self.assertEqual(impacts["STRIDE-R"]["motif"], "abstention_laya:repudiation")

    def test_echec_ferme_un_impact_a_confirmer_pour_le_pack(self):
        self.scenario({"stride": "echec", "owasp-top10": artefact("owasp-top10", yes=("OWASP-A03",))})
        self.launch()
        impacts = self.impacts()
        self.assertEqual(impacts["STRIDE"]["statut"], si.TO_CONFIRM)
        self.assertEqual(impacts["STRIDE"]["motif"], "echec_canal_laya")
        self.assertEqual(impacts["OWASP-A03"]["statut"], si.DETECTED)

    def test_artefact_en_erreur(self):
        bad = {"decision": {"categories": "humain", "route": "review", "motif": "echec_canal_laya"}, "erreur": "serveur"}
        self.scenario({"stride": bad})
        self.launch()
        self.assertEqual(self.impacts()["STRIDE"]["statut"], si.TO_CONFIRM)

    def test_service_indisponible_mode_degrade(self):
        self.scenario({}, code=3, etat="indisponible")
        code, trace, _ = self.launch()
        self.assertEqual(code, 0)
        self.assertEqual(trace["mode"], "degrade")
        self.assertEqual(self.measured(), [])
        impacts = self.impacts()
        self.assertEqual({k for k in impacts if k in si.LABELS.values()}, {"STRIDE", "OWASP"})
        self.assertTrue(all(i["statut"] == si.TO_CONFIRM and i["motif"] == "mode_degrade" for k, i in impacts.items() if k in ("STRIDE", "OWASP")))
        self.assertEqual(self.output()["service"], {"mode": "degrade", "etat": "indisponible"})

    def test_degrade_un_impact_par_pack_actif(self):
        self.scenario({}, code=3, etat="indisponible")
        self.launch("--risques-documentes", "--norme", "pci-dss=COM-9")
        self.assertEqual({i["categorie"] for i in self.output()["impacts"] if i["pack"] != "stride" or i["categorie"] == "STRIDE"} & set(si.LABELS.values()),
                         {"STRIDE", "OWASP", "NIST", "COBIT", "PCI"})

    def test_skill_absente_mode_degrade(self):
        code, trace, _ = self.launch(laya=False)
        self.assertEqual(code, 0)
        self.assertEqual((trace["mode"], trace["service"]), ("degrade", "skill_absente"))

    def test_seuil_provisoire_documente(self):
        self.launch()
        seuil = self.output()["seuil"]
        self.assertEqual(seuil["min_confidence"], 0.9)
        self.assertIn("calibration différée", seuil["note"])


class RuleTests(Base):
    def test_flux_externe_sur_diagramme(self):
        self.write("documentation/06-vues.md", MERMAID)
        _, trace, _ = self.launch("--diagramme", "documentation/06-vues.md")
        impacts = self.impacts()
        for cat in ("STRIDE-S", "STRIDE-T"):
            self.assertEqual((impacts[cat]["mode"], impacts[cat]["statut"], impacts[cat]["confiance"]), ("regle", si.DETECTED, 1.0))
        self.assertTrue(impacts["STRIDE-S"]["source"]["entree"].startswith("documentation/06-vues.md:"))
        self.assertTrue(impacts["STRIDE-S"]["detail"][0].startswith("documentation/06-vues.md:"))

    def test_diagramme_sans_flux_externe(self):
        self.launch("--diagramme", "documentation/06-vues.md")
        self.assertNotIn("STRIDE-S", self.impacts())

    def test_diagramme_non_fourni_pas_de_regle(self):
        self.write("documentation/06-vues.md", MERMAID)
        self.launch()
        self.assertEqual(self.output()["impacts"], [])

    def test_declaration_externe_puis_relation(self):
        text = "```plantuml\nSystem_Ext(paiement, \"Paiement\")\nRel(app, paiement, \"appelle\")\n```\n"
        self.write("documentation/07.md", text)
        self.launch("--diagramme", "documentation/07.md")
        self.assertEqual(self.impacts()["STRIDE-S"]["statut"], si.DETECTED)

    def test_diagramme_illisible_a_confirmer(self):
        self.launch("--diagramme", "documentation/absent.md")
        impacts = self.impacts()
        self.assertEqual(impacts["STRIDE-S"]["statut"], si.TO_CONFIRM)
        self.assertTrue(impacts["STRIDE-S"]["motif"].startswith("diagramme_illisible:"))

    def test_regle_et_laya_meme_categorie_regle_l_emporte_laya_cite(self):
        self.write("documentation/06-vues.md", MERMAID)
        self.scenario({"stride": artefact("stride", yes=("STRIDE-S",))})
        self.launch("--diagramme", "documentation/06-vues.md")
        impact = self.impacts()["STRIDE-S"]
        self.assertEqual(impact["mode"], "regle")
        self.assertEqual(impact["aussi"]["mode"], "laya")
        self.assertEqual([i["categorie"] for i in self.output()["impacts"]].count("STRIDE-S"), 1)

    def test_laya_detecte_la_regle_a_confirmer(self):
        self.write("documentation/10-cycle_vie_donnees.md", "# vide\n")
        self.scenario({"stride": artefact("stride", yes=("STRIDE-I",))})
        self.launch()
        impact = self.impacts()["STRIDE-I"]
        self.assertEqual((impact["statut"], impact["mode"]), (si.DETECTED, "laya"))
        self.assertEqual(impact["aussi"]["statut"], si.TO_CONFIRM)

    def test_renseignement_personnel(self):
        self.write("documentation/10-cycle_vie_donnees.md", CLASSIFICATION.format(name="Client", personal="Oui"))
        _, trace, _ = self.launch()
        impact = self.impacts()["STRIDE-I"]
        self.assertEqual((impact["mode"], impact["statut"]), ("regle", si.DETECTED))
        self.assertEqual(trace["signaux"][0]["id"], "renseignement_personnel")
        self.assertNotIn("LOI25", self.impacts())

    def test_renseignement_personnel_par_le_texte(self):
        self.write("documentation/10-cycle_vie_donnees.md", CLASSIFICATION.format(name="Données personnelles", personal=""))
        self.launch()
        self.assertEqual(self.impacts()["STRIDE-I"]["statut"], si.DETECTED)

    def test_signal_absent_si_norme_demandee(self):
        self.write("documentation/10-cycle_vie_donnees.md", CLASSIFICATION.format(name="Client", personal="Oui"))
        _, trace, _ = self.launch("--norme", "loi-25=COM-1")
        self.assertEqual(trace["signaux"], [])

    def test_classification_absente_a_confirmer(self):
        (self.projet / "documentation/10-cycle_vie_donnees.md").unlink()
        _, trace, _ = self.launch()
        impact = self.impacts()["STRIDE-I"]
        self.assertEqual((impact["statut"], impact["motif"]), (si.TO_CONFIRM, "entree_absente:classification_des_donnees"))
        self.assertTrue(trace["avertissements"])

    def test_classification_non_renseignee_a_confirmer(self):
        self.write("documentation/10-cycle_vie_donnees.md", CLASSIFICATION.format(name="A définir durant la conception détaillée", personal=""))
        self.launch()
        self.assertEqual(self.impacts()["STRIDE-I"]["motif"], "classification_non_renseignee")

    def test_classification_donnee_non_personnelle_aucun_impact(self):
        self.launch()
        self.assertNotIn("STRIDE-I", self.impacts())


class RerunTests(Base):
    def test_relance_idempotente(self):
        self.scenario({"stride": artefact("stride", yes=("STRIDE-I", "STRIDE-E"))})
        self.launch()
        first = self.output()["impacts"]
        _, trace, _ = self.launch()
        self.assertEqual(self.output()["impacts"], first)
        self.assertEqual(trace["ajoutes_ou_confirmes"], [])

    def test_relance_ajoute_sans_renumeroter(self):
        self.scenario({"stride": artefact("stride", yes=("STRIDE-I",))})
        self.launch()
        self.scenario({"stride": artefact("stride", yes=("STRIDE-E",))})
        _, trace, _ = self.launch()
        self.assertEqual([(i["id"], i["categorie"]) for i in self.output()["impacts"]], [("SI-001", "STRIDE-I"), ("SI-002", "STRIDE-E")])
        self.assertEqual(trace["ajoutes_ou_confirmes"], ["SI-002"])

    def test_aucun_impact_retire_quand_il_disparait(self):
        self.scenario({"stride": artefact("stride", yes=("STRIDE-I",))})
        self.launch()
        self.scenario({})
        self.launch()
        self.assertEqual([i["id"] for i in self.output()["impacts"]], ["SI-001"])

    def test_a_confirmer_devient_detecte_meme_identifiant(self):
        self.scenario({"stride": artefact("stride", doubts=("STRIDE-I",))})
        self.launch()
        self.assertEqual(self.output()["impacts"][0]["statut"], si.TO_CONFIRM)
        self.scenario({"stride": artefact("stride", yes=("STRIDE-I",))})
        self.launch()
        impacts = self.output()["impacts"]
        self.assertEqual([(i["id"], i["statut"]) for i in impacts], [("SI-001", si.DETECTED)])
        self.assertEqual(impacts[0]["precedent"]["statut"], si.TO_CONFIRM)

    def test_detecte_n_est_jamais_declasse(self):
        self.scenario({"stride": artefact("stride", yes=("STRIDE-I",))})
        self.launch()
        self.scenario({"stride": artefact("stride", doubts=("STRIDE-I",))})
        self.launch()
        self.assertEqual(self.output()["impacts"][0]["statut"], si.DETECTED)

    def test_pack_evalue_apres_un_passage_degrade_supplante(self):
        self.scenario({}, code=3, etat="indisponible")
        self.launch()
        self.scenario({"stride": artefact("stride", yes=("STRIDE-E",))})
        self.launch()
        impacts = self.output()["impacts"]
        by_cat = {i["categorie"]: i for i in impacts}
        self.assertTrue(by_cat["STRIDE"]["supplante"])
        self.assertTrue(by_cat["OWASP"]["supplante"])
        self.assertEqual(by_cat["STRIDE-E"]["id"], "SI-003")
        self.assertEqual(len({i["id"] for i in impacts}), len(impacts))

    def test_fichier_existant_invalide_refuse(self):
        path = self.projet / ".a-valider" / "HOM-1"
        path.mkdir(parents=True, exist_ok=True)
        (path / si.OUTPUT_NAME).write_text('{"impacts": [{"id": "X"}]}', encoding="utf-8")
        self.assertEqual(self.launch()[0], 2)


class VerifyTests(Base):
    def setUp(self) -> None:
        super().setUp()
        self.scenario({"stride": artefact("stride", yes=("STRIDE-I", "STRIDE-E"))})
        self.launch()

    def set_registre(self, extra: str) -> None:
        self.write("documentation/03-besoins_affaires_exigences.md", REGISTRE + extra)

    def test_impacts_sans_exigence(self):
        code, report, _ = self.run_cmd("verifier")
        self.assertEqual(code, 1)
        self.assertEqual(report["sans_exigence"], ["SI-001", "SI-002"])

    def test_exigence_qui_cite_l_impact(self):
        self.set_registre("| EX-002 | EX | Confidentialité | SHALL chiffrer (SI-001) | BA-001 | Must | securite | actif | HOM-1 |\n"
                          "| EX-003 | EX | Droits | SHALL limiter les droits (SI-002) | BA-001 | Must | securite | actif | HOM-1 |\n")
        self.write(".a-valider/HOM-1/rapport-revue.yaml", "type: rapport-verification\n")
        code, report, _ = self.run_cmd("verifier", "--rapport-revue", ".a-valider/HOM-1/rapport-revue.yaml")
        self.assertEqual((code, report["sans_exigence"]), (0, []))
        self.assertEqual(report["couverts"], {"SI-001": ["EX-002"], "SI-002": ["EX-003"]})
        self.assertFalse(report["revue_non_rendue"])

    def test_exigence_retiree_ne_couvre_pas(self):
        self.set_registre("| EX-002 | EX | Confidentialité | SHALL chiffrer (SI-001) | BA-001 | Must | securite | retiré | HOM-1 |\n")
        self.assertEqual(self.run_cmd("verifier")[1]["sans_exigence"], ["SI-001", "SI-002"])

    def test_exigence_hors_domaine_securite_ne_couvre_pas(self):
        self.set_registre("| EX-002 | EX | X | SHALL (SI-001) | BA-001 | Must | solution | actif | HOM-1 |\n")
        self.assertEqual(self.run_cmd("verifier")[1]["sans_exigence"], ["SI-001", "SI-002"])

    def test_identifiant_voisin_ne_couvre_pas(self):
        self.set_registre("| EX-002 | EX | X | SHALL (SI-0011) | BA-001 | Must | securite | actif | HOM-1 |\n")
        self.assertEqual(self.run_cmd("verifier")[1]["sans_exigence"], ["SI-001", "SI-002"])

    def test_impact_ecarte_par_l_humain(self):
        code, report, _ = self.run_cmd("ecarter", "--si", "SI-001", "--reference", "COM-77")
        self.assertEqual((code, report["ecarte"]), (0, "SI-001"))
        self.assertEqual(self.run_cmd("verifier")[1]["sans_exigence"], ["SI-002"])
        self.assertEqual(self.output()["impacts"][0]["ecarte"], {"reference": "COM-77"})

    def test_ecarter_exige_une_reference_et_un_impact_connu(self):
        self.assertEqual(self.run_cmd("ecarter", "--si", "SI-001", "--reference", "x")[0], 2)
        self.assertEqual(self.run_cmd("ecarter", "--si", "SI-099", "--reference", "COM-77")[0], 2)

    def test_impact_supplante_ignore(self):
        self.scenario({}, code=3, etat="indisponible")
        self.launch()
        self.scenario({"stride": artefact("stride"), "owasp-top10": artefact("owasp-top10")})
        self.launch()
        self.assertEqual(self.run_cmd("verifier")[1]["sans_exigence"], ["SI-001", "SI-002"])

    def test_fichier_ou_registre_absent(self):
        self.assertEqual(self.run_cmd("verifier", issue="HOM-9")[0], 2)
        (self.projet / "documentation/03-besoins_affaires_exigences.md").unlink()
        self.assertEqual(self.run_cmd("verifier")[0], 2)


class InputTests(Base):
    def test_demande_hors_projet(self):
        outside = self.root / "dehors.txt"
        outside.write_text("x", encoding="utf-8")
        self.assertEqual(self.run_cmd("lancer", "--demande", str(outside), "--laya-dir", str(self.skill))[0], 2)

    def test_demande_lien_symbolique(self):
        target = self.root / "secret.txt"
        target.write_text("x", encoding="utf-8")
        (self.projet / "lien.txt").symlink_to(target)
        self.assertEqual(self.run_cmd("lancer", "--demande", "lien.txt", "--laya-dir", str(self.skill))[0], 2)

    def test_remontee_refusee(self):
        self.assertEqual(self.run_cmd("lancer", "--demande", "../demande.txt", "--laya-dir", str(self.skill))[0], 2)

    def test_demande_vide_ou_absente(self):
        self.write(".a-valider/HOM-1/vide.txt", "  \n")
        self.assertEqual(self.run_cmd("lancer", "--demande", ".a-valider/HOM-1/vide.txt", "--laya-dir", str(self.skill))[0], 2)
        self.assertEqual(self.run_cmd("lancer", "--demande", "absente.txt", "--laya-dir", str(self.skill))[0], 2)

    def test_demande_trop_grosse(self):
        with mock.patch.object(si, "MAX_BYTES", 10):
            self.assertEqual(self.launch()[0], 2)

    def test_issue_refusee(self):
        for issue in ("../x", "a/b", ""):
            self.assertEqual(self.launch(issue=issue)[0], 2, issue)

    def test_sortie_refusee_si_a_valider_est_un_lien(self):
        (self.projet / ".a-valider" / "HOM-1" / "demande.txt").rename(self.projet / "demande.txt")
        (self.projet / ".a-valider" / "HOM-1").rmdir()
        (self.projet / ".a-valider").rmdir()
        elsewhere = self.root / "ailleurs"
        elsewhere.mkdir()
        (self.projet / ".a-valider").symlink_to(elsewhere)
        code, _, _ = self.run_cmd("lancer", "--demande", "demande.txt", "--laya-dir", str(self.skill))
        self.assertEqual(code, 2)
        self.assertEqual(list(elsewhere.iterdir()), [])

    def test_entrees_inconnues(self):
        self.assertEqual(self.launch("--entrees", "EX-099")[0], 2)

    def test_registre_absent_avec_entrees(self):
        (self.projet / "documentation/03-besoins_affaires_exigences.md").unlink()
        self.assertEqual(self.launch("--entrees", "EX-001")[0], 2)

    def test_limite_hors_bornes(self):
        self.assertEqual(self.launch("--limite", "10")[0], 2)

    def test_entree_invalide_n_ecrit_rien(self):
        self.launch("--entrees", "EX-099")
        self.assertFalse((self.projet / ".a-valider" / "HOM-1" / si.OUTPUT_NAME).exists())
        self.assertEqual(self.calls(), [])


class ExtractTests(Base):
    def test_sources_lues_une_fois_un_seul_extrait(self):
        self.write("documentation/06-vues.md", MERMAID)
        self.launch("--entrees", "EX-001", "--diagramme", "documentation/06-vues.md", "--risques-documentes")
        docs = {c["doc"] for c in self.calls() if c["cmd"] == "measure"}
        self.assertEqual(len(docs), 1)
        doc = docs.pop()
        positions = [doc.index(f"## {name}") for name in ("Demande", "Registre", "Classification des données", "Diagrammes")]
        self.assertEqual(positions, sorted(positions))
        self.assertIn("EX-001", doc)
        self.assertFalse(any(c["pages"] for c in self.calls() if c["cmd"] == "measure"))

    def test_sortie_sans_extrait(self):
        self.launch()
        text = (self.projet / ".a-valider" / "HOM-1" / si.OUTPUT_NAME).read_text(encoding="utf-8")
        self.assertNotIn(DEMANDE, text)
        self.assertNotIn("commandes", text)
        self.assertEqual({s["nom"] for s in self.output()["sources"]}, {"Demande", "Classification des données"})
        self.assertTrue(all(set(s) == {"nom", "empreinte", "caracteres", "tronquee"} for s in self.output()["sources"]))

    def test_demande_et_registre_toujours_lus_en_entier(self):
        self.write(".a-valider/HOM-1/demande.txt", "x" * 5000)
        self.launch("--limite", "1000", "--entrees", "EX-001")
        sources = {s["nom"]: s for s in self.output()["sources"]}
        self.assertFalse(sources["Demande"]["tronquee"])
        self.assertFalse(sources["Registre"]["tronquee"])
        doc = next(c["doc"] for c in self.calls() if c["cmd"] == "measure")
        self.assertIn("x" * 5000, doc)

    def test_source_tronquee_devient_un_doute(self):
        self.write(".a-valider/HOM-1/demande.txt", "x" * 5000)
        _, trace, _ = self.launch("--limite", "1000")
        self.assertTrue(any("tronquée" in w for w in trace["avertissements"]))
        self.assertTrue(next(s for s in self.output()["sources"] if s["nom"] == "Classification des données")["tronquee"])
        impact = self.impacts()[si.TRUNCATION]
        self.assertEqual(impact["statut"], si.TO_CONFIRM)
        self.assertTrue(impact["motif"].startswith("source_tronquee:"))
        self.assertTrue(self.output()["revue"]["ciblee_requise"])

    def test_source_relue_en_entier_supplante_le_doute(self):
        self.write(".a-valider/HOM-1/demande.txt", "x" * 5000)
        self.launch("--limite", "1000")
        self.write(".a-valider/HOM-1/demande.txt", DEMANDE)
        self.launch()
        self.assertTrue(self.impacts()[si.TRUNCATION]["supplante"])
        self.assertFalse(self.output()["revue"]["ciblee_requise"])

    def test_demande_et_registre_trop_gros(self):
        self.write(".a-valider/HOM-1/demande.txt", "x" * (si.MAX_LIMIT + 1))
        self.assertEqual(self.launch()[0], 2)

    def test_partage_du_budget(self):
        self.assertEqual(si.share_out([100, 5000, 5000], 3000), [100, 1450, 1450])
        self.assertEqual(si.share_out([10, 20], 1000), [10, 20])

    def test_journal_une_ligne_par_pack(self):
        self.launch("--risques-documentes")
        journal = [c for c in self.calls() if c["cmd"] == "journal"]
        self.assertEqual(len(journal), 4)
        self.assertEqual(journal[0]["args"][journal[0]["args"].index("--decision") + 1], "securite-stride")
        self.assertEqual(journal[0]["args"][journal[0]["args"].index("--task") + 1], "HOM-1")
        self.assertEqual(journal[0]["args"][journal[0]["args"].index("--stack") + 1], "odc")

    def test_journal_en_echec_ne_bloque_pas(self):
        self.scenario({}, journal=1)
        code, trace, _ = self.launch()
        self.assertEqual(code, 0)
        self.assertEqual(trace["packs"]["stride"]["journal"], "code 1")


class RevueTests(Base):
    """Impact critique, bloc `revue` et parcours avant la conception (ADR sur les revues fondées sur l'impact critique)."""

    def revue(self) -> dict:
        return self.output()["revue"]

    def test_critique_par_categorie(self):
        for value, pack in (("STRIDE-S", "stride"), ("STRIDE-T", "stride"), ("STRIDE-E", "stride"), ("OWASP-A01", "owasp-top10"),
                            ("OWASP-A02", "owasp-top10"), ("OWASP-A03", "owasp-top10"), ("OWASP-A07", "owasp-top10"),
                            ("OWASP-A08", "owasp-top10"), ("OWASP-A10", "owasp-top10")):
            self.scenario({pack: artefact(pack, yes=(value,))})
            self.launch(issue="HOM-1")
            self.assertTrue(self.impacts()[value]["critique"], value)
            (self.projet / ".a-valider" / "HOM-1" / si.OUTPUT_NAME).unlink()

    def test_non_critique_sans_decision_sans_revue(self):
        for value, pack in (("STRIDE-R", "stride"), ("STRIDE-D", "stride"), ("STRIDE-I", "stride"), ("OWASP-A05", "owasp-top10"),
                            ("OWASP-A09", "owasp-top10")):
            self.scenario({pack: artefact(pack, yes=(value,))})
            self.launch()
            self.assertFalse(self.impacts()[value]["critique"], value)
            self.assertEqual(self.revue(), {"ciblee_requise": False, "adr_complete": False, "sans_adr": False, "motifs": []}, value)
            (self.projet / ".a-valider" / "HOM-1" / si.OUTPUT_NAME).unlink()

    def test_impact_critique_declenche_les_deux_revues(self):
        self.scenario({"stride": artefact("stride", yes=("STRIDE-E",))})
        self.launch()
        self.assertEqual(self.revue(), {"ciblee_requise": True, "adr_complete": True, "sans_adr": False, "motifs": ["critique:SI-001"]})

    def test_aucun_impact_aucune_revue(self):
        self.launch()
        self.assertEqual(self.output()["impacts"], [])
        self.assertFalse(self.revue()["ciblee_requise"])

    def test_doute_abstention_declenche_les_deux_revues(self):
        self.scenario({"stride": artefact("stride", doubts=("STRIDE-R",))})
        self.launch()
        self.assertEqual(self.revue()["motifs"], ["doute:SI-001"])
        self.assertTrue(self.revue()["adr_complete"])

    def test_service_indisponible_est_un_doute(self):
        self.scenario({}, code=3, etat="indisponible")
        self.launch()
        self.assertTrue(self.revue()["ciblee_requise"] and self.revue()["adr_complete"])

    def test_norme_detectee_est_critique(self):
        self.scenario({"gdpr": artefact("gdpr", yes=(list(contract("gdpr")["regle"]["valeurs"].values())[0],))})
        self.launch("--norme", "gdpr=COM-1")
        self.assertTrue(self.output()["impacts"][0]["critique"])

    def test_sans_adr_tout_impact_exige_la_revue_ciblee_seulement(self):
        self.scenario({"stride": artefact("stride", yes=("STRIDE-R",))})
        self.launch("--sans-adr")
        self.assertEqual(self.revue(), {"ciblee_requise": True, "adr_complete": False, "sans_adr": True, "motifs": ["sans_adr_avec_impact"]})

    def test_sans_adr_se_conserve_a_la_relance(self):
        self.scenario({"stride": artefact("stride", yes=("STRIDE-R",))})
        self.launch("--sans-adr")
        self.launch()
        self.assertTrue(self.revue()["sans_adr"])

    def test_critique_ne_redescend_pas_a_la_relance(self):
        self.scenario({"stride": artefact("stride", yes=("STRIDE-E",))})
        self.launch()
        self.scenario({})
        self.launch()
        self.assertTrue(self.revue()["ciblee_requise"])

    def test_impact_ecarte_met_a_jour_le_bloc(self):
        self.scenario({"stride": artefact("stride", yes=("STRIDE-E",))})
        self.launch()
        self.run_cmd("ecarter", "--si", "SI-001", "--reference", "COM-77")
        self.assertFalse(self.revue()["ciblee_requise"])
        self.assertEqual(self.run_cmd("revue")[1]["motif_defaut"], None)

    # --- avant la conception ---------------------------------------------------------------------------------

    def test_avant_conception_classification_et_diagrammes_a_relancer(self):
        (self.projet / "documentation/10-cycle_vie_donnees.md").unlink()
        self.launch("--avant-conception")
        self.assertEqual(self.output()["a_relancer"], [{"entree": "classification_des_donnees"}, {"entree": "diagrammes"}])
        self.assertNotIn("STRIDE-I", self.impacts())
        self.assertFalse(self.revue()["ciblee_requise"])

    def test_sans_option_classification_absente_reste_a_confirmer(self):
        (self.projet / "documentation/10-cycle_vie_donnees.md").unlink()
        self.launch()
        self.assertEqual(self.impacts()["STRIDE-I"]["statut"], si.TO_CONFIRM)
        self.assertEqual(self.output()["a_relancer"], [])

    def test_verifier_en_echec_tant_que_a_relancer_ouvert(self):
        self.launch("--avant-conception")
        code, report, _ = self.run_cmd("verifier")
        self.assertEqual(code, 1)
        self.assertEqual(report["a_relancer"], ["diagrammes"])
        self.launch()
        self.assertEqual(self.run_cmd("verifier")[1]["a_relancer"], [])

    def test_relance_sans_diagramme_devient_a_confirmer(self):
        self.launch("--avant-conception")
        self.launch()
        impacts = self.impacts()
        self.assertEqual((impacts["STRIDE-S"]["statut"], impacts["STRIDE-S"]["motif"]), (si.TO_CONFIRM, "entree_absente:diagrammes"))
        self.assertTrue(self.revue()["adr_complete"])

    def test_relance_avec_diagramme_interne_sans_impact_ajoute(self):
        self.launch("--avant-conception")
        self.launch("--diagramme", "documentation/06-vues.md")
        self.assertNotIn("STRIDE-S", self.impacts())
        self.assertFalse(self.revue()["ciblee_requise"])

    def test_avant_conception_detection_sur_la_demande_et_le_brouillon(self):
        self.write(".a-valider/HOM-1/demande.txt", "Collecter des données personnelles et appeler une API externe avec un jeton.")
        self.write(".a-valider/HOM-1/brouillon.md", "Paiement par carte de crédit.")
        self.launch("--avant-conception", "--brouillon", ".a-valider/HOM-1/brouillon.md")
        impacts = self.impacts()
        for cat in ("STRIDE-I", "STRIDE-S", "STRIDE-T", "PAIEMENT", "SECRETS"):
            self.assertEqual((impacts[cat]["mode"], impacts[cat]["statut"], impacts[cat]["critique"]), ("regle", si.DETECTED, True), cat)
        self.assertTrue(self.revue()["ciblee_requise"])
        self.assertIn("Brouillon", {s["nom"] for s in self.output()["sources"]})

    def test_sans_option_pas_de_detection_textuelle(self):
        self.write(".a-valider/HOM-1/demande.txt", "Collecter des données personnelles par carte de crédit.")
        self.launch()
        self.assertEqual(self.output()["impacts"], [])

    def test_brouillon_hors_projet_refuse(self):
        self.assertEqual(self.launch("--avant-conception", "--brouillon", "../x.md")[0], 2)

    # --- `revue` et `verifier` : échec fermé -------------------------------------------------------------------

    def test_revue_fichier_absent_requise_par_defaut(self):
        code, report, _ = self.run_cmd("revue", issue="HOM-9")
        self.assertEqual(code, 0)
        self.assertEqual((report["ciblee_requise"], report["adr_complete"], report["motif_defaut"]), (True, True, "fichier_absent"))

    def test_revue_bloc_modifie_a_la_main(self):
        self.scenario({"stride": artefact("stride", yes=("STRIDE-E",))})
        self.launch()
        path = self.projet / ".a-valider" / "HOM-1" / si.OUTPUT_NAME
        data = json.loads(path.read_text(encoding="utf-8"))
        data["revue"] = {"ciblee_requise": False, "adr_complete": False, "sans_adr": False, "motifs": []}
        path.write_text(json.dumps(data), encoding="utf-8")
        report = self.run_cmd("revue")[1]
        self.assertEqual((report["ciblee_requise"], report["adr_complete"], report["motif_defaut"]), (True, True, "bloc_incoherent"))

    def test_revue_critique_modifie_a_la_main(self):
        self.scenario({"stride": artefact("stride", yes=("STRIDE-E",))})
        self.launch()
        path = self.projet / ".a-valider" / "HOM-1" / si.OUTPUT_NAME
        data = json.loads(path.read_text(encoding="utf-8"))
        data["impacts"][0]["critique"] = False
        path.write_text(json.dumps(data), encoding="utf-8")
        self.assertEqual(self.run_cmd("revue")[1]["motif_defaut"], "bloc_incoherent")

    def test_revue_coherente_rendue_telle_quelle(self):
        self.launch()
        report = self.run_cmd("revue")[1]
        self.assertEqual((report["ciblee_requise"], report["motif_defaut"]), (False, None))

    def test_verifier_revue_requise_sans_rapport(self):
        self.scenario({"stride": artefact("stride", yes=("STRIDE-E",))})
        self.launch()
        self.write("documentation/03-besoins_affaires_exigences.md",
                   REGISTRE + "| EX-002 | EX | Droits | SHALL limiter (SI-001) | BA-001 | Must | securite | actif | HOM-1 |\n")
        code, report, _ = self.run_cmd("verifier")
        self.assertEqual((code, report["revue_non_rendue"], report["sans_exigence"]), (1, True, []))
        self.write(".a-valider/HOM-1/rapport.yaml", "type: rapport-verification\n")
        self.assertEqual(self.run_cmd("verifier", "--rapport-revue", ".a-valider/HOM-1/rapport.yaml")[0], 0)

    def test_verifier_sans_revue_requise_sans_rapport(self):
        self.launch()
        self.assertEqual(self.run_cmd("verifier")[0], 0)

    def test_verifier_bloc_incoherent(self):
        self.launch()
        path = self.projet / ".a-valider" / "HOM-1" / si.OUTPUT_NAME
        data = json.loads(path.read_text(encoding="utf-8"))
        data["revue"]["adr_complete"] = True
        path.write_text(json.dumps(data), encoding="utf-8")
        code, report, _ = self.run_cmd("verifier")
        self.assertEqual((code, report["revue_incoherente"]), (1, "bloc_incoherent"))

    def test_rapport_revue_hors_projet_refuse(self):
        self.launch()
        self.assertEqual(self.run_cmd("verifier", "--rapport-revue", "../x.yaml")[0], 2)


class GateTests(Base):
    def test_impacts_securite_sonde_par_fichier_a_la_frontiere(self):
        _, report = sensor.run_gate("inception-construction", self.projet, set(), "t")
        self.assertRegex(report, r"impacts_securite[^\n]*absent du projet")
        self.launch()
        _, report = sensor.run_gate("inception-construction", self.projet, set(), "t")
        self.assertNotRegex(report, r"impacts_securite[^\n]*absent du projet")


class RealEngineTests(Base):
    """Vrais `laya_measure.py` et `laya_journal.py` de la skill, faux serveur HTTP local : la ligne de commande est respectée."""

    def serve(self, scores: dict[str, float], confidence: float = 0.95) -> None:
        class Handler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:
                body = json.loads(self.rfile.read(int(self.headers["content-length"])))
                answers = {q: {"type": "noul", "noul": scores.get(q, 0.05), "answer_confidence": confidence} for q in body["questions"]}
                self.send_response(200)
                self.end_headers()
                self.wfile.write(json.dumps({"answers": answers, "usage": {}}).encode())

            def log_message(self, *args: object) -> None:
                pass

        server = HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        for name in ("laya_measure.py", "laya_call.py", "laya_rules.py", "laya_extract.py", "laya_journal.py", "laya_private.py"):
            (self.skill / name).unlink(missing_ok=True)
            (self.skill / name).symlink_to(REAL_SKILL / name)
        env = {"LAYA_BASE_URL": f"http://127.0.0.1:{server.server_port}", "LAYA_DATA_DIR": str(self.root / "prive")}
        patcher = mock.patch.dict(os.environ, env)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_passage_complet_avec_le_moteur_de_la_skill(self):
        self.write(".a-valider/HOM-1/demande.txt", "Portail avec authentification (login, jeton de session), accès par rôle et API publique.")
        self.serve({"usurpation_identite": 0.95, "authentification": 0.95, "controle_acces": 0.9})
        code, trace, _ = self.launch()
        self.assertEqual(code, 0)
        impacts = self.impacts()
        self.assertEqual(sorted(impacts), ["OWASP-A01", "OWASP-A07", "STRIDE-S"])
        self.assertTrue(all(i["statut"] == si.DETECTED and i["mode"] == "laya" for i in impacts.values()))
        self.assertEqual(trace["packs"]["stride"]["journal"], "ok")
        self.assertEqual(len((self.root / "prive" / "journal.jsonl").read_text().splitlines()), 2)

    def test_garde_de_preuve_owasp(self):
        self.write(".a-valider/HOM-1/demande.txt", "Une page statique sans rien de particulier.")
        self.serve({"ssrf": 0.99, "usurpation_identite": 0.99})
        self.launch()
        self.assertEqual(sorted(self.impacts()), ["STRIDE-S"])  # `ssrf` : aucun terme de preuve dans l'extrait, « non »

    def test_doute_de_confiance_orienté_rappel(self):
        self.write(".a-valider/HOM-1/demande.txt", "Portail avec authentification.")
        self.serve({"usurpation_identite": 0.95}, confidence=0.85)  # sous min_confidence 0,9 : doute, jamais ignoré
        self.launch()
        impacts = self.impacts()
        self.assertEqual(impacts["STRIDE-S"]["statut"], si.TO_CONFIRM)
        self.assertEqual(len([i for i in impacts.values() if i["pack"] == "stride"]), 6)
        self.assertTrue(all(i["motif"].startswith("abstention_laya:") for i in impacts.values()))


if __name__ == "__main__":
    unittest.main()
