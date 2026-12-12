#!/usr/bin/env python3
"""Tests des contrats D6 (base de données), D7 (criticité Uptime Kuma), D8 (groupe Authentik) et Valkey.

Réponses de Laya simulées, aucun réseau : chaque contrat du dépôt passe par le moteur de la skill `laya`
(`laya_rules`, `laya_measure`). Les décisions attendues sont celles des anciens scripts par décision.
"""

from __future__ import annotations

import io
import json
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / "plugins" / "general-purpose-assistant" / "skills" / "laya" / "scripts"))

import laya_call  # noqa: E402
import laya_journal  # noqa: E402
import laya_measure as measure  # noqa: E402
import laya_rules as rules  # noqa: E402

STAGE = REPO / "homelab" / "common" / "stages" / "initialisation" / "laya-preselection.md"


def reference(title: str) -> str:
    """Bloc du référentiel du stage (de `**<title>**` au bloc suivant)."""
    text = STAGE.read_text(encoding="utf-8").split("## Référentiel", 1)[1].split("## Sensors", 1)[0]
    return text.split(f"**{title}", 1)[1].split("\n**", 1)[0]
URL = "http://127.0.0.1:8000"


def load(directory: str) -> dict:
    return measure.load_contract(HERE / directory / f"{directory}.questions.json")


DATABASE, KUMA, GROUP = load("database-preselection"), load("kuma-level-preselection"), load("main-group-preselection")
VALKEY = load("valkey-need-preselection")


def answers(contract: dict, **values: float) -> dict:
    base = {name: 0.05 for name in contract["questions"]}
    base.update(values)
    return {n: {"type": "noul", "noul": v, "abstention": "passed", "low_confidence": False} for n, v in base.items()}


def decide(contract: dict, data: dict, evidence=None, min_confidence=None) -> dict:
    return rules.decide(rules.check_rule(contract), data, evidence, min_confidence)


def evidence(contract: dict, doc: str) -> dict:
    return {name: rules.evidence_found(doc, q) for name, q in contract["questions"].items()}


class ContractShapeTests(unittest.TestCase):
    def test_contrats_valides_et_modele_impose(self):
        for contract in (DATABASE, KUMA, GROUP, VALKEY):
            with self.subTest(id=contract["id"]):
                rules.check_rule(contract)
                self.assertEqual(contract["model"], "multilingual")
                self.assertEqual(contract["min_confidence"], 0.8)
                self.assertTrue(all(q.get("preuve") for q in contract["questions"].values()))

    def test_types_de_regle(self):
        self.assertEqual([c["regle"]["type"] for c in (DATABASE, KUMA, GROUP, VALKEY)], ["premier_oui", "plus_fort_score", "plus_fort_score", "etapes"])
        self.assertEqual([c["regle"].get("marge", 0) for c in (KUMA, GROUP)], [0, 0.05])
        self.assertEqual(GROUP["regle"]["secondaires"], "groupe_additionnel")
        self.assertNotIn("secondaires", KUMA["regle"])

    def test_schemas_decrivent_l_artefact(self):
        for directory, contract in (("database-preselection", DATABASE), ("kuma-level-preselection", KUMA), ("main-group-preselection", GROUP),
                                    ("valkey-need-preselection", VALKEY)):
            with self.subTest(directory=directory):
                rule = contract["regle"]
                schema = json.loads((HERE / directory / "laya.schema.json").read_text(encoding="utf-8"))
                self.assertEqual(schema["properties"]["artefact"], {"const": rule["artefact"]})
                decision = schema["properties"]["decision"]
                keys = [rule["cle"], "route", "motif"] + ([rule["secondaires"]] if "secondaires" in rule else [])
                self.assertEqual(decision["required"], keys)
                self.assertEqual(set(decision["properties"]), set(keys))
                self.assertEqual(set(decision["properties"][rule["cle"]]["enum"]), set(rules.value_questions(rules.check_rule(contract))) | {"humain"})


class JournalTests(unittest.TestCase):
    """Le journal de la skill lit clé, artefact et valeurs dans chaque contrat (D5 à D8)."""

    def test_clef_artefact_et_valeurs_par_contrat(self):
        cases = {"auth-preselection": ("auth_type", "auth_type_preselectionne_laya", {"oidc", "saml", "ldap", "local", "forwardauth"}),
                 "database-preselection": ("database_type", "database_type_preselectionne_laya", {"postgres", "mysql", "mariadb", "mongodb", "none"}),
                 "kuma-level-preselection": ("kuma_level", "kuma_level_preselectionne_laya", {"FATAL", "ERROR", "WARN", "INFO"}),
                 "main-group-preselection": ("main_group", "main_group_preselectionne_laya", {"Gestion Gaston", "Développeurs", "Canada"}),
                 "valkey-need-preselection": ("valkey_enabled", "valkey_enabled_preselectionne_laya", {"true", "false"})}
        for directory, (key, artefact, values) in cases.items():
            with self.subTest(directory=directory):
                spec = laya_journal.contract_spec(HERE / directory / f"{directory}.questions.json")
                self.assertEqual((spec["key"], spec["artefact"], set(spec["values"])), (key, artefact, values))

    def test_valeurs_de_kuma_regroupent_les_questions_du_niveau(self):
        spec = laya_journal.contract_spec(HERE / "kuma-level-preselection" / "kuma-level-preselection.questions.json")
        self.assertEqual(spec["values"]["FATAL"], ["dependance_multiple", "domotique_critique"])


class ValkeyTests(unittest.TestCase):
    def d(self, doc: str = "", **scores: float) -> dict:
        return decide(VALKEY, answers(VALKEY, **scores), evidence(VALKEY, doc) if doc else None, VALKEY["min_confidence"])

    def test_redis_ou_valkey_cite_donne_true(self):
        for doc in ("Requires Redis for sessions", "Set VALKEY_HOST to the server address"):
            with self.subTest(doc=doc):
                self.assertEqual(self.d(doc, valkey_requis=0.95)["valkey_enabled"], "true")

    def test_aucune_mention_donne_false_explicite(self):
        result = self.d("Installation guide")
        self.assertEqual((result["valkey_enabled"], result["route"], result["motif"]), ("false", "auto", "aucune_mention_valkey_redis"))

    def test_garde_de_preuve(self):
        self.assertEqual(self.d("Uses a local cache", valkey_requis=0.99)["valkey_enabled"], "false")

    def test_abstention_renvoie_a_l_humain(self):
        data = answers(VALKEY)
        data["valkey_requis"]["abstention"] = "abstained"
        result = decide(VALKEY, data, None, VALKEY["min_confidence"])
        self.assertEqual((result["valkey_enabled"], result["route"]), ("humain", "review"))

    def test_une_seule_question_et_false_dans_les_valeurs(self):
        self.assertEqual(list(VALKEY["questions"]), ["valkey_requis"])
        self.assertEqual(rules.value_questions(rules.check_rule(VALKEY)), {"true": ["valkey_requis"], "false": []})

    def test_stage_et_script_executent_le_contrat(self):
        script = (HERE.parent / "laya_preselection.py").read_text(encoding="utf-8")
        self.assertIn("valkey-need-preselection", script)
        self.assertIn("valkey-need-preselection", STAGE.read_text(encoding="utf-8"))


class DatabaseTests(unittest.TestCase):
    def d(self, **scores: float) -> dict:
        return decide(DATABASE, answers(DATABASE, **scores))

    def test_ordre_des_questions(self):
        self.assertEqual(list(DATABASE["questions"]), ["postgres_disponible", "mysql_disponible", "mariadb_disponible",
                                                       "mongodb_disponible", "stockage_embarque"])
        self.assertEqual(list(DATABASE["regle"]["valeurs"].values()), ["postgres", "mysql", "mariadb", "mongodb", "none"])

    def test_postgres_prioritaire(self):
        result = self.d(postgres_disponible=0.96, mysql_disponible=0.99, mongodb_disponible=0.99, stockage_embarque=0.99)
        self.assertEqual(result, {"database_type": "postgres", "route": "auto", "motif": "postgres_disponible"})

    def test_chaine_de_priorite(self):
        self.assertEqual(self.d(mysql_disponible=0.9, stockage_embarque=0.9),
                         {"database_type": "mysql", "route": "auto", "motif": "mysql_disponible"})
        self.assertEqual(self.d(mariadb_disponible=0.9)["database_type"], "mariadb")
        self.assertEqual(self.d(mongodb_disponible=0.9)["database_type"], "mongodb")
        self.assertEqual(self.d(stockage_embarque=0.95),
                         {"database_type": "none", "route": "auto", "motif": "stockage_embarque"})

    def test_aucun_mode_determine_va_a_lhumain(self):
        self.assertEqual(self.d(), {"database_type": "humain", "route": "review", "motif": "aucun_mode_determine"})

    def test_abstention_sur_le_moteur_decisif_va_a_lhumain(self):
        data = answers(DATABASE, postgres_disponible=0.96)
        data["postgres_disponible"]["abstention"] = "abstained"
        self.assertEqual(decide(DATABASE, data)["motif"], "abstention_laya:postgres_disponible")
        data = answers(DATABASE, stockage_embarque=0.96)
        data["stockage_embarque"]["abstention"] = "unevaluated"
        self.assertEqual(decide(DATABASE, data)["database_type"], "humain")

    def test_abstention_en_aval_dun_oui_ne_bloque_pas(self):
        data = answers(DATABASE, postgres_disponible=0.96)
        data["mongodb_disponible"]["abstention"] = "abstained"
        data["stockage_embarque"]["abstention"] = "abstained"
        self.assertEqual(decide(DATABASE, data)["database_type"], "postgres")

    def test_reponses_incompletes_et_probabilite_invalide_echec_ferme(self):
        data = answers(DATABASE)
        del data["mariadb_disponible"]
        with self.assertRaises(rules.LayaError):
            decide(DATABASE, data)
        with self.assertRaises(rules.LayaError):
            self.d(postgres_disponible=1.2)

    def test_seuil_sur_answer_confidence(self):
        data = answers(DATABASE, postgres_disponible=0.96)
        data["postgres_disponible"]["answer_confidence"] = 0.7
        self.assertEqual(decide(DATABASE, data, None, 0.8)["motif"], "abstention_laya:postgres_disponible")
        data["postgres_disponible"]["answer_confidence"] = 0.96
        self.assertEqual(decide(DATABASE, data, None, 0.8)["database_type"], "postgres")

    def test_garde_de_preuve_moteur_absent(self):
        text = "The application stores its data in a database. Configure the connection string and credentials."
        proof = evidence(DATABASE, text)
        self.assertFalse(any(proof.values()))
        result = decide(DATABASE, answers(DATABASE, postgres_disponible=0.99, stockage_embarque=0.99), proof)
        self.assertEqual(result["motif"], "aucun_mode_determine")

    def test_garde_de_preuve_moteur_present(self):
        proof = evidence(DATABASE, "Supported databases: PostgreSQL 15 and later.")
        self.assertEqual(decide(DATABASE, answers(DATABASE, postgres_disponible=0.96), proof)["database_type"], "postgres")
        self.assertTrue(evidence(DATABASE, "Data is kept in an embedded SQLite file.")["stockage_embarque"])

    def test_abstention_sans_preuve_ne_bloque_pas(self):
        data = answers(DATABASE, stockage_embarque=0.99)
        data["postgres_disponible"].update(noul=0.6, abstention="abstained", low_confidence=True)
        proof = evidence(DATABASE, "Data is kept in an embedded SQLite file.")
        self.assertEqual(decide(DATABASE, data, proof)["database_type"], "none")


class KumaTests(unittest.TestCase):
    def d(self, **scores: float) -> dict:
        return decide(KUMA, answers(KUMA, **scores))

    def test_ordre_et_niveaux(self):
        self.assertEqual(list(KUMA["questions"]), ["dependance_multiple", "domotique_critique", "securite_reseau_alertes",
                                                   "automatisation", "sauvegarde", "administration", "developpement", "application"])
        self.assertEqual(list(KUMA["regle"]["valeurs"].values()), ["FATAL", "FATAL", "ERROR", "ERROR", "WARN", "WARN", "INFO", "INFO"])

    def test_types_et_niveaux_du_stage_correspondent_au_contrat(self):
        text = reference("Criticité Uptime Kuma")
        rows = re.findall(r"^\| \d \| `([a-z_]+)` \| [^|]+ \| `([A-Z]+)` \|", text, re.M)
        self.assertEqual(dict(rows), KUMA["regle"]["valeurs"])
        self.assertEqual([q for q, _ in rows], list(KUMA["questions"]))

    def test_chaque_question_donne_son_niveau(self):
        for name, level in KUMA["regle"]["valeurs"].items():
            with self.subTest(name=name):
                self.assertEqual(self.d(**{name: 0.9}), {"kuma_level": level, "route": "auto", "motif": name})

    def test_plus_fort_score_l_emporte(self):
        result = self.d(dependance_multiple=0.85, sauvegarde=0.99, application=0.9)
        self.assertEqual(result, {"kuma_level": "WARN", "route": "auto", "motif": "sauvegarde"})

    def test_egalite_de_score_criticite_la_plus_haute(self):
        self.assertEqual(self.d(automatisation=0.9, sauvegarde=0.9, application=0.9)["motif"], "automatisation")

    def test_aucun_oui_va_a_l_humain(self):
        self.assertEqual(self.d(), {"kuma_level": "humain", "route": "review", "motif": "aucun_niveau_determine"})

    def test_doute(self):
        data = answers(KUMA, sauvegarde=0.9)
        data["securite_reseau_alertes"]["abstention"] = "abstained"
        data["application"]["low_confidence"] = True
        self.assertEqual(decide(KUMA, data)["motif"], "sauvegarde")
        data = answers(KUMA)
        data["securite_reseau_alertes"]["abstention"] = "abstained"
        result = decide(KUMA, data)
        self.assertEqual((result["kuma_level"], result["motif"]), ("humain", "abstention_laya:securite_reseau_alertes"))

    def test_reponses_incompletes_et_probabilite_invalide_echec_ferme(self):
        data = answers(KUMA)
        del data["sauvegarde"]
        with self.assertRaises(rules.LayaError):
            decide(KUMA, data)
        with self.assertRaises(rules.LayaError):
            self.d(dependance_multiple=1.2)

    def test_garde_de_preuve(self):
        proof = evidence(KUMA, "A portable music player. Charge the battery.")
        self.assertFalse(any(proof.values()))
        self.assertEqual(decide(KUMA, answers(KUMA, application=0.99), proof)["kuma_level"], "humain")


class GroupTests(unittest.TestCase):
    def d(self, **scores: float) -> dict:
        return decide(GROUP, answers(GROUP, **scores))

    def test_ordre_et_groupes(self):
        self.assertEqual(list(GROUP["regle"]["valeurs"].values()), ["Gestion Gaston", "Développeurs", "Canada"])

    def test_groupes_du_stage_correspondent_au_contrat(self):
        text = reference("Groupes Authentik")
        rows = re.findall(r"^\| \d \| `([a-z_]+)` \| [^|]+ \| `([^`]+)` \|", text, re.M)
        self.assertEqual(dict(rows), GROUP["regle"]["valeurs"])
        self.assertEqual([q for q, _ in rows], list(GROUP["questions"]))

    def test_chaque_question_donne_son_groupe(self):
        for name, group in GROUP["regle"]["valeurs"].items():
            with self.subTest(name=name):
                self.assertEqual(self.d(**{name: 0.9}), {"main_group": group, "route": "auto", "motif": name, "groupe_additionnel": []})

    def test_plus_fort_score_l_emporte(self):
        self.assertEqual(self.d(administratif_technique=0.85, usage_courant=0.97)["main_group"], "Canada")

    def test_groupe_restreint_prefere_dans_la_marge(self):
        self.assertEqual(self.d(developpement=0.93, usage_courant=0.97)["main_group"], "Développeurs")
        self.assertEqual(self.d(administratif_technique=0.92, developpement=0.95, usage_courant=0.93)["main_group"], "Gestion Gaston")

    def test_egalite_groupe_le_plus_restreint(self):
        self.assertEqual(self.d(developpement=0.9, usage_courant=0.9)["main_group"], "Développeurs")

    def test_groupe_additionnel_propose_les_autres_groupes_en_oui(self):
        result = self.d(administratif_technique=0.97, developpement=0.93, usage_courant=0.99)
        self.assertEqual(result["main_group"], "Gestion Gaston")
        self.assertEqual(result["groupe_additionnel"], ["Canada", "Développeurs"])  # score décroissant

    def test_groupe_additionnel_jamais_le_groupe_principal(self):
        for scores in ({"developpement": 0.9, "usage_courant": 0.9}, {"administratif_technique": 0.9, "usage_courant": 0.6}):
            result = self.d(**scores)
            self.assertNotIn(result["main_group"], result["groupe_additionnel"])

    def test_groupe_additionnel_ecarte_les_non_et_les_doutes(self):
        data = answers(GROUP, developpement=0.97, usage_courant=0.9)
        data["administratif_technique"]["abstention"] = "abstained"
        result = decide(GROUP, data)
        self.assertEqual((result["main_group"], result["groupe_additionnel"]), ("Développeurs", ["Canada"]))
        self.assertEqual(self.d(developpement=0.97)["groupe_additionnel"], [])

    def test_groupe_additionnel_sans_preuve_ecarte(self):
        proof = {"administratif_technique": True, "developpement": True, "usage_courant": False}
        result = decide(GROUP, answers(GROUP, developpement=0.97, usage_courant=0.99), proof)
        self.assertEqual(result["groupe_additionnel"], [])

    def test_aucune_proposition_si_groupe_principal_a_l_humain(self):
        data = answers(GROUP)
        data["developpement"]["low_confidence"] = True
        result = decide(GROUP, data)
        self.assertEqual((result["main_group"], result["motif"], result["groupe_additionnel"]),
                         ("humain", "abstention_laya:developpement", []))

    def test_aucun_oui_va_a_l_humain(self):
        self.assertEqual(self.d(), {"main_group": "humain", "route": "review", "motif": "aucun_groupe_determine", "groupe_additionnel": []})

    def test_question_en_doute_ecartee_si_un_oui_existe(self):
        data = answers(GROUP, usage_courant=0.9)
        data["administratif_technique"]["abstention"] = "abstained"
        self.assertEqual(decide(GROUP, data)["main_group"], "Canada")

    def test_reponses_incompletes_et_probabilite_invalide_echec_ferme(self):
        data = answers(GROUP)
        del data["usage_courant"]
        with self.assertRaises(rules.LayaError):
            decide(GROUP, data)
        with self.assertRaises(rules.LayaError):
            self.d(usage_courant=1.2)

    def test_garde_de_preuve(self):
        proof = evidence(GROUP, "A portable music player. Charge the battery.")
        self.assertEqual(decide(GROUP, answers(GROUP, usage_courant=0.99), proof)["main_group"], "humain")


class ArtefactTests(unittest.TestCase):
    """Bout en bout par contrat : requête envoyée et artefact, serveur simulé."""

    def run_measure(self, contract: dict, doc: str, **scores: float) -> tuple[dict, dict]:
        seen: dict = {}

        def fake_urlopen(request, timeout):
            seen.update(json.loads(request.data.decode("utf-8")))
            return io.BytesIO(json.dumps({"answers": answers(contract, **scores), "routing": {}, "usage": {}}).encode())

        with mock.patch.object(laya_call.urllib.request, "urlopen", fake_urlopen), mock.patch.dict("os.environ", {}, clear=True):
            return measure.build_result(doc, contract, URL), seen

    def test_requete_et_artefact_par_contrat(self):
        cases = ((DATABASE, "Supports PostgreSQL.", {"postgres_disponible": 0.99}, "database_type_preselectionne_laya", "postgres"),
                 (KUMA, "A backup server.", {"sauvegarde": 0.99}, "kuma_level_preselectionne_laya", "WARN"),
                 (GROUP, "A developer tool.", {"developpement": 0.99}, "main_group_preselectionne_laya", "Développeurs"))
        for contract, doc, scores, artefact, value in cases:
            with self.subTest(id=contract["id"]):
                result, seen = self.run_measure(contract, doc, **scores)
                self.assertEqual(seen["model"], "multilingual")
                self.assertEqual(list(seen["questions"]), list(contract["questions"]))
                self.assertTrue(all("preuve" not in q for q in seen["questions"].values()))
                self.assertEqual(result["artefact"], artefact)
                self.assertEqual(result["decision"][contract["regle"]["cle"]], value)
                self.assertEqual((result["contrat"]["id"], result["contrat"]["version"]), (contract["id"], contract["version"]))

    def test_serveur_indisponible_echec_ferme_par_contrat(self):
        for contract in (DATABASE, KUMA, GROUP):
            with self.subTest(id=contract["id"]), mock.patch.object(laya_call.urllib.request, "urlopen", side_effect=OSError("refused")):
                result = measure.build_result("doc", contract, URL)
                self.assertEqual((result["decision"][contract["regle"]["cle"]], result["decision"]["route"]), ("humain", "review"))
                self.assertIn("erreur", result)

    def test_artefact_du_groupe_garde_la_liste_additionnelle_vide_en_echec(self):
        with mock.patch.object(laya_call.urllib.request, "urlopen", side_effect=OSError("refused")):
            self.assertEqual(measure.build_result("doc", GROUP, URL)["decision"]["groupe_additionnel"], [])


if __name__ == "__main__":
    unittest.main()
