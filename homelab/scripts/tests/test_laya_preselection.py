"""Tests de `laya_preselection.py` : `python3 -m unittest discover -s homelab/scripts/tests`.

La skill `laya` est remplacée par de faux scripts (même ligne de commande) : aucun réseau, aucun vrai service.
Le fichier produit est contrôlé par le sensor `preselection-complete`.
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

SCRIPTS = Path(__file__).resolve().parents[1]
REAL_SKILL = SCRIPTS.parents[1] / "plugins" / "general-purpose-assistant" / "skills" / "laya" / "scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(SCRIPTS / "sensors"))

import laya_preselection as lp  # noqa: E402
from preselection_complete import check as sensor_check  # noqa: E402


def setUpModule() -> None:
    patcher = mock.patch.dict(os.environ, {"HOMELAB_DOMAIN": "example.test"})
    patcher.start()
    unittest.addModuleCleanup(patcher.stop)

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
pages = [Path(args[i + 1]).name for i, a in enumerate(args) if a == "--page"]
with (here / "calls.jsonl").open("a") as f:
    f.write(json.dumps({"cmd": "measure", "contract": contract["id"], "pages": pages}) + "\\n")
scenario = json.loads((here / "scenario.json").read_text())["artefacts"]
if scenario.get(contract["id"]) == "echec":
    sys.exit(4)
out.write_text(json.dumps(scenario[contract["id"]]))
'''

STUB_JOURNAL = '''import json, sys
from pathlib import Path
here = Path(__file__).parent
with (here / "calls.jsonl").open("a") as f:
    f.write(json.dumps({"cmd": "journal", "args": sys.argv[1:]}) + "\\n")
sys.exit(json.loads((here / "scenario.json").read_text()).get("journal", 0))
'''


def answer(score: float) -> dict:
    return {"noul": score, "abstention": None, "low_confidence": False, "answer_confidence": 0.9, "preuve_trouvee": True}


def artefact(key: str, value: str, motif: str, route: str = "auto", yes: dict | None = None, **decision) -> dict:
    return {"decision": {key: value, "route": route, "motif": motif, **decision},
            "preuve": {"reponses": {q: answer(s) for q, s in (yes or {}).items()}}}


OIDC = artefact("auth_type", "oidc", "oidc_disponible", yes={"oidc_disponible": 0.9, "auth_locale_disponible": 0.8, "auth_locale_desactivable": 0.7})
POSTGRES = artefact("database_type", "postgres", "postgres_disponible", yes={"postgres_disponible": 0.9, "mysql_disponible": 0.7})
KUMA = artefact("kuma_level", "WARN", "administration")
VALKEY = artefact("valkey_enabled", "true", "valkey_requis", yes={"valkey_requis": 0.9})
GROUP = artefact("main_group", "Gestion Gaston", "administratif_technique", groupe_additionnel=["Canada"])
NOMINAL = {"auth-preselection": OIDC, "database-preselection": POSTGRES, "kuma-level-preselection": KUMA, "main-group-preselection": GROUP, "valkey-need-preselection": VALKEY}
SWARM = {"docker": {"image": "syncin/server"}, "proxmox": None, "variantes_testees": ["sync-in"]}
NETWORK = {"recommande": "traefik_frontend", "deduit": True, "justification": "application commune", "source": "environnement-homelab"}
LINK = "https://example.org/docs"
# Sections écrites par l'agent (étapes FQDN, stockage et Vault du stage), hors du script : complétées pour le contrôle du sensor.
AGENT_SECTIONS = {
    "fqdn": {"recommande": "sync-in.example.test", "deduit": True, "justification": "convention du Homelab", "source": "environnement-homelab"},
    "storage": {"server": "truenas", "paths": ["/mnt/datas/${ENVIRONMENT}/services/sync-in"]},
    "vault": {"secrets": [], "variables": []},
}


def check(data: dict, warnings: list[str] | None = None) -> list[str]:
    return sensor_check({**AGENT_SECTIONS, **data}, warnings, "sync-in")


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.skill = self.root / "skill"
        self.skill.mkdir()
        for name, text in (("laya_ensure.py", STUB_ENSURE), ("laya_measure.py", STUB_MEASURE), ("laya_journal.py", STUB_JOURNAL)):
            (self.skill / name).write_text(text, encoding="utf-8")
        for name in ("auth.txt", "editions.txt", "database.txt", "accueil.txt", "prerequis.txt"):
            (self.root / name).write_text(f"page {name}", encoding="utf-8")
        self.preselection = self.root / "preselection.json"
        self.manifest = self.root / "pages.json"
        self.write_preselection({"cibles": SWARM, "reseau": NETWORK})
        self.write_manifest(self.full_pages())
        self.scenario(NOMINAL)

    def full_pages(self) -> list[dict]:
        return [
            {"fichier": "auth.txt", "url": LINK + "/auth", "decisions": ["auth"]},
            {"fichier": "editions.txt", "url": LINK + "/editions", "decisions": ["auth"]},
            {"fichier": "database.txt", "url": LINK + "/database", "decisions": ["database"]},
            {"fichier": "accueil.txt", "url": LINK + "/accueil", "decisions": ["kuma", "main_group"]},
            {"fichier": "prerequis.txt", "url": LINK + "/prerequis", "decisions": ["valkey"]},
        ]

    def write_preselection(self, data: dict) -> None:
        # Section écrite par le stage, pas par le script : requise par le sensor.
        data = {"exposition": {"recommande": "1", "alternatives": ["0"], "justification": "application courante",
                               "source": LINK}, **data}
        self.preselection.write_text(json.dumps(data), encoding="utf-8")

    def write_manifest(self, pages: list[dict]) -> None:
        self.manifest.write_text(json.dumps({"source": LINK, "pages": pages}), encoding="utf-8")

    def scenario(self, artefacts: dict, code: int = 0, etat: str = "deja_demarre", **extra) -> None:
        data = {"ensure": {"code": code, "etat": etat}, "artefacts": artefacts, **extra}
        (self.skill / "scenario.json").write_text(json.dumps(data), encoding="utf-8")

    def run_script(self, *extra: str, delai: str = "5") -> tuple[int, dict, str]:
        argv = ["--preselection", str(self.preselection), "--pages", str(self.manifest), "--task", "HOM-1", "--stack", "sync-in",
                "--laya-dir", str(self.skill), "--delai", delai, *extra]
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = lp.main(argv)
        return code, (json.loads(out.getvalue()) if out.getvalue() else {}), err.getvalue()

    def result(self) -> dict:
        return json.loads(self.preselection.read_text(encoding="utf-8"))

    def calls(self) -> list[dict]:
        path = self.skill / "calls.jsonl"
        return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []


class NominalTests(Base):
    def test_sections_ecrites_et_conformes_au_sensor(self):
        code, trace, _ = self.run_script()
        self.assertEqual(code, 0)
        self.assertEqual(trace["mode"], "nominal")
        data = self.result()
        self.assertEqual(data["cibles"], SWARM)
        self.assertEqual(data["reseau"], NETWORK)  # sections des autres stages intactes
        self.assertEqual(data["auth"], {"recommande": "oidc", "justification": "Laya : oidc_disponible", "source": LINK + "/auth",
                                        "alternatives": ["local", "forwardauth"]})
        self.assertEqual(data["database"]["recommande"], "postgres")
        self.assertEqual(data["database"]["alternatives"], ["mysql"])
        self.assertEqual(data["kuma"]["alternatives"], ["FATAL", "ERROR", "INFO"])
        self.assertEqual(data["main_group"]["alternatives"], ["Développeurs", "Canada"])
        self.assertEqual(data["groupe_additionnel"]["propositions"], ["Canada"])
        self.assertEqual(data["valkey"], {"recommande": "true", "justification": "Laya : valkey_requis", "source": LINK + "/prerequis",
                                          "alternatives": ["false"]})
        warnings: list[str] = []
        self.assertEqual(check(data, warnings), [])
        self.assertEqual(warnings, [])

    def test_une_mesure_par_contrat_avec_les_pages_de_la_decision(self):
        self.run_script()
        measures = {c["contract"]: c["pages"] for c in self.calls() if c["cmd"] == "measure"}
        self.assertEqual(measures, {"auth-preselection": ["auth.txt", "editions.txt"], "database-preselection": ["database.txt"],
                                    "kuma-level-preselection": ["accueil.txt"], "main-group-preselection": ["accueil.txt"],
                                    "valkey-need-preselection": ["prerequis.txt"]})

    def test_journal_un_passage_par_decision(self):
        _, trace, _ = self.run_script()
        recorded = [c["args"][c["args"].index("--decision") + 1] for c in self.calls() if c["cmd"] == "journal"]
        self.assertEqual(recorded, ["auth", "database", "kuma", "groupe", "valkey"])
        self.assertTrue(all(item["journal"] == "ok" for item in trace["decisions"].values()))

    def test_journal_en_echec_n_arrete_pas_le_stage(self):
        self.scenario(NOMINAL, journal=1)
        code, trace, _ = self.run_script()
        self.assertEqual(code, 0)
        self.assertEqual(trace["decisions"]["auth"]["journal"], "code 1")
        self.assertEqual(self.result()["auth"]["recommande"], "oidc")

    def test_relance_remplace_les_sections(self):
        self.run_script()
        self.scenario({**NOMINAL, "kuma-level-preselection": artefact("kuma_level", "FATAL", "dependance_multiple")})
        self.run_script()
        self.assertEqual(self.result()["kuma"]["recommande"], "FATAL")

    def test_sans_information_valeur_deduite(self):
        default = artefact("auth_type", "forwardauth", "defaut_forwardauth_sans_information")
        self.scenario({**NOMINAL, "auth-preselection": default})
        self.run_script()
        self.assertEqual(self.result()["auth"], {"recommande": "forwardauth", "deduit": True,
                                                 "justification": "Laya : defaut_forwardauth_sans_information", "source": LINK + "/auth"})

    def test_exclusion_edition_payante_signalee(self):
        paid = artefact("auth_type", "forwardauth", "auth_locale_desactivable", exclusions=["oidc_edition_payante"])
        self.scenario({**NOMINAL, "auth-preselection": paid})
        self.run_script()
        self.assertIn("exclusions : oidc_edition_payante", self.result()["auth"]["justification"])

    def test_ligne_sans_alternative_reste_valide(self):
        self.scenario({**NOMINAL, "database-preselection": artefact("database_type", "none", "stockage_embarque")})
        self.run_script()
        self.assertNotIn("alternatives", self.result()["database"])
        warnings: list[str] = []
        self.assertEqual(check(self.result(), warnings), [])
        self.assertEqual(len(warnings), 1)


class AbstentionTests(Base):
    def test_abstention_ligne_sans_proposition(self):
        review = artefact("auth_type", "humain", "abstention_laya:oidc_disponible", route="review")
        self.scenario({**NOMINAL, "auth-preselection": review})
        self.run_script()
        auth = self.result()["auth"]
        self.assertNotIn("recommande", auth)
        self.assertEqual(auth["options"], ["oidc", "local", "forwardauth"])
        self.assertIn("abstention_laya:oidc_disponible", auth["justification"])
        self.assertEqual(check(self.result()), [])

    def test_valkey_sans_mention_false_explicite(self):
        self.scenario({**NOMINAL, "valkey-need-preselection": artefact("valkey_enabled", "false", "aucune_mention_valkey_redis")})
        self.run_script()
        valkey = self.result()["valkey"]
        self.assertEqual((valkey["recommande"], valkey["alternatives"]), ("false", ["true"]))
        self.assertIn("aucune_mention_valkey_redis", valkey["justification"])
        self.assertEqual(check(self.result()), [])

    def test_valkey_doute_options_true_false(self):
        review = artefact("valkey_enabled", "humain", "abstention_laya:valkey_requis", route="review")
        self.scenario({**NOMINAL, "valkey-need-preselection": review})
        self.run_script()
        valkey = self.result()["valkey"]
        self.assertNotIn("recommande", valkey)
        self.assertEqual(valkey["options"], ["true", "false"])
        self.assertEqual(check(self.result()), [])

    def test_saml_renvoye_a_l_humain_jamais_recommande(self):
        self.scenario({**NOMINAL, "auth-preselection": artefact("auth_type", "humain", "saml_non_implemente", route="review")})
        self.run_script()
        self.assertNotIn("saml", self.result()["auth"]["options"])

    def test_valeur_hors_contrat_traitee_comme_un_renvoi(self):
        self.scenario({**NOMINAL, "database-preselection": artefact("database_type", "oracle", "oracle_disponible")})
        self.run_script()
        self.assertEqual(self.result()["database"]["options"], ["postgres", "mysql", "mariadb", "mongodb", "none"])

    def test_erreur_du_canal_renvoie_a_l_humain_et_est_tracee(self):
        failed = {**artefact("kuma_level", "humain", "echec_canal_laya", route="review"), "erreur": "serveur injoignable"}
        self.scenario({**NOMINAL, "kuma-level-preselection": failed})
        _, trace, _ = self.run_script()
        self.assertEqual(self.result()["kuma"]["options"], ["FATAL", "ERROR", "WARN", "INFO"])
        self.assertEqual(trace["decisions"]["kuma"]["erreur"], "serveur injoignable")
        self.assertNotIn("injoignable", self.result()["kuma"]["justification"])

    def test_mesure_sans_artefact_renvoie_a_l_humain(self):
        self.scenario({**NOMINAL, "database-preselection": "echec"})
        code, trace, _ = self.run_script()
        self.assertEqual(code, 0)
        self.assertEqual(self.result()["database"]["options"], ["postgres", "mysql", "mariadb", "mongodb", "none"])
        self.assertEqual(trace["decisions"]["database"]["motif"], "echec_canal_laya")

    def test_groupe_principal_a_l_humain_aucune_proposition_additionnelle(self):
        review = artefact("main_group", "humain", "aucun_groupe_determine", route="review", groupe_additionnel=["Canada"])
        self.scenario({**NOMINAL, "main-group-preselection": review})
        self.run_script()
        data = self.result()
        self.assertEqual(data["main_group"]["options"], ["Gestion Gaston", "Développeurs", "Canada"])
        self.assertEqual(data["groupe_additionnel"]["propositions"], [])
        self.assertEqual(check(data), [])

    def test_decision_sans_page_renvoyee_a_l_humain_sans_appel(self):
        self.write_manifest([p for p in self.full_pages() if p["decisions"] != ["database"]])
        _, trace, _ = self.run_script()
        self.assertEqual(self.result()["database"]["source"], LINK)
        self.assertIn("aucune_page_fournie", self.result()["database"]["justification"])
        self.assertNotIn("database-preselection", [c.get("contract") for c in self.calls()])
        self.assertEqual(trace["decisions"]["database"]["motif"], "aucune_page_fournie")


class DegradedTests(Base):
    def test_service_indisponible_mode_degrade_trace(self):
        self.scenario(NOMINAL, code=3, etat="indisponible")
        code, trace, _ = self.run_script(delai="1")
        self.assertEqual(code, 0)
        self.assertEqual((trace["mode"], trace["service"]), ("degrade", "indisponible"))
        self.assertEqual([c for c in self.calls() if c["cmd"] == "measure"], [])
        data = self.result()
        for name in ("auth", "database", "kuma", "main_group", "valkey"):
            self.assertNotIn("recommande", data[name])
            self.assertGreaterEqual(len(data[name]["options"]), 2)
            self.assertIn("mode_degrade", data[name]["justification"])
            self.assertEqual(trace["decisions"][name]["motif"], "mode_degrade")
        self.assertEqual(data["valkey"]["options"], ["true", "false"])
        self.assertEqual(data["groupe_additionnel"]["propositions"], [])
        self.assertEqual(check(data), [])

    def test_script_ensure_absent_ou_en_echec_ne_bloque_pas(self):
        (self.skill / "laya_ensure.py").write_text("raise SystemExit(9)\n", encoding="utf-8")
        _, trace, _ = self.run_script()
        self.assertEqual(trace["mode"], "degrade")


class ApplicabilityTests(Base):
    def test_cible_proxmox_groupes_sans_objet(self):
        self.write_preselection({"cibles": {"docker": None, "proxmox": {"script": "https://raw.githubusercontent.com/community-scripts/ProxmoxVE/main/ct/x.sh", "source": "https://github.com/x/x"},
                                            "variantes_testees": ["x"]}, "reseau": {"sans_objet": "cible non Docker Swarm"}})
        self.run_script()
        data = self.result()
        self.assertEqual(data["main_group"], {"sans_objet": "cible non Docker Swarm"})
        self.assertEqual(data["groupe_additionnel"], {"sans_objet": "cible non Docker Swarm"})
        self.assertEqual(data["kuma"]["recommande"], "WARN")  # kuma s'applique à Docker Swarm et Proxmox
        self.assertEqual(data["valkey"]["recommande"], "true")  # valkey s'applique à Docker Swarm et Proxmox
        self.assertNotIn("main-group-preselection", [c.get("contract") for c in self.calls()])
        self.assertEqual(check(data), [])

    BOTH = {"docker": {"image": "syncin/server"},
            "proxmox": {"script": "https://raw.githubusercontent.com/community-scripts/ProxmoxVE/main/ct/x.sh", "source": "https://github.com/x/x"},
            "variantes_testees": ["x"]}

    def test_deux_cibles_disponibles_sans_choix_renvoi_a_l_humain(self):
        self.write_preselection({"cibles": self.BOTH, "reseau": NETWORK})
        before = self.preselection.read_text(encoding="utf-8")
        code, _, err = self.run_script()
        self.assertEqual(code, 2)
        self.assertIn("choisir la cible", err)
        self.assertEqual(self.preselection.read_text(encoding="utf-8"), before)
        self.assertEqual(self.calls(), [])  # service jamais démarré

    def test_deux_cibles_disponibles_cible_choisie(self):
        self.write_preselection({"cibles": self.BOTH, "reseau": NETWORK})
        code, trace, _ = self.run_script("--cible", "proxmox")
        self.assertEqual((code, trace["cible"]), (0, "proxmox"))
        self.assertEqual(self.result()["main_group"], {"sans_objet": "cible non Docker Swarm"})
        self.write_preselection({"cibles": self.BOTH, "reseau": NETWORK})
        code, trace, _ = self.run_script("--cible", "docker-swarm")
        self.assertEqual((code, trace["cible"]), (0, "docker-swarm"))
        self.assertIn("recommande", self.result()["main_group"])

    def test_stack_existante_cible_actuelle(self):
        self.write_preselection({"cibles": {"actuelle": "proxmox"}, "reseau": {"sans_objet": "cible non Docker Swarm"}})
        self.run_script()
        self.assertIn("sans_objet", self.result()["main_group"])

    def test_authentification_locale_sans_groupe(self):
        self.scenario({**NOMINAL, "auth-preselection": artefact("auth_type", "local", "auth_locale_disponible")})
        self.run_script()
        data = self.result()
        self.assertEqual(data["main_group"], {"sans_objet": "ni forwardauth ni oidc"})
        self.assertEqual(data["groupe_additionnel"], {"sans_objet": "ni forwardauth ni oidc"})

    def test_forwardauth_groupe_principal_sans_groupe_additionnel(self):
        self.scenario({**NOMINAL, "auth-preselection": artefact("auth_type", "forwardauth", "auth_locale_desactivable")})
        self.run_script()
        data = self.result()
        self.assertEqual(data["main_group"]["recommande"], "Gestion Gaston")
        self.assertEqual(data["groupe_additionnel"], {"sans_objet": "oidc absent"})

    def test_auth_a_l_humain_groupes_proposes_a_l_humain(self):
        self.scenario({**NOMINAL, "auth-preselection": artefact("auth_type", "humain", "saml_non_implemente", route="review")})
        self.run_script()
        self.assertEqual(self.result()["main_group"]["recommande"], "Gestion Gaston")  # oidc et forwardauth restent possibles
        self.assertEqual(self.result()["groupe_additionnel"]["propositions"], ["Canada"])

    def test_sans_objet_demande_et_cascade(self):
        self.run_script("--sans-objet", "auth=infra-terraform")
        data = self.result()
        self.assertEqual(data["auth"], {"sans_objet": "infra-terraform"})
        self.assertEqual(data["main_group"], {"sans_objet": "authentification sans objet"})
        self.assertEqual(data["groupe_additionnel"], {"sans_objet": "authentification sans objet"})
        self.assertNotIn("auth-preselection", [c.get("contract") for c in self.calls()])
        self.assertEqual(check(data), [])


class InputTests(Base):
    def assert_rejected(self, *extra: str) -> None:
        before = self.preselection.read_text(encoding="utf-8")
        code, _, err = self.run_script(*extra)
        self.assertEqual(code, 2)
        self.assertIn("laya_preselection", err)
        self.assertEqual(self.preselection.read_text(encoding="utf-8"), before)  # rien d'écrit

    def test_cible_choisie_indisponible_ou_differente_de_la_stack_existante(self):
        self.assert_rejected("--cible", "proxmox")  # SWARM : Docker seul
        self.write_preselection({"cibles": {"actuelle": "proxmox"}, "reseau": NETWORK})
        self.assert_rejected("--cible", "docker-swarm")

    def test_cibles_absentes(self):
        self.write_preselection({"reseau": NETWORK})
        self.assert_rejected()

    def test_preselection_illisible(self):
        self.preselection.write_text("{", encoding="utf-8")
        self.assert_rejected()

    def test_manifeste_invalide(self):
        self.manifest.write_text(json.dumps({"source": LINK, "pages": [{"fichier": "auth.txt", "url": LINK, "decisions": ["inconnue"]}]}), encoding="utf-8")
        self.assert_rejected()

    def test_page_absente(self):
        self.write_manifest([{"fichier": "absente.txt", "url": LINK, "decisions": ["auth"]}])
        self.assert_rejected()

    def test_sans_objet_invalide(self):
        self.assert_rejected("--sans-objet", "auth")
        self.assert_rejected("--sans-objet", "inconnue=raison")

    def test_auth_sans_objet_limite_a_infra_terraform(self):
        for reason in ("autre", "new-stack", "security-patch", "infra-terraform-bis"):
            with self.subTest(reason=reason):
                self.assert_rejected("--sans-objet", f"auth={reason}")
        self.assertEqual(self.calls(), [])  # rien n'a été mesuré

    def test_autres_decisions_sans_objet_libres(self):
        self.run_script("--sans-objet", "database=aucune base", "--sans-objet", "kuma=hors périmètre")
        data = self.result()
        self.assertEqual((data["database"], data["kuma"]), ({"sans_objet": "aucune base"}, {"sans_objet": "hors périmètre"}))

    def test_scripts_de_la_skill_absents(self):
        (self.skill / "laya_journal.py").unlink()
        self.assert_rejected()

    def test_laya_dir_requis(self):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = lp.main(["--preselection", str(self.preselection), "--pages", str(self.manifest), "--task", "t", "--stack", "s"])
        self.assertEqual(code, 2)


class RealEngineTests(Base):
    """Vrais `laya_measure.py` et `laya_journal.py` de la skill, faux serveur HTTP local : la ligne de commande est respectée."""

    def test_passage_complet_avec_le_moteur_de_la_skill(self):
        scores = {"oidc_disponible": 0.95, "postgres_disponible": 0.95}

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:
                body = json.loads(self.rfile.read(int(self.headers["content-length"])))
                answers = {q: {"type": "noul", "noul": scores.get(q, 0.05), "answer_confidence": 0.95} for q in body["questions"]}
                self.send_response(200)
                self.end_headers()
                self.wfile.write(json.dumps({"answers": answers, "usage": {}}).encode())

            def log_message(self, *args: object) -> None:
                pass

        server = HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        (self.root / "auth.txt").write_text("The server supports OpenID Connect (OIDC) login for single sign-on.", encoding="utf-8")
        (self.root / "database.txt").write_text("Requires PostgreSQL 15 as database.", encoding="utf-8")
        for name in ("laya_measure.py", "laya_call.py", "laya_rules.py", "laya_extract.py", "laya_journal.py", "laya_private.py"):
            (self.skill / name).unlink(missing_ok=True)
            (self.skill / name).symlink_to(REAL_SKILL / name)
        env = {"LAYA_BASE_URL": f"http://127.0.0.1:{server.server_port}", "LAYA_DATA_DIR": str(self.root / "prive")}
        with mock.patch.dict(os.environ, env):
            code, trace, _ = self.run_script()
        self.assertEqual(code, 0)
        data = self.result()
        self.assertEqual((data["auth"]["recommande"], data["database"]["recommande"]), ("oidc", "postgres"))
        self.assertEqual(trace["decisions"]["auth"]["journal"], "ok")
        self.assertEqual(trace["decisions"]["database"]["journal"], "ok")
        self.assertEqual(len((self.root / "prive" / "journal.jsonl").read_text().splitlines()), 5)  # une ligne par décision mesurée
        self.assertEqual(check(data), [])


class ContractTests(unittest.TestCase):
    """Les valeurs proposées viennent des contrats, jamais d'une copie dans le script."""

    def contract(self, decision: lp.Decision) -> dict:
        return json.loads(decision.contract.read_text(encoding="utf-8"))

    def test_valeurs_possibles(self):
        self.assertEqual(lp.choices(self.contract(lp.AUTH)), ["oidc", "local", "forwardauth"])
        self.assertEqual(lp.choices(self.contract(lp.DATABASE)), ["postgres", "mysql", "mariadb", "mongodb", "none"])
        self.assertEqual(lp.choices(self.contract(lp.KUMA)), ["FATAL", "ERROR", "WARN", "INFO"])
        self.assertEqual(lp.choices(self.contract(lp.MAIN_GROUP)), ["Gestion Gaston", "Développeurs", "Canada"])
        self.assertEqual(lp.choices(self.contract(lp.VALKEY)), ["true", "false"])

    def test_correspondance_question_valeur_auth(self):
        mapping = lp.question_values(self.contract(lp.AUTH))
        self.assertEqual(mapping["oauth_disponible"], "oidc")
        self.assertEqual(mapping["auth_locale_desactivable"], "forwardauth")
        self.assertNotIn("saml_disponible", mapping)
        self.assertNotIn("ldap_disponible", mapping)

    def test_sections_connues_du_sensor(self):
        from preselection_complete import SECTIONS
        self.assertTrue(set(lp.SECTIONS) <= SECTIONS)


if __name__ == "__main__":
    unittest.main()
