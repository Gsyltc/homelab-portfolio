"""Tests de l'évaluation hors ligne : vérité terrain, extrait, garde de preuve, classement, rapport.

Aucun réseau, aucun serveur Laya : exécution locale sur des fichiers temporaires.
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import evaluate_laya as ev  # noqa: E402
import calibration  # noqa: E402
import documentation  # noqa: E402
import labelling  # noqa: E402
from config import DECISIONS, NEUTRAL_CONTROL  # noqa: E402
from laya_extract import DEFAULT_MAX  # noqa: E402
import reporting  # noqa: E402
import ground_truth as gt  # noqa: E402

COMPOSE_OIDC = "labels:\n  - traefik.http.routers.a.middlewares=securedWithOIDC@file\n"
COMPOSE_FWD = "labels:\n  - traefik.http.routers.a.middlewares=securedWithForwardAuth@file\n"
COMPOSE_NOAUTH = "labels:\n  - traefik.http.routers.a.middlewares=securedNoAuth@file\n"


class AuthTruthTest(unittest.TestCase):
    def test_tfvars_precede_le_label(self) -> None:
        result = gt.auth_truth(COMPOSE_NOAUTH, 'name = "a"\noauth = ["a"]\n')
        self.assertEqual((result["valeur"], result["source"]), ("oidc", "tfvars"))

    def test_divergence_signalee(self) -> None:
        result = gt.auth_truth(COMPOSE_OIDC, 'forwardauth = ["a"]\n')
        self.assertEqual(result["valeur"], "forwardauth")
        self.assertEqual(result["divergence_compose"], "oidc")

    def test_label_sans_tfvars(self) -> None:
        self.assertEqual(gt.auth_truth(COMPOSE_FWD, None)["valeur"], "forwardauth")

    def test_plusieurs_modes_indetermine(self) -> None:
        result = gt.auth_truth(COMPOSE_NOAUTH, "forwardauth = []\nsaml = []\n")
        self.assertEqual(result["valeur"], gt.INDETERMINE)

    def test_sans_authentification_ou_non_expose(self) -> None:
        self.assertEqual(gt.auth_truth(COMPOSE_NOAUTH, None)["motif"], "sans_authentification_traefik")
        self.assertEqual(gt.auth_truth("services: {}\n", None)["motif"], "non_expose")

    def test_ligne_commentee_ignoree(self) -> None:
        self.assertEqual(gt.auth_truth("# middlewares=securedWithOIDC@file\n", None)["motif"], "non_expose")


class DatabaseTruthTest(unittest.TestCase):
    def test_service_mutualise(self) -> None:
        compose = "labels:\n  - stack.depedencies=use@postgres,use@traefik_web\n"
        self.assertEqual(gt.database_truth("app", compose)["valeur"], "postgres")

    def test_image_prime_sur_mention(self) -> None:
        compose = "image: mariadb:11\nenvironment:\n  URL_FILE: x\n  - SYNCIN_MYSQL_URL_FILE=y\n"
        self.assertEqual(gt.database_truth("app", compose)["valeur"], "mariadb")

    def test_type_explicite(self) -> None:
        self.assertEqual(gt.database_truth("app", 'DB_CONNECTION: "mysql"\n')["valeur"], "mysql")

    def test_aucun_signal_embarque(self) -> None:
        self.assertEqual(gt.database_truth("app", "image: nginx\n")["valeur"], "none")

    def test_outil_de_bases_exclu(self) -> None:
        self.assertEqual(gt.database_truth("tool-db", "image: postgres-exporter\n", ("tool-db",))["valeur"], gt.INDETERMINE)

    def test_plusieurs_moteurs_indetermine(self) -> None:
        compose = "image: postgres:16\nimage: mongo:7\n"
        self.assertEqual(gt.database_truth("app", compose)["valeur"], gt.INDETERMINE)

    def test_chargement_du_repertoire(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "docker" / "stacks" / "apps").mkdir(parents=True)
            (root / "docker" / "stacks" / "apps" / "demo.yml").write_text(COMPOSE_OIDC, encoding="utf-8")
            (root / "terraform" / "swarm" / "demo").mkdir(parents=True)
            (root / "terraform" / "swarm" / "demo" / "config.tfvars").write_text('name = "demo"\nforwardauth = ["x"]\n', encoding="utf-8")
            truth = gt.load_truth(root)
        self.assertEqual(truth["demo"]["auth"]["valeur"], "forwardauth")
        self.assertTrue(truth["demo"]["tfvars"])


class DocumentationTest(unittest.TestCase):
    def test_html_vers_texte(self) -> None:
        html = "<html><head><script>x()</script></head><body><nav>menu</nav><p>OIDC supporté</p></body></html>"
        self.assertEqual(ev.html_to_text(html), "OIDC supporté")

    def test_extrait_large_et_cible(self) -> None:
        contract = {"questions": {"q": {"preuve": "oidc|openid"}}}
        text = "SSO par proxy. " * 60 + "OIDC est supporté ici."
        self.assertIn("OIDC", documentation.decision_excerpt(text, "auth", contract, targeted=True))
        self.assertEqual(documentation.decision_excerpt("SSO par proxy", "auth", contract, targeted=True), "")
        self.assertIn("SSO", documentation.decision_excerpt(text, "auth"))


class ClassificationTest(unittest.TestCase):
    def test_classes(self) -> None:
        self.assertEqual(ev.classify("oidc", "oidc", "auto", False), "accord")
        self.assertEqual(ev.classify("local", "oidc", "auto", False), "faux_positif")
        self.assertEqual(ev.classify("oidc", "humain", "humain", False), "abstention")
        self.assertEqual(ev.classify("oidc", "oidc", "auto", True), "auto_doc_ambigue")

    def test_saml_et_ldap_renvoyes_a_l_humain(self) -> None:
        result = {"decision": {"auth_type": "saml", "route": "auto", "motif": "saml_disponible"}}
        self.assertEqual(ev.effective("auth", result), ("saml", "humain"))
        result = {"decision": {"database_type": "postgres", "route": "auto", "motif": "x"}}
        self.assertEqual(ev.effective("database", result), ("postgres", "auto"))

    def test_decision_sans_garde_recalculee_depuis_les_reponses(self) -> None:
        preselection_auth = ev.load_module(DECISIONS["auth"]["source"])
        contract = preselection_auth.load_contract(preselection_auth.CONTRACT)
        reponses = {name: {"noul": 0.05, "abstention": "passed", "low_confidence": False, "answer_confidence": 0.95}
                    for name in preselection_auth.QUESTION_ORDER}
        reponses["oidc_disponible"].update(noul=0.96, answer_confidence=0.96, preuve_trouvee=False)
        result = {"decision": {"auth_type": "forwardauth", "route": "auto", "motif": "x"}, "preuve": {"reponses": reponses}}
        plain = ev.plain_decision(preselection_auth, contract, result)
        self.assertEqual(plain["auth_type"], "oidc")  # sans garde, Laya seule retient `oidc`
        self.assertEqual(ev.plain_decision(preselection_auth, contract, {"decision": {"auth_type": "humain"}})["auth_type"], "humain")

    def test_decision_portee_par_un_contrat_utilise_le_moteur_de_la_skill(self) -> None:
        database = ev.load_module(DECISIONS["database"]["source"])
        contract = database.load_contract(database.CONTRACT)
        self.assertEqual((database.MODEL, database.QUESTION_ORDER[0], database.VALUES["stockage_embarque"]), ("multilingual", "postgres_disponible", "none"))
        reponses = {name: {"noul": 0.05, "abstention": "passed", "low_confidence": False, "answer_confidence": 0.95}
                    for name in database.QUESTION_ORDER}
        reponses["postgres_disponible"].update(noul=0.96, preuve_trouvee=False)
        result = {"decision": {"database_type": "humain", "route": "review", "motif": "aucun_mode_determine"},
                  "preuve": {"reponses": reponses}}
        self.assertEqual(ev.plain_decision(database, contract, result)["database_type"], "postgres")  # sans garde
        self.assertEqual(ev.effective("database", {"decision": ev.plain_decision(database, contract, result)}), ("postgres", "auto"))


class ReportTest(unittest.TestCase):
    def test_seuils_et_rapport(self) -> None:
        rows = [
            {"stack": "a", "decision": "auth", "verite": "oidc", "laya": "oidc", "issue": "auto", "motif": "m",
             "doc_ambigue": False, "stable": True, "classe": "accord", "classe_garde": "accord"},
            {"stack": "b", "decision": "auth", "verite": "local", "laya": "oidc", "issue": "auto", "motif": "m",
             "doc_ambigue": False, "stable": True, "classe": "faux_positif", "classe_garde": "abstention"},
            {"stack": "c", "decision": "database", "classe": "exclu", "motif": "outil_de_bases"},
        ]
        controls = [{"decision": "auth", "temoin": "vide", "laya": "oidc", "issue": "auto", "issue_garde": "humain", "motif": "m"}]
        data = {"lignes": rows, "temoins": controls, "derives": [], "repetitions": 1}
        verdicts = reporting.thresholds(data)
        zero_fp = verdicts["Zéro faux positif (security-patch, stacks existantes)"]
        self.assertTrue(zero_fp[0].startswith("NON atteint"))
        self.assertTrue(zero_fp[1].startswith("atteint"))
        text = reporting.report(data, None)  # type: ignore[arg-type]
        self.assertIn("Seuils de promotion", text)
        self.assertIn("outil_de_bases", text)


class LabelsTest(unittest.TestCase):
    def test_sans_terme_non(self) -> None:
        result = labelling.label_candidate("Use an authentication proxy for single sign-on.", "")
        self.assertEqual((result["proposition"], result["drapeaux"]), ("non", []))

    def test_mention_unique_et_offre_payante_a_relire(self) -> None:
        text = "SSO (OIDC) Sign in with your identity provider | Not included | Included (Enterprise)"
        result = labelling.label_candidate(text, text)
        self.assertEqual(result["proposition"], "oui")
        self.assertIn("une_seule_mention", result["drapeaux"])
        self.assertIn("edition_payante_possible", result["drapeaux"])

    def test_terme_hors_extrait_signale(self) -> None:
        result = labelling.label_candidate("OIDC is supported. " * 3, "texte sans le terme")
        self.assertIn("hors_extrait", result["drapeaux"])

    def test_rapport_markdown(self) -> None:
        item = {"stack": "demo", "proposition": "oui", "drapeaux": [], "occurrences": {"oidc_openid": 2, "oauth": 0, "sso": 1}, "appui": "a|b"}
        text = labelling.labels_report([item])
        self.assertIn("| demo | - | oui |", text)
        self.assertIn("a/b", text)


class CalibrationTest(unittest.TestCase):
    POINTS = [
        {"stack": "a", "label": "oui", "noul": 0.97, "answer_confidence": 0.97, "preuve_trouvee": True, "question": "q"},
        {"stack": "b", "label": "oui", "noul": 0.87, "answer_confidence": 0.87, "preuve_trouvee": True, "question": "q"},
        {"stack": "c", "label": "non", "noul": 0.92, "answer_confidence": 0.92, "preuve_trouvee": False, "question": "q"},
        {"stack": "d", "label": "non", "noul": 0.01, "answer_confidence": 0.99, "preuve_trouvee": False, "question": "q"},
    ]

    def test_courbe_sans_garde(self) -> None:
        low = calibration.evaluate(self.POINTS, 0.80, guard=False)
        self.assertEqual((low["vrais_oui"], low["faux_oui"], low["faux_oui_stacks"]), (2, 1, ["c"]))
        high = calibration.evaluate(self.POINTS, 0.95, guard=False)
        self.assertEqual((high["vrais_oui"], high["faux_oui"], high["oui_perdus_stacks"]), (1, 0, ["b"]))

    def test_garde_supprime_le_faux_oui(self) -> None:
        result = calibration.evaluate(self.POINTS, 0.80, guard=True)
        self.assertEqual((result["vrais_oui"], result["faux_oui"], result["precision"]), (2, 0, 1.0))

    def test_seuil_minimal(self) -> None:
        self.assertEqual(calibration.proposal(self.POINTS, guard=True)["seuil"], 0.5)
        self.assertGreater(calibration.proposal(self.POINTS, guard=False)["seuil"], 0.92)

    def test_aucun_seuil(self) -> None:
        points = [{"stack": "x", "label": "non", "noul": 1.0, "answer_confidence": 1.0, "preuve_trouvee": True}]
        self.assertIsNone(calibration.proposal(points, guard=False))

    def test_rapport(self) -> None:
        text = calibration.render(self.POINTS, "multilingual", "(auth)")
        self.assertIn("## `q`", text)
        self.assertIn("Avec garde : seuil minimal sans faux « oui » **0.50**", text)
        self.assertIn("Faux « oui » sans garde à 0,80 : c", text)


if __name__ == "__main__":
    unittest.main()
