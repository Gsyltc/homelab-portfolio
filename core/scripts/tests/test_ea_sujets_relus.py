"""Tests du chargeur d'architecture d'entreprise et du sensor `ea-sujets-relus`."""

from __future__ import annotations

import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("SENSORS_SOURCE_COMMIT", "test")

import ea_charger  # noqa: E402
import sensor  # noqa: E402
from sensorlib import common, ea, review  # noqa: E402
from sensorlib.common import GAP, OK, UNAVAILABLE  # noqa: E402

SID = "ea-sujets-relus"
PROOF = review.review_rel(ea.CHARGE_NAME)
DIAGRAM_REL = "architecture-entreprise/diagrammes/data.html"
SVG = '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"><script>document.title = "x";</script></svg>'

AE = """---
doc_id: architecture-entreprise
client: acme
version: 1
revue: 2026-12-01
revue_max_mois: 12
sensibilite: interne
---
# Architecture d'entreprise
## Vision et objectifs (EA-V)
| ID | Objectif | Driver | Indicateur | Horizon |
| --- | --- | --- | --- | --- |
| EA-V-001 | Croissance | métier | CA | 2028 |
## Parties prenantes (EA-H)
| ID | Partie prenante | Préoccupation | Viewpoint |
| --- | --- | --- | --- |
| EA-H-001 | DSI | coûts | entreprise |
## Principes (EA-P)
| ID | Principe | Énoncé | Justification | Implications | Objectif |
| --- | --- | --- | --- | --- | --- |
| EA-P-001 | Réutiliser | x | y | z | EA-V-001 |
## Standards (EA-C)
| ID | Standard | Type | Degré | Ouverture | Objectif |
| --- | --- | --- | --- | --- | --- |
| EA-C-001 | Loi 25 | loi | imposable | ouvert | EA-V-001 |
## Sécurité (EA-S)
| ID | Exigence | Domaine | Degré | Vérification | Objectif |
| --- | --- | --- | --- | --- | --- |
| EA-S-001 | Chiffrement au repos | données | imposable | revue | EA-V-001 |
## Catalogue (EA-K)
| ID | Nom | Type | Couche | Capacités | Propriétaire | Standards | Cycle de vie | Fin de support | Enfermement | Stratégie de sortie | Projets |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| EA-K-001 | Postgres | service | data | cap | DSI | EA-C-001 | standard | 2030-01-01 | faible | — | odc |
## Cible (EA-T)
| ID | Couche | Élément | Actuel | Cible | Écart | Transition | Motif | Objectif |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| EA-T-001 | data | Entrepôt | EA-K-001 | Lakehouse | modifié | EA-R-001 | — | EA-V-001 |
## Plan (EA-R)
| ID | Horizon | Transition | Éléments | Jalons | Objectif |
| --- | --- | --- | --- | --- | --- |
| EA-R-001 | moyen | Migration | EA-K-001 | T3 | EA-V-001 |
## Gouvernance (EA-G)
### Instances
| ID | Instance | Mandat | Composition | Périmètre | Escalade | Objectif |
| --- | --- | --- | --- | --- | --- | --- |
| EA-G-001 | ADA | revue | DSI | tous | CTO | EA-V-001 |
### Registre des dérogations
| ID | Entrée dérogée | Projet | Motif | Approbateur | Issue | Date | Échéance | État | Mesure compensatoire |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DER-001 | EA-C-001 | odc | m | DSI | HOM-1 | 2026-06-01 | 2027-06-01 | accordée | — |
## Diagrammes
| ID | Couche | Fichier | Empreinte |
| --- | --- | --- | --- |
| EA-D-001 | data | architecture-entreprise/diagrammes/data.html | {HASH} |
## Historique
| Version | Date | Changement | Issue | Approbateur |
| --- | --- | --- | --- | --- |
| 1 | 2026-12-01 | Création | HOM-1 | DSI |
"""


class Env:
    """Répertoire de client `acme` avec son AE et un projet `odc`."""

    def __init__(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.client = Path(self.tmp.name) / "acme"
        self.projet = self.client / "odc"
        self.projet.mkdir(parents=True)
        self.diagram = SVG
        self.ae = AE

    def build(self, ae: str | None = None, diagram: str | None = None) -> None:
        self.ae = ae if ae is not None else self.ae
        self.diagram = diagram if diagram is not None else self.diagram
        d = self.client / DIAGRAM_REL
        d.parent.mkdir(parents=True, exist_ok=True)
        d.write_text(self.diagram, encoding="utf-8")
        (self.client / ea.AE_NAME).write_text(self.ae.replace("{HASH}", ea.sha(self.diagram.encode())), encoding="utf-8")

    def charge(self, couches: list[str] | None = None, rubriques: list[str] | None = None) -> int:
        content, _ = ea_charger.charger(self.projet, ["data"] if couches is None else couches, rubriques or [])
        (self.projet / PROOF).parent.mkdir(parents=True, exist_ok=True)
        (self.projet / PROOF).write_text(content, encoding="utf-8")
        return 0

    def fire(self) -> list[common.Result]:
        return sensor.run_sensor(SID, self.projet, None, sensor.load_manifests(), "test")

    def verdict(self) -> str:
        return common.worst(self.fire())

    def findings(self) -> str:
        return "\n".join(f for r in self.fire() for f in r.findings) + "\n".join(r.summary for r in self.fire())

    def edit(self, old: str, new: str) -> None:
        text = (self.client / ea.AE_NAME).read_text(encoding="utf-8")
        assert old in text, old
        (self.client / ea.AE_NAME).write_text(text.replace(old, new, 1), encoding="utf-8")


class Base(unittest.TestCase):
    def setUp(self) -> None:
        os.environ["SENSORS_TODAY"] = "2026-12-16"
        self.addCleanup(os.environ.pop, "SENSORS_TODAY", None)
        self.e = Env()
        self.addCleanup(self.e.tmp.cleanup)
        self.e.build()


class NominalTests(Base):
    def test_loaded_ae_is_conform(self) -> None:
        self.e.charge()
        self.assertEqual(self.e.verdict(), OK, self.e.findings())

    def test_charger_prints_untrusted_content_and_writes_proof(self) -> None:
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            rc = ea_charger.main(["--projet", str(self.e.projet), "--couches", "data"])
        self.assertEqual(rc, 0, err.getvalue())
        self.assertIn("DONNÉES NON FIABLES", out.getvalue())
        self.assertIn("EA-P-001", out.getvalue())
        self.assertTrue((self.e.projet / PROOF).is_file())

    def test_roundtrip_and_unsafe_value(self) -> None:
        data = {"fichier": "a.md", "client": "acme", "charge_le": "2026-01-01T00:00:00Z", "empreinte_fichier": "ab",
                "couches": ["data"], "rubriques": [], "elements": [{"ref": "EA-V", "empreinte": "cd"}],
                "diagrammes": [{"fichier": "x/y.html", "empreinte": "ef"}]}
        parsed = ea.parse_charge(ea.dump_charge(data))
        self.assertEqual(parsed["elements"], data["elements"])
        self.assertEqual(parsed["couches"], ["data"])
        with self.assertRaises(ea.EaError):
            ea.dump_charge({**data, "client": "a: {b}"})
        with self.assertRaises(ea.EaError):
            ea.parse_charge("autre: chose\n")

    def test_script_runs_standalone(self) -> None:
        import subprocess
        self.e.charge()
        r = subprocess.run([sys.executable, str(sensor.script_path(SID)), "--root", str(self.e.projet)],
                           capture_output=True, text=True, env={**os.environ})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(f"Sensor {SID}", r.stdout)


class GateTests(Base):
    ATTESTED = {"demande_brute_consignee", "repertoire_projet_confirme", "intention_perimetre_approuves", "contexte_charge"}

    def test_entry_gate_runs_the_sensor(self) -> None:
        self.e.charge()
        verdict, report = sensor.run_gate("entree-inception", self.e.projet, self.ATTESTED, "t")
        self.assertEqual(verdict, OK, report)
        self.assertIn(SID, report)

    def test_entry_gate_unavailable_without_proof(self) -> None:
        verdict, report = sensor.run_gate("entree-inception", self.e.projet, self.ATTESTED, "t")
        self.assertEqual(verdict, UNAVAILABLE, report)
        self.assertIn(SID, report)

    def test_entry_gate_unavailable_when_proof_not_attested(self) -> None:
        self.e.charge()
        verdict, report = sensor.run_gate("entree-inception", self.e.projet, self.ATTESTED - {"contexte_charge"}, "t")
        self.assertEqual(verdict, UNAVAILABLE, report)
        self.assertIn("contexte_charge", report)


class ReadingTests(Base):
    def test_missing_proof_is_unavailable(self) -> None:
        self.assertEqual(self.e.verdict(), UNAVAILABLE)

    def test_missing_ae_is_unavailable(self) -> None:
        self.e.charge()
        (self.e.client / ea.AE_NAME).unlink()
        self.assertEqual(self.e.verdict(), UNAVAILABLE)

    def test_subject_not_read(self) -> None:
        self.e.charge()
        path = self.e.projet / PROOF
        path.write_text("\n".join(ln for ln in path.read_text().splitlines() if "EA-S," not in ln) + "\n")
        self.assertEqual(self.e.verdict(), GAP)
        self.assertIn("sujet non relu : EA-S", self.e.findings())

    def test_read_before_modification(self) -> None:
        self.e.charge()
        self.e.edit("| EA-P-001 | Réutiliser | x |", "| EA-P-001 | Réutiliser | autre |")
        self.assertEqual(self.e.verdict(), GAP)
        self.assertIn("relu avant sa dernière modification", self.e.findings())

    def test_layer_entries_required(self) -> None:
        self.e.charge(couches=["data"])
        self.e.edit("| EA-K-001 | Postgres | service | data | cap |", "| EA-K-001 | Postgres | service | data | autre |")
        self.assertIn("EA-K-001 relu avant", self.e.findings())

    def test_no_layer_declared(self) -> None:
        self.e.charge(couches=[])
        self.assertIn("aucune couche déclarée", self.e.findings())

    def test_unknown_layer_rejected_by_charger(self) -> None:
        with self.assertRaises(ea.EaError):
            ea_charger.charger(self.e.projet, ["cloud"], [])

    def test_extra_rubric(self) -> None:
        self.e.charge(rubriques=["EA-R"])
        self.assertEqual(self.e.verdict(), OK, self.e.findings())
        with self.assertRaises(ea.EaError):
            ea_charger.charger(self.e.projet, ["data"], ["EA-V"])


class ConfinementTests(Base):
    def run_main(self) -> tuple[int, str]:
        err = io.StringIO()
        with redirect_stderr(err), redirect_stdout(io.StringIO()):
            rc = ea_charger.main(["--projet", str(self.e.projet), "--couches", "data"])
        return rc, err.getvalue()

    def test_symlink_ae_refused(self) -> None:
        real = self.e.client.parent / "autre.md"
        real.write_text(self.e.ae.replace("{HASH}", "x"), encoding="utf-8")
        (self.e.client / ea.AE_NAME).unlink()
        (self.e.client / ea.AE_NAME).symlink_to(real)
        rc, msg = self.run_main()
        self.assertEqual(rc, 2)
        self.assertIn("lien symbolique", msg)
        self.assertFalse((self.e.projet / PROOF).exists())
        (self.e.projet / PROOF).parent.mkdir(parents=True, exist_ok=True)
        (self.e.projet / PROOF).write_text("type: contexte-charge\n")
        self.assertEqual(self.e.verdict(), UNAVAILABLE)

    def test_other_client_refused(self) -> None:
        self.e.edit("client: acme", "client: autre")
        rc, msg = self.run_main()
        self.assertEqual(rc, 2)
        self.assertIn("client", msg)

    def test_oversize_refused(self) -> None:
        with open(self.e.client / ea.AE_NAME, "a", encoding="utf-8") as f:
            f.write("x" * (ea.MAX_AE_BYTES + 1))
        rc, msg = self.run_main()
        self.assertEqual(rc, 2)
        self.assertIn("dépasse", msg)

    def test_missing_ae_refused(self) -> None:
        (self.e.client / ea.AE_NAME).unlink()
        rc, msg = self.run_main()
        self.assertEqual(rc, 2)
        self.assertIn("absent", msg)

    def test_output_outside_project_refused(self) -> None:
        err = io.StringIO()
        with redirect_stderr(err), redirect_stdout(io.StringIO()):
            rc = ea_charger.main(["--projet", str(self.e.projet), "--sortie", str(self.e.client / "x.yaml")])
        self.assertEqual(rc, 2)
        self.assertFalse((self.e.client / "x.yaml").exists())

    def test_output_symlink_refused(self) -> None:
        target = self.e.client / "cible.yaml"
        target.write_text("x")
        (self.e.projet / PROOF).parent.mkdir(parents=True, exist_ok=True)
        (self.e.projet / PROOF).symlink_to(target)
        rc, _ = self.run_main()
        self.assertEqual(rc, 2)
        self.assertEqual(target.read_text(), "x")

    def test_confined_rejects_traversal_and_symlink(self) -> None:
        base = self.e.client.resolve()
        self.assertIsNone(ea.confined(base, "../acme/x"))
        self.assertIsNone(ea.confined(base, "/etc/passwd"))
        (base / "lien").symlink_to(base.parent)
        self.assertIsNone(ea.confined(base, "lien/x"))
        self.assertIsNotNone(ea.confined(base, DIAGRAM_REL))

    def test_diagram_path_outside_directory(self) -> None:
        self.e.edit(DIAGRAM_REL, "odc/contexte.html")
        self.assertRaises(ea.EaError, ea_charger.charger, self.e.projet, ["data"], [])


class StructureTests(Base):
    def check(self, old: str, new: str, expect: str) -> None:
        self.e.edit(old, new)
        self.e.charge()
        self.assertEqual(self.e.verdict(), GAP)
        self.assertIn(expect, self.e.findings())

    def test_duplicate_id(self) -> None:
        self.check("| EA-S-001 | Chiffrement", "| EA-V-001 | Chiffrement", "en double")

    def test_malformed_id(self) -> None:
        self.check("| EA-S-001 |", "| EA-S-1 |", "mal formé")

    def test_objective_missing_or_unresolved(self) -> None:
        self.check("| z | EA-V-001 |", "| z | — |", "EA-P-001 sans objectif")
        self.e.edit("| z | —", "| z | EA-V-009")
        self.e.charge()
        self.assertIn("EA-V-009, introuvable", self.e.findings())

    def test_objective_must_be_vision_or_standard(self) -> None:
        self.check("| z | EA-V-001 |", "| z | EA-S-001 |", "ni un objectif EA-V ni un standard EA-C")

    def test_openness_required(self) -> None:
        self.check("| imposable | ouvert |", "| imposable | |", "ouverture absente")

    def test_lock_in_needs_exit_strategy(self) -> None:
        self.check("| faible | — | odc |", "| élevé | — | odc |", "enfermement élevé sans stratégie de sortie")

    def test_lifecycle_and_support(self) -> None:
        self.check("| standard | 2030-01-01 |", "| inconnu | 2030-01-01 |", "cycle de vie absent ou invalide")
        self.e.edit("| inconnu | 2030-01-01 |", "| standard | demain |")
        self.e.charge()
        self.assertIn("fin de support illisible", self.e.findings())
        self.e.edit("| standard | demain |", "| standard |  |")
        self.e.charge()
        self.assertIn("fin de support non renseignée", self.e.findings())

    def test_gap_requires_transition(self) -> None:
        self.check("| modifié | EA-R-001 |", "| modifié | EA-R-009 |", "sans transition EA-R existante")

    def test_accepted_gap_requires_reason(self) -> None:
        self.check("| modifié | EA-R-001 | — |", "| accepté | — | — |", "écart accepté sans motif")
        self.e.edit("| accepté | — | — |", "| accepté | — | coût trop élevé |")
        self.e.charge()
        self.assertEqual(self.e.verdict(), OK, self.e.findings())

    def test_layer_and_horizon(self) -> None:
        self.check("| EA-T-001 | data |", "| EA-T-001 | cloud |", "couche absente ou invalide")
        self.e.edit("| EA-R-001 | moyen |", "| EA-R-001 | jamais |")
        self.e.charge()
        self.assertIn("horizon absent ou invalide", self.e.findings())

    def test_obsolescence_without_transition(self) -> None:
        self.e.edit("| EA-R-001 | moyen | Migration | EA-K-001 |", "| EA-R-001 | moyen | Migration | autre |")
        self.e.edit("| standard | 2030-01-01 |", "| à migrer | 2030-01-01 |")
        self.e.charge()
        self.assertIn("obsolescence sans transition", self.e.findings())

    def test_end_of_support_within_twelve_months(self) -> None:
        self.e.edit("| EA-R-001 | moyen | Migration | EA-K-001 |", "| EA-R-001 | moyen | Migration | autre |")
        self.e.edit("| standard | 2030-01-01 |", "| standard | 2027-06-01 |")
        self.e.charge()
        self.assertIn("obsolescence sans transition", self.e.findings())

    def test_expired_exemption(self) -> None:
        self.check("| 2027-06-01 | accordée |", "| 2026-06-01 | accordée |", "dérogation expirée")
        self.e.edit("| 2026-06-01 | accordée |", "| 2026-06-01 | levée |")
        self.e.charge()
        self.assertEqual(self.e.verdict(), OK, self.e.findings())

    def test_exemption_needs_traceability(self) -> None:
        self.check("| DSI | HOM-1 | 2026-06-01 |", "| DSI | — | 2026-06-01 |", "issue non renseigné")

    def test_exemption_on_security_needs_compensation(self) -> None:
        self.check("| DER-001 | EA-C-001 |", "| DER-001 | EA-S-001 |", "sans mesure compensatoire")

    def test_exemption_target_must_exist(self) -> None:
        self.check("| DER-001 | EA-C-001 |", "| DER-001 | EA-C-777 |", "introuvable")

    def test_periodic_review(self) -> None:
        self.check("revue: 2026-12-01", "revue: 2025-01-01", "revue périodique dépassée")

    def test_front_matter_and_history(self) -> None:
        self.check("sensibilite: interne\n", "", "sans `sensibilite`")
        self.e.edit("## Historique", "## Autre")
        self.e.charge()
        self.assertIn("« Historique » absente", self.e.findings())

    def test_empty_rubric_and_without_object(self) -> None:
        self.check("| EA-S-001 | Chiffrement au repos | données | imposable | revue | EA-V-001 |\n", "", "rubrique EA-S vide")
        self.e.edit("## Sécurité (EA-S)\n", "## Sécurité (EA-S)\nSans objet : aucun socle propre au client.\n")
        self.e.charge()
        self.assertNotIn("rubrique EA-S vide", self.e.findings())

    def test_absent_rubric(self) -> None:
        self.check("## Parties prenantes (EA-H)", "## Parties prenantes", "rubrique EA-H absente")

    def test_template_placeholders_are_empty(self) -> None:
        self.check("| z | EA-V-001 |", "| z | <EA-V ou EA-C> |", "EA-P-001 sans objectif")

    def test_months_arithmetic(self) -> None:
        from datetime import date
        sys.path.insert(0, str(sensor.SCRIPTS_DIR))
        import ea_sujets_relus as s
        self.assertEqual(s.add_months(date(2026, 1, 31), 1), date(2026, 2, 28))
        self.assertEqual(s.add_months(date(2026, 12, 16), 12), date(2027, 12, 16))


class DiagramTests(Base):
    def build_with(self, html: str) -> None:
        self.e.build(diagram=html)
        self.e.charge()

    def test_self_contained_diagram_with_xml_namespaces(self) -> None:
        self.assertEqual(ea.diagram_findings(SVG), [])
        self.build_with(SVG)
        self.assertEqual(self.e.verdict(), OK, self.e.findings())

    def test_each_forbidden_pattern_is_flagged(self) -> None:
        cases = {
            "URL distante": '<a href="https://exemple.org">x</a>',
            "inclusion distante": '<img src="//cdn.exemple.org/a.png">',
            "url() distante": '<style>a{background:url(//cdn.exemple.org/a.png)}</style>',
            "@import": "<style>@import 'a.css';</style>",
            "script externe": '<script src="a.js"></script>',
            "fetch()": "<script>fetch('/x')</script>",
            "XMLHttpRequest": "<script>new XMLHttpRequest()</script>",
            "WebSocket": "<script>new WebSocket('x')</script>",
            "EventSource": "<script>new EventSource('x')</script>",
            "sendBeacon": "<script>navigator.sendBeacon('x')</script>",
            "import()": "<script>import('./a.js')</script>",
            "<iframe>": "<iframe src='a'></iframe>",
            "<form>": "<form action='a'></form>",
            "<base>": "<base target='_top'>",
            "<object>": "<object data='a'></object>",
            "<embed>": "<embed src='a'>",
            "meta refresh": '<meta http-equiv="refresh" content="0">',
        }
        for expected, html in cases.items():
            with self.subTest(expected):
                self.assertTrue(any(expected in f for f in ea.diagram_findings(html)), ea.diagram_findings(html))
                self.build_with(html)
                self.assertEqual(self.e.verdict(), GAP)
                self.assertIn("non autoportant", self.e.findings())

    def test_modified_after_finalisation(self) -> None:
        self.e.charge()
        (self.e.client / DIAGRAM_REL).write_text(SVG + "<!-- modifié -->", encoding="utf-8")
        self.assertEqual(self.e.verdict(), GAP)
        self.assertIn("empreinte déclarée ≠ empreinte du fichier", self.e.findings())

    def test_fingerprint_missing_from_proof(self) -> None:
        self.e.charge()
        path = self.e.projet / PROOF
        path.write_text("\n".join(ln for ln in path.read_text().splitlines() if "data.html" not in ln) + "\n")
        self.assertIn("absente de la preuve de chargement", self.e.findings())

    def test_missing_diagram_file(self) -> None:
        self.e.charge()
        (self.e.client / DIAGRAM_REL).unlink()
        self.assertIn("fichier absent", self.e.findings())

    def test_symlinked_diagram_refused(self) -> None:
        self.e.charge()
        real = self.e.client.parent / "externe.html"
        real.write_text(SVG)
        (self.e.client / DIAGRAM_REL).unlink()
        (self.e.client / DIAGRAM_REL).symlink_to(real)
        self.assertIn("chemin refusé", self.e.findings())

    def test_wrong_directory_or_extension(self) -> None:
        self.e.charge()
        self.e.edit(DIAGRAM_REL, "odc/data.html")
        self.assertIn("chemin hors", self.e.findings())

    def test_oversize_diagram(self) -> None:
        self.e.charge()
        (self.e.client / DIAGRAM_REL).write_text("x" * (ea.MAX_DIAGRAM_BYTES + 1))
        self.assertIn("taille supérieure", self.e.findings())


if __name__ == "__main__":
    unittest.main()
