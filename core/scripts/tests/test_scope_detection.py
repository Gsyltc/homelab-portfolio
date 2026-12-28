"""Tests de `scope_detection.py` : `python3 -m unittest discover -s core/scripts/tests`.

La skill `laya` est remplacée par de faux scripts (même ligne de commande). Aucun réseau, aucun vrai service.
"""

from __future__ import annotations

import io
import json
import os
import re
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent
REPO = SCRIPTS.parents[1]
REAL_SKILL = REPO / "plugins" / "general-purpose-assistant" / "skills" / "laya" / "scripts"
ADR = next((REPO / "decisions").glob("0140-*.md"))
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(REAL_SKILL))
sys.path.insert(0, str(HERE))

import laya_rules  # noqa: E402
import scope_detection as sd  # noqa: E402
from test_security_impact import STUB_ENSURE, STUB_JOURNAL, STUB_MEASURE  # noqa: E402

CONTRACT = json.loads(sd.CONTRACT.read_text(encoding="utf-8"))
SCHEMA = json.loads(sd.SCHEMA.read_text(encoding="utf-8"))["scope_schema"]
KEY = {v: k for k, v in CONTRACT["regle"]["valeurs"].items()}
DEMANDE = "Ajouter un export des commandes dans l'écran existant.\n"


def artefact(yes: list[str], doubts: tuple[str, ...] = (), route: str | None = None) -> dict:
    return {"decision": {"scopes": list(yes), "doutes": [KEY[d] for d in doubts],
                         "route": route or ("review" if doubts else "auto"), "motif": "x"}, "preuve": {"reponses": {}}}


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
        self.demande(DEMANDE)
        self.scenario(artefact([]))

    def demande(self, text: str) -> None:
        path = self.projet / ".a-valider" / "HOM-1" / "intention.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def scenario(self, result: dict | str, code: int = 0, etat: str = "deja_demarre") -> None:
        data = {"ensure": {"code": code, "etat": etat}, "artefacts": {"detection-scope": result}, "journal": 0}
        (self.skill / "scenario.json").write_text(json.dumps(data), encoding="utf-8")

    def cmd(self, *argv: str, issue: str = "HOM-1") -> tuple[int, dict, str]:
        full = [argv[0], "--projet", str(self.projet), "--issue", issue, *argv[1:]]
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = sd.main(full)
        return code, (json.loads(out.getvalue()) if out.getvalue() else {}), err.getvalue()

    def evaluer(self, *extra: str, laya: bool = True) -> tuple[int, dict, str]:
        argv = ["evaluer", "--demande", ".a-valider/HOM-1/intention.md", "--delai", "5"]
        if laya:
            argv += ["--laya-dir", str(self.skill)]
        return self.cmd(*argv, *extra)

    def proposed(self, *extra: str, laya: bool = True) -> tuple[str, str, bool]:
        code, report, err = self.evaluer(*extra, laya=laya)
        self.assertEqual(code, 0, err)
        return report["scope_propose"], report["motif"], report["a_confirmer"]

    @property
    def out_path(self) -> Path:
        return self.projet / ".a-valider" / "HOM-1" / sd.OUTPUT_NAME

    def output(self) -> dict:
        return json.loads(self.out_path.read_text(encoding="utf-8"))


class ContractTests(unittest.TestCase):
    def test_contrat_valide_pour_la_skill(self):
        self.assertEqual(laya_rules.check_rule(CONTRACT)["type"], "tous_les_oui")
        self.assertEqual((CONTRACT["id"], CONTRACT["model"], CONTRACT["min_confidence"]), ("detection-scope", "multilingual", 0.9))
        self.assertEqual(set(CONTRACT["intitules"]), set(CONTRACT["questions"]))

    def test_une_question_par_scope_hors_defaut(self):
        expected = [s for s in SCHEMA["priority"] if s != SCHEMA["default"]]
        self.assertEqual(list(CONTRACT["regle"]["valeurs"].values()), expected)
        for name in SCHEMA["priority"]:
            self.assertTrue((sd.SCOPES_DIR / f"{name}.md").is_file(), name)

    def test_questions_sans_garde_de_preuve(self):
        for name, question in CONTRACT["questions"].items():
            self.assertNotIn("preuve", question, name)
            self.assertEqual(question["type"], "noul", name)
            self.assertTrue(question["instructions"].startswith("La demande ") and question["instructions"].endswith("?"), name)

    def test_correspondance_avec_l_adr(self):
        rows = dict(re.findall(r"^   \| `([\w-]+)` \| (.+?) \|$", ADR.read_text(encoding="utf-8"), re.M))
        self.assertEqual(list(rows), list(CONTRACT["regle"]["valeurs"].values()))
        for scope, text in rows.items():
            self.assertEqual(CONTRACT["questions"][KEY[scope]]["instructions"], text, scope)

    def test_modele_lu_dans_les_donnees(self):
        model = sd.load_model()
        self.assertEqual(model["priority"], SCHEMA["priority"])
        self.assertLess(sd.rank(model, "express"), sd.rank(model, "standard"))
        self.assertLess(sd.rank(model, "poc"), sd.rank(model, "express"))
        self.assertEqual(sd.rank(model, "security-patch"), sd.rank(model, "infra"))
        self.assertGreater(sd.rank(model, "enterprise"), sd.rank(model, "security-patch"))


class RuleTests(Base):
    def test_aucun_oui_donne_standard(self):
        self.assertEqual(self.proposed(), ("standard", "aucun_scope_detecte", False))

    def test_priorite_entre_plusieurs_oui(self):
        self.scenario(artefact(["feature", "security-patch"]))
        code, report, _ = self.evaluer()
        self.assertEqual((report["scope_propose"], report["candidats"], report["a_confirmer"]), ("security-patch", ["feature"], False))
        self.assertEqual(report["axes"]["verification"], "renforcé")
        self.assertNotIn(DEMANDE.strip(), json.dumps(self.output(), ensure_ascii=False))

    def test_doute_plus_prioritaire_monte(self):
        self.scenario(artefact(["feature"], doubts=("security-patch",)))
        self.assertEqual(self.proposed(), ("security-patch", "doute:security-patch", True))

    def test_doute_moins_controle_seulement_liste(self):
        self.scenario(artefact(["infra"], doubts=("express",)))
        code, report, _ = self.evaluer()
        self.assertEqual((report["scope_propose"], report["a_confirmer"], report["doutes"]), ("infra", False, ["express"]))

    def test_mot_cle_seul_donne_un_doute(self):
        self.demande("Correction rapide d'une faille de sécurité dans le portail.\n")
        self.scenario(artefact(["express"]))
        code, report, _ = self.evaluer()
        self.assertEqual((report["scope_propose"], report["motif"], report["a_confirmer"]), ("security-patch", "doute:security-patch", True))
        self.assertIn("security-patch", report["mots_cles"])
        self.assertEqual(report["oui"], ["express"])

    def test_mot_cle_sans_accent_ni_casse(self):
        self.demande("DURCISSEMENT du bastion\n")
        self.assertEqual(self.proposed()[0], "security-patch")

    def test_mot_cle_mot_entier(self):
        self.demande("Le patchwork d'écrans reste inchangé.\n")
        self.assertEqual(self.proposed()[0], "standard")

    def test_express_sur_oui_sur(self):
        self.scenario(artefact(["express"]))
        self.assertEqual(self.proposed(), ("express", "scope:express", False))

    def test_express_avec_doute_donne_standard(self):
        self.scenario(artefact(["express"], doubts=("poc",)))
        self.assertEqual(self.proposed(), ("standard", "allegement_incertain:express", True))

    def test_poc_source_tronquee_donne_standard(self):
        result = sd.decide(sd.load_model(), artefact(["poc"]), "", True, [])
        self.assertEqual((result["scope_propose"], result["motif"], result["a_confirmer"]), ("standard", "allegement_incertain:poc", True))

    def test_demande_trop_longue_refusee(self):
        self.demande("x" * 40_001)
        self.assertEqual(self.evaluer()[0], 2)
        self.assertFalse(self.out_path.exists())

    def test_route_review_sans_doute(self):
        self.scenario(artefact(["express"], route="review"))
        scope, motif, confirm = self.proposed()
        self.assertEqual((scope, confirm), ("standard", True))
        self.assertTrue(motif.startswith("non_evalue:route_"))


class DegradedTests(Base):
    def test_service_indisponible_mots_cles(self):
        self.demande("Migration réseau vers Azure.\n")
        self.scenario(artefact([]), code=1, etat="injoignable")
        code, report, _ = self.evaluer()
        self.assertEqual((report["scope_propose"], report["motif"], report["evalue"], report["a_confirmer"]),
                         ("infra", "non_evalue:service_indisponible", False, True))

    def test_non_evalue_jamais_leger(self):
        self.demande("Petit changement trivial, prototype jetable.\n")
        self.assertEqual(self.proposed(laya=False), ("standard", "non_evalue:service_indisponible", True))

    def test_echec_ferme(self):
        self.scenario("echec")
        self.assertEqual(self.proposed(), ("standard", "non_evalue:echec_canal_laya", True))

    def test_demande_vide(self):
        self.demande("  \n")
        self.assertEqual(self.proposed(), ("standard", "non_evalue:sources_absentes", True))


class MonotonyTests(Base):
    def test_relance_ne_descend_jamais(self):
        self.scenario(artefact(["security-patch"]))
        self.evaluer()
        self.scenario(artefact(["express"]))
        self.assertEqual(self.proposed()[0], "security-patch")
        self.scenario(artefact(["infra"]))
        self.assertEqual(self.proposed()[0], "security-patch", "contrôle égal : le plus prioritaire reste")
        self.scenario(artefact(["enterprise"]))
        self.assertEqual(self.proposed()[0], "enterprise")

    def test_relance_ne_change_pas_le_scope_retenu(self):
        self.scenario(artefact(["feature"]))
        self.evaluer()
        self.cmd("retenir", "--scope", "feature", "--reference", "c-1")
        self.scenario(artefact(["security-patch"]))
        code, report, _ = self.evaluer()
        self.assertEqual((report["scope"], report["scope_retenu"], report["scope_propose"], report["sous_plancher"]),
                         ("feature", "feature", "security-patch", True))
        self.assertTrue(report["avertissements"])


class RetainTests(Base):
    def test_retenir_accepter(self):
        self.scenario(artefact(["feature"]))
        self.evaluer()
        code, report, _ = self.cmd("retenir", "--scope", "feature", "--reference", "01a2b602-808c")
        self.assertEqual((code, report["scope"], report["retenu"], report["sous_plancher"]), (0, "feature", True, False))
        self.assertEqual(self.output()["historique"][-1]["reference"], "01a2b602-808c")

    def test_retenir_plus_leger_sous_plancher(self):
        self.scenario(artefact(["express"], doubts=("poc",)))
        self.evaluer()
        code, report, _ = self.cmd("retenir", "--scope", "express", "--reference", "c-2")
        self.assertEqual((code, report["scope"], report["sous_plancher"]), (0, "express", True))

    def test_quitter_un_scope_garde_sous_plancher(self):
        self.scenario(artefact(["security-patch"]))
        self.evaluer()
        _, report, _ = self.cmd("retenir", "--scope", "infra", "--reference", "c-3")
        self.assertTrue(report["sous_plancher"])

    def test_monter_n_est_pas_sous_plancher(self):
        self.evaluer()
        _, report, _ = self.cmd("retenir", "--scope", "enterprise", "--reference", "c-4")
        self.assertFalse(report["sous_plancher"])
        _, report, _ = self.cmd("retenir", "--scope", "standard", "--reference", "c-5")
        self.assertTrue(report["sous_plancher"], "redescendre sous le scope déjà retenu")

    def test_reference_invalide(self):
        self.evaluer()
        for ref in ("", "a b", "x", "../../etc"):
            self.assertEqual(self.cmd("retenir", "--scope", "standard", "--reference", ref)[0], 2, ref)
        self.assertIsNone(self.output()["scope_retenu"])

    def test_scope_inconnu_ou_fichier_absent(self):
        self.assertEqual(self.cmd("retenir", "--scope", "standard", "--reference", "c-1")[0], 2)
        self.evaluer()
        self.assertEqual(self.cmd("retenir", "--scope", "bugfix", "--reference", "c-1")[0], 2)

    def test_entrees_humaines_jamais_evincees(self):
        self.evaluer()
        self.cmd("retenir", "--scope", "standard", "--reference", "c-1")
        data = self.output()
        data["historique"] += [{"action": "evaluer"}] * (sd.MAX_HISTORY + 5)
        sd.write_output(self.out_path, data)
        self.evaluer()
        history = self.output()["historique"]
        self.assertLessEqual(len(history), sd.MAX_HISTORY)
        self.assertIn("retenir", [h["action"] for h in history])


class AdjustTests(Base):
    def ajuster(self, axe: str, value: str, point: str = "confirmation", *extra: str) -> tuple[int, dict, str]:
        return self.cmd("ajuster", f"--{axe}", value, "--point", point, "--motif", "demande de l'humain", *extra)

    def test_relever_depth_et_verification(self):
        self.scenario(artefact(["express"]))
        self.evaluer()
        code, report, _ = self.ajuster("depth", "standard", "invocation")
        self.assertEqual((code, report["axes_en_vigueur"]["depth"], report["axes_releves"]["depth"]), (0, "standard", "standard"))
        self.assertEqual(report["axes_en_vigueur"]["review_cap"], "advisory", "relever la Depth ne change pas le plafond")
        self.assertTrue(report["avertissements"])
        code, report, _ = self.ajuster("verification", "renforcé", "gate", "--reference", "c-9")
        self.assertEqual((code, report["axes_en_vigueur"]["verification"], report["axes_en_vigueur"]["review_cap"]),
                         (0, "renforcé", None))
        last = self.output()["historique"][-1]
        self.assertEqual((last["action"], last["point"], last["axe"], last["avant"], last["apres"], last["reference"]),
                         ("ajuster", "gate", "verification", "standard", "renforcé", "c-9"))

    def test_poc_verification_relevee_recalcule_le_plafond(self):
        self.scenario(artefact(["poc"]))
        self.evaluer()
        _, report, _ = self.ajuster("verification", "standard")
        self.assertEqual((report["axes_en_vigueur"]["verification"], report["axes_en_vigueur"]["review_cap"]),
                         ("standard", SCHEMA["review_cap_by_verification"]["standard"]))

    def test_egal_ou_plus_bas_refuse(self):
        self.scenario(artefact(["infra"]))
        self.evaluer()
        before = self.out_path.read_bytes()
        for axe, value in (("verification", "renforcé"), ("verification", "advisory"), ("depth", "standard"),
                           ("depth", "minimal")):
            code, _, err = self.ajuster(axe, value)
            self.assertEqual(code, 2, (axe, value))
            self.assertIn("retenir", err)
        self.assertEqual(self.out_path.read_bytes(), before, "rien d'écrit")

    def test_entrees_invalides(self):
        self.evaluer()
        self.assertEqual(self.ajuster("depth", "maximal")[0], 2)
        self.assertEqual(self.cmd("ajuster", "--depth", "comprehensive", "--point", "gate", "--motif", " ")[0], 2)
        self.assertEqual(self.cmd("ajuster", "--depth", "comprehensive", "--point", "gate", "--motif", "a\nb")[0], 2)
        self.assertEqual(self.ajuster("depth", "comprehensive", "gate", "--reference", "a b")[0], 2)
        with redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                sd.main(["ajuster", "--projet", str(self.projet), "--depth", "standard", "--verification", "renforcé",
                         "--point", "gate", "--motif", "x"])
            with self.assertRaises(SystemExit):
                sd.main(["ajuster", "--projet", str(self.projet), "--depth", "standard", "--point", "autre", "--motif", "x"])
        self.assertEqual(self.output()["axes_releves"], {"depth": None, "verification": None})

    def test_fichier_absent_ou_modifie(self):
        self.assertEqual(self.ajuster("depth", "comprehensive")[0], 2)
        self.evaluer()
        data = self.output()
        data["axes_releves"] = {"depth": "comprehensive", "verification": None}
        self.out_path.write_text(json.dumps(data), encoding="utf-8")
        self.assertEqual(self.cmd("lire")[0], 1, "axes_releves écrit hors script : empreinte")
        self.assertEqual(self.ajuster("verification", "renforcé")[0], 2)

    def test_re_scoping_descendant_conserve_le_releve(self):
        self.scenario(artefact(["feature"]))
        self.evaluer()
        self.ajuster("verification", "renforcé")
        self.ajuster("depth", "comprehensive")
        _, report, _ = self.cmd("retenir", "--scope", "express", "--reference", "c-1")
        self.assertTrue(report["sous_plancher"])
        self.assertEqual(report["axes_en_vigueur"], {"depth": "comprehensive", "verification": "renforcé", "review_cap": None})
        self.assertEqual(self.ajuster("verification", "standard")[0], 2, "toujours relever seulement")

    def test_relance_conserve_le_releve(self):
        self.evaluer()
        self.ajuster("depth", "comprehensive", "invocation")
        self.scenario(artefact(["express"]))
        code, report, _ = self.evaluer()
        self.assertEqual((code, report["axes_en_vigueur"]["depth"]), (0, "comprehensive"))
        code, report, _ = self.cmd("lire")
        self.assertEqual((code, report["axes_releves"]["depth"]), (0, "comprehensive"))

    def test_scope_plus_haut_absorbe_le_releve(self):
        self.evaluer()
        self.ajuster("verification", "renforcé")
        _, report, _ = self.cmd("retenir", "--scope", "enterprise", "--reference", "c-1")
        self.assertEqual(report["axes_en_vigueur"], {"depth": "comprehensive", "verification": "renforcé", "review_cap": None})

    def test_lire_sans_releve(self):
        self.scenario(artefact(["poc"]))
        self.evaluer()
        _, report, _ = self.cmd("lire")
        self.assertEqual(report["axes_en_vigueur"], {"depth": "minimal", "verification": "advisory", "review_cap": "advisory"})

    def test_fichier_ancien_sans_axes_releves(self):
        self.evaluer()
        data = self.output()
        del data["axes_releves"]
        data["empreinte"] = sd.fingerprint(data)
        self.out_path.write_text(json.dumps(data), encoding="utf-8")
        code, report, _ = self.cmd("lire")
        self.assertEqual((code, report["axes_releves"]), (0, {"depth": None, "verification": None}))
        self.assertEqual(self.ajuster("depth", "comprehensive")[0], 0)

    def test_plancher_defensif_scope_garde(self):
        self.scenario(artefact(["security-patch"]))
        self.evaluer()
        before = self.out_path.read_bytes()
        model = sd.load_model()
        model["scopes"]["security-patch"] = {**model["scopes"]["security-patch"], "verification": "standard"}
        original = sd.load_model
        sd.load_model = lambda: model
        self.addCleanup(setattr, sd, "load_model", original)
        code, _, err = self.ajuster("depth", "comprehensive")
        self.assertEqual(code, 2)
        self.assertIn("plancher", err)
        model["scopes"]["security-patch"] = {**original()["scopes"]["security-patch"], "review_cap": "advisory"}
        code, _, err = self.cmd("retenir", "--scope", "security-patch", "--reference", "c-1")
        self.assertEqual(code, 2)
        self.assertIn("review_cap", err)
        self.assertEqual(self.out_path.read_bytes(), before, "rien d'écrit")

    def test_motif_caracteres_de_controle_refuses(self):
        self.evaluer()
        for motif in ("a\u2028b", "a\x1bb", "a\u200eb"):
            self.assertEqual(self.cmd("ajuster", "--depth", "comprehensive", "--point", "gate", "--motif", motif)[0], 2,
                             repr(motif))

    def test_ecriture_concurrente_pendant_evaluer(self):
        self.evaluer()
        original = sd.ensure_service

        def concurrent(*args, **kwargs):
            self.assertEqual(self.ajuster("verification", "renforcé")[0], 0)
            return original(*args, **kwargs)

        sd.ensure_service = concurrent
        self.addCleanup(setattr, sd, "ensure_service", original)
        code, _, err = self.evaluer()
        self.assertEqual(code, 2)
        self.assertIn("ecriture_concurrente", err)
        data = self.output()
        self.assertEqual(data["axes_releves"]["verification"], "renforcé", "le relèvement n'est pas perdu")
        self.assertEqual(data["historique"][-1]["action"], "ajuster")
        sd.ensure_service = original
        self.assertEqual(self.evaluer()[1]["axes_en_vigueur"]["verification"], "renforcé")

    def test_creation_concurrente_refusee(self):
        original = sd.ensure_service

        def concurrent(*args, **kwargs):
            sd.ensure_service = original
            self.assertEqual(self.evaluer()[0], 0)
            return original(*args, **kwargs)

        sd.ensure_service = concurrent
        self.addCleanup(setattr, sd, "ensure_service", original)
        self.assertEqual(self.evaluer()[0], 2)

    def test_verrou_lien_symbolique_refuse(self):
        self.evaluer()
        before = self.out_path.read_bytes()
        lock = self.out_path.parent / f".{sd.OUTPUT_NAME}.lock"
        lock.unlink()
        os.symlink(self.root / "ailleurs", lock)
        code, _, err = self.ajuster("depth", "comprehensive")
        self.assertEqual(code, 2)
        self.assertIn("verrou", err)
        self.assertEqual(self.out_path.read_bytes(), before)
        self.assertFalse((self.root / "ailleurs").exists())

    def test_entrees_ajuster_jamais_evincees(self):
        self.evaluer()
        self.ajuster("depth", "comprehensive")
        data = self.output()
        data["historique"] += [{"action": "evaluer"}] * (sd.MAX_HISTORY + 5)
        sd.write_output(self.out_path, data)
        self.evaluer()
        self.assertIn("ajuster", [h["action"] for h in self.output()["historique"]])


class ReadTests(Base):
    def test_lire(self):
        self.scenario(artefact(["mvp"]))
        self.evaluer()
        code, report, _ = self.cmd("lire")
        self.assertEqual((code, report["scope"], report["retenu"]), (0, "mvp", False))

    def test_lire_absent(self):
        code, report, _ = self.cmd("lire")
        self.assertEqual((code, report["scope"], report["motif"]), (1, None, "non_evalue:fichier_absent"))

    def test_lire_sortie_refusee(self):
        (self.projet / ".a-valider" / "HOM-2").symlink_to(self.root)
        code, report, _ = self.cmd("lire", issue="HOM-2")
        self.assertEqual((code, report["scope"], report["motif"]), (1, None, "non_evalue:sortie_refusee"))

    def test_fichier_modifie_a_la_main(self):
        self.scenario(artefact(["security-patch"]))
        self.evaluer()
        data = self.output()
        data.update({"scope_propose": "express"})
        self.out_path.write_text(json.dumps(data), encoding="utf-8")
        code, report, _ = self.cmd("lire")
        self.assertEqual((code, report["scope"], report["motif"]), (1, None, "non_evalue:fichier_modifie"))
        code, _, err = self.evaluer()
        self.assertEqual(code, 2)
        self.assertIn("fichier_modifie", err)


class SafetyTests(Base):
    def test_demande_hors_projet(self):
        (self.root / "dehors.md").write_text("x", encoding="utf-8")
        code, _, _ = self.cmd("evaluer", "--demande", str(self.root / "dehors.md"))
        self.assertEqual(code, 2)
        self.assertFalse(self.out_path.exists())

    def test_demande_lien_symbolique(self):
        (self.root / "dehors.md").write_text("x", encoding="utf-8")
        os.symlink(self.root / "dehors.md", self.projet / "lien.md")
        self.assertEqual(self.cmd("evaluer", "--demande", "lien.md")[0], 2)

    def test_sortie_lien_symbolique(self):
        cible = self.root / "cible.json"
        os.symlink(cible, self.out_path)
        self.assertEqual(self.evaluer()[0], 2)
        self.assertFalse(cible.exists())

    def test_issue_invalide(self):
        self.assertEqual(self.cmd("evaluer", "--demande", "x", issue="../x")[0], 2)


if __name__ == "__main__":
    unittest.main()
