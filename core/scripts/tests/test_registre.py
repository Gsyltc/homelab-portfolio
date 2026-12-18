"""Tests du registre des besoins et exigences : chargeur, sensors `traceability` et `contexte-solution`."""

from __future__ import annotations

import io
import os
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
os.environ.setdefault("SENSORS_SOURCE_COMMIT", "test")

import registre_charger  # noqa: E402
import sensor  # noqa: E402
from sensorlib import common, ea, registre, review  # noqa: E402
from sensorlib.common import GAP, OK, UNAVAILABLE  # noqa: E402
from test_ea_sujets_relus import Env  # noqa: E402

TRACE, CTX = "traceability", "contexte-solution"
REG_REL = registre.REGISTRE_REL
COUV_REL = review.review_rel(registre.COUVERTURE_NAME, "HOM-1")
PROOF_REL = review.review_rel(registre.CHARGE_NAME, "HOM-1")

HEAD = """---
doc_id: das-03-besoins-affaires
theme: Besoins
domaine: [affaires]
sujets:
  - Registre des besoins et exigences
  - Matrice de traçabilité
types_presentation: [entreprise]
sensibilite: interne
togaf_layer: business
ordre_presentation: 3
---
## Registre des besoins et exigences

| ID | Type | Intitulé | Énoncé | Parent | MoSCoW | Domaine | Statut | Issue d'origine |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
"""
ROWS = """| BA-001 | BA | Commander | Le client commande | | Must | affaires | actif | HOM-1 |
| EX-001 | EX | Chiffrer | Le système SHALL chiffrer | BA-001 | Must | securite | actif | HOM-1 |
"""
MATRIX_HEAD = """
## Matrice de traçabilité

| Besoin / exigence | Spécifications liées | Solution (une ligne) et ADR liés | Chapitres et paragraphes | Architecture d'entreprise (EA-…) | Couvert |
| --- | --- | --- | --- | --- | --- |
"""
MATRIX_ROW = "| BA-001 / EX-001 | `openspec/specs/cmd/spec.md` | Chiffrement au repos ; ADR-0001 | [Sécurité](11-securite.md#securite-applicative) | EA-C-001 | oui |\n"


class Proj(Env):
    """Projet `acme/odc` avec architecture d'entreprise, registre, ADR, spécification et documentation."""

    def setup_registre(self, rows: str = ROWS, matrix: str = MATRIX_ROW, adr_status: str = "Accepted") -> None:
        self.build()
        self.write(REG_REL, HEAD + rows + MATRIX_HEAD + matrix)
        self.write("decisions/0001-chiffrement.md", f"# Chiffrement\n\n## Status\n\n{adr_status}\n\nCouvre EX-001.\n")
        self.write("openspec/specs/cmd/spec.md", "# cmd\n")
        self.write("documentation/11-securite.md", "# Sécurité\n\n## Sécurité applicative\n\ntexte\n")

    def write(self, rel: str, content: str) -> None:
        p = self.projet / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")

    def edit_reg(self, old: str, new: str) -> None:
        text = (self.projet / REG_REL).read_text(encoding="utf-8")
        assert old in text, old
        (self.projet / REG_REL).write_text(text.replace(old, new, 1), encoding="utf-8")

    def run_sensor(self, sid: str, paths: list[str] | None = None) -> list[common.Result]:
        return sensor.run_sensor(sid, self.projet, paths, sensor.load_manifests(), "test")

    def verdict(self, sid: str = TRACE, paths: list[str] | None = None) -> str:  # type: ignore[override]
        return common.worst(self.run_sensor(sid, paths))

    def findings(self, sid: str = TRACE, paths: list[str] | None = None) -> str:  # type: ignore[override]
        rs = self.run_sensor(sid, paths)
        return "\n".join(f for r in rs for f in r.findings) + "\n" + "\n".join(r.summary for r in rs)


class Base(unittest.TestCase):
    def setUp(self) -> None:
        self.e = Proj()
        self.addCleanup(self.e.tmp.cleanup)
        self.e.setup_registre()


class TraceabilityTests(Base):
    def test_complete_chain_is_conform_with_counts(self) -> None:
        self.assertEqual(self.e.verdict(), OK, self.e.findings())
        self.assertIn("affaires 1/1", self.e.findings())
        self.assertIn("securite 1/1", self.e.findings())

    def test_missing_registre_is_unavailable(self) -> None:
        (self.e.projet / REG_REL).unlink()
        self.assertEqual(self.e.verdict(), UNAVAILABLE)

    def test_empty_registre_is_unavailable(self) -> None:
        self.e.setup_registre(rows="", matrix="")
        self.assertEqual(self.e.verdict(), UNAVAILABLE)

    def test_symlinked_registre_refused(self) -> None:
        real = self.e.client / "externe.md"
        real.write_text("x")
        (self.e.projet / REG_REL).unlink()
        (self.e.projet / REG_REL).symlink_to(real)
        self.assertEqual(self.e.verdict(), UNAVAILABLE)

    def test_oversize_registre_refused(self) -> None:
        with open(self.e.projet / REG_REL, "a", encoding="utf-8") as f:
            f.write("x" * (registre.MAX_BYTES + 1))
        self.assertEqual(self.e.verdict(), UNAVAILABLE)

    def test_duplicate_identifier(self) -> None:
        self.e.setup_registre(rows=ROWS + ROWS.splitlines()[1] + "\n")
        self.assertIn("EX-001 : identifiant dupliqué", self.e.findings())

    def test_moscow_and_domain_and_status_invalid(self) -> None:
        self.e.edit_reg("| Must | securite | actif |", "| Peut-être | cyber | ancien |")
        f = self.e.findings()
        self.assertEqual(self.e.verdict(), GAP)
        self.assertIn("priorité MoSCoW absente ou invalide", f)
        self.assertIn("domaine absent ou invalide", f)
        self.assertIn("statut absent ou invalide", f)

    def test_exigence_without_parent_and_besoin_without_exigence(self) -> None:
        self.e.edit_reg("| BA-001 | Must | securite |", "|  | Must | securite |")
        self.assertIn("exigence sans besoin amont", self.e.findings())
        self.e.setup_registre(rows=ROWS.splitlines()[0] + "\n", matrix="")
        self.assertIn("besoin sans exigence active", self.e.findings())

    def test_unknown_parent(self) -> None:
        self.e.edit_reg("| BA-001 | Must | securite |", "| BA-009 | Must | securite |")
        self.assertIn("parent BA-009 inconnu", self.e.findings())

    def test_type_must_match_prefix(self) -> None:
        self.e.edit_reg("| EX-001 | EX |", "| EX-001 | BA |")
        self.assertIn("type « BA » ≠ EX", self.e.findings())

    def test_adr_not_accepted(self) -> None:
        self.e.setup_registre(adr_status="Proposed")
        self.assertEqual(self.e.verdict(), GAP)
        self.assertIn("ADR-0001 non `Accepted`", self.e.findings())

    def test_unknown_adr(self) -> None:
        self.e.edit_reg("ADR-0001", "ADR-0042")
        self.assertIn("ADR-0042 introuvable", self.e.findings())

    def test_solution_without_adr_or_section(self) -> None:
        self.e.edit_reg("Chiffrement au repos ; ADR-0001 | [Sécurité](11-securite.md#securite-applicative)", "Chiffrement | ")
        self.assertIn("ni à un ADR `Accepted` ni à une section", self.e.findings())

    def test_accepted_adr_alone_is_enough(self) -> None:
        self.e.edit_reg("[Sécurité](11-securite.md#securite-applicative)", "")
        self.assertEqual(self.e.verdict(), OK, self.e.findings())

    def test_section_alone_is_enough(self) -> None:
        self.e.edit_reg("; ADR-0001", "")
        self.assertEqual(self.e.verdict(), OK, self.e.findings())

    def test_unresolved_chapter_file_and_anchor(self) -> None:
        self.e.edit_reg("11-securite.md#securite-applicative", "99-absent.md#x")
        self.assertIn("fichier introuvable : 99-absent.md", self.e.findings())
        self.e.edit_reg("99-absent.md#x", "11-securite.md#autre")
        self.assertIn("ancre introuvable", self.e.findings())

    def test_structurizr_anchor_is_unverifiable_not_gap(self) -> None:
        self.e.edit_reg("[Sécurité](11-securite.md#securite-applicative)", "[API](documentation/Talent%20Match#api)")
        self.assertEqual(self.e.verdict(), OK, self.e.findings())
        self.assertIn("1 lien(s) Structurizr non vérifiable(s)", self.e.findings())

    def test_external_link_refused(self) -> None:
        self.e.edit_reg("[Sécurité](11-securite.md#securite-applicative)", "[x](https://exemple.org/a)")
        self.assertIn("lien externe non admis", self.e.findings())

    def test_spec_missing_and_not_applicable(self) -> None:
        self.e.edit_reg("`openspec/specs/cmd/spec.md`", "`openspec/specs/absente/spec.md`")
        self.assertIn("spécification introuvable", self.e.findings())
        self.e.edit_reg("`openspec/specs/absente/spec.md`", "Sans objet")
        self.assertEqual(self.e.verdict(), OK, self.e.findings())
        self.e.edit_reg("Sans objet", "")
        self.assertIn("spécification absente", self.e.findings())

    def test_spec_path_traversal_refused(self) -> None:
        self.e.edit_reg("`openspec/specs/cmd/spec.md`", "`openspec/../../etc/passwd`")
        self.assertIn("spécification introuvable", self.e.findings())

    def test_unknown_ea_reference(self) -> None:
        self.e.edit_reg("| EA-C-001 |", "| EA-C-099 |")
        self.assertIn("EA-C-099 absent de l'architecture d'entreprise", self.e.findings())

    def test_ea_cell_may_be_empty(self) -> None:
        self.e.edit_reg("| EA-C-001 |", "|  |")
        self.assertEqual(self.e.verdict(), OK, self.e.findings())

    def test_ea_unreadable_blocks_references(self) -> None:
        (self.e.client / ea.AE_NAME).unlink()
        self.assertIn("non vérifiable : architecture d'entreprise illisible", self.e.findings())

    def test_declared_covered_must_match(self) -> None:
        self.e.edit_reg("| EA-C-001 | oui |", "| EA-C-001 | non |")
        self.assertIn("ligne complète mais « Couvert » ≠ oui", self.e.findings())
        self.e.edit_reg("| EA-C-001 | non |", "| EA-C-099 | oui |")
        self.assertIn("« Couvert : oui » alors que la ligne est incomplète", self.e.findings())

    def test_exigence_without_row_gap_only_in_gate_sweep(self) -> None:
        self.e.setup_registre(matrix="")
        self.assertIn("aucune ligne de matrice", self.e.findings(paths=None))
        self.assertEqual(self.e.verdict(paths=[REG_REL]), OK, self.e.findings(paths=[REG_REL]))
        self.assertIn("affaires 0/1", self.e.findings(paths=[REG_REL]))

    def test_one_row_per_exigence_and_unknown_ids(self) -> None:
        self.e.setup_registre(matrix=MATRIX_ROW + MATRIX_ROW + "| EX-099 | x | y | | | non |\n| BA-001 | x | y | | | non |\n")
        f = self.e.findings()
        self.assertIn("EX-001 : 2 lignes de matrice", f)
        self.assertIn("identifiant inconnu du registre : EX-099", f)
        self.assertIn("aucune exigence (une ligne par exigence)", f)

    def test_wont_and_retired_are_out_of_denominator(self) -> None:
        extra = ("| EX-002 | EX | Peut-être | x | BA-001 | Won't | solution | actif | HOM-1 |\n"
                 "| EX-003 | EX | Ancien | x | BA-001 | Must | solution | retiré | HOM-1 |\n")
        self.e.setup_registre(rows=ROWS + extra)
        self.assertEqual(self.e.verdict(), OK, self.e.findings())
        self.assertIn("affaires 1/1", self.e.findings())
        self.assertNotIn("solution", self.e.findings().split("couverts / total")[-1])

    def test_besoin_covered_only_when_all_exigences_are(self) -> None:
        extra = "| EX-002 | EX | Journaliser | x | BA-001 | Should | technologique | actif | HOM-1 |\n"
        self.e.setup_registre(rows=ROWS + extra)
        f = self.e.findings(paths=None)
        self.assertIn("EX-002 : aucune ligne de matrice", f)
        self.assertIn("affaires 0/1", f)
        self.assertIn("technologique 0/1", f)
        self.assertIn("securite 1/1", f)

    def test_modified_status_counts_as_active(self) -> None:
        self.e.edit_reg("| securite | actif |", "| securite | modifié |")
        self.assertIn("securite 1/1", self.e.findings())

    def test_orphan_accepted_decision(self) -> None:
        self.e.write("decisions/0002-autre.md", "# Autre\n\n## Status\n\nAccepted\n\nSans lien.\n")
        self.assertIn("decisions/0002-autre.md : décision sans besoin ni exigence amont", self.e.findings())
        self.e.write("decisions/0002-autre.md", "# Autre\n\n## Status\n\nAccepted\n\nCouvre EX-001.\n")
        self.assertEqual(self.e.verdict(), OK, self.e.findings())

    def test_template_placeholders_are_ignored(self) -> None:
        self.e.setup_registre(rows="| BA-nnn | BA | <intitulé> | | | | | | |\n", matrix="| EX-nnn | | | | | |\n")
        self.assertEqual(self.e.verdict(), UNAVAILABLE)


class ChargerTests(Base):
    def run_main(self, *args: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            rc = registre_charger.main(["--projet", str(self.e.projet), *args])
        return rc, out.getvalue(), err.getvalue()

    def test_index_only(self) -> None:
        rc, out, err = self.run_main("--issue", "HOM-1")
        self.assertEqual(rc, 0, err)
        self.assertIn("DONNÉES NON FIABLES", out)
        self.assertIn("BA-001 | BA | Commander | must | affaires | actif", out)
        self.assertNotIn("Entrées touchées", out)
        proof = registre.parse_flow((self.e.projet / PROOF_REL).read_text(), "contexte-registre")
        self.assertEqual(proof["touchees"], [])
        self.assertEqual(proof["elements"], [])

    def test_touched_entries_and_neighbours_are_loaded(self) -> None:
        extra = "| EX-002 | EX | Journaliser | x | BA-001 | Should | technologique | actif | HOM-1 |\n"
        self.e.setup_registre(rows=ROWS + extra)
        rc, out, err = self.run_main("--entrees", "EX-002", "--issue", "HOM-1")
        self.assertEqual(rc, 0, err)
        proof = registre.parse_flow((self.e.projet / PROOF_REL).read_text(), "contexte-registre")
        self.assertEqual(proof["touchees"], ["EX-002"])
        self.assertEqual([e["ref"] for e in proof["elements"]], ["EX-002", "BA-001"])  # voisine = parent ; EX-001 à deux sauts
        self.assertIn("Entrées touchées et voisines", out)

    def test_unknown_identifier_refused(self) -> None:
        rc, _, err = self.run_main("--entrees", "EX-099")
        self.assertEqual(rc, 2)
        self.assertIn("identifiant inconnu", err)
        self.assertFalse((self.e.projet / review.REVIEW_DIR).exists())

    def test_missing_registre_refused(self) -> None:
        (self.e.projet / REG_REL).unlink()
        rc, _, err = self.run_main()
        self.assertEqual(rc, 2)
        self.assertIn("absent", err)

    def test_symlinked_registre_refused(self) -> None:
        real = self.e.client / "externe.md"
        real.write_text("x")
        (self.e.projet / REG_REL).unlink()
        (self.e.projet / REG_REL).symlink_to(real)
        rc, _, err = self.run_main()
        self.assertEqual(rc, 2)
        self.assertIn("lien symbolique", err)

    def test_oversize_refused(self) -> None:
        with open(self.e.projet / REG_REL, "a", encoding="utf-8") as f:
            f.write("x" * (registre.MAX_BYTES + 1))
        rc, _, err = self.run_main()
        self.assertEqual(rc, 2)
        self.assertIn("dépasse", err)

    def test_output_outside_review_dir_refused(self) -> None:
        rc, _, err = self.run_main("--sortie", str(self.e.projet / "documentation" / "x.yaml"))
        self.assertEqual(rc, 2)
        self.assertIn(review.REVIEW_DIR, err)
        self.assertFalse((self.e.projet / "documentation" / "x.yaml").exists())

    def test_symlinked_review_dir_refused(self) -> None:
        (self.e.client / "ailleurs").mkdir()
        (self.e.projet / review.REVIEW_DIR).symlink_to(self.e.client / "ailleurs")
        rc, _, err = self.run_main()
        self.assertEqual(rc, 2)
        self.assertIn("lien symbolique", err)
        self.assertEqual(list((self.e.client / "ailleurs").iterdir()), [])

    def test_output_symlink_refused(self) -> None:
        target = self.e.client / "cible.yaml"
        target.write_text("x")
        link = self.e.projet / review.review_rel(registre.CHARGE_NAME)
        link.parent.mkdir(parents=True)
        link.symlink_to(target)
        rc, _, _ = self.run_main()
        self.assertEqual(rc, 2)
        self.assertEqual(target.read_text(), "x")

    def test_issue_identifier_is_bounded(self) -> None:
        for bad in ("../x", "a/b", "", "x" * 80, ".caché"):
            rc, _, err = self.run_main("--issue", bad)
            self.assertEqual(rc, 2, bad)

    def test_default_issue_directory(self) -> None:
        rc, _, err = self.run_main()
        self.assertEqual(rc, 0, err)
        self.assertTrue((self.e.projet / review.review_rel(registre.CHARGE_NAME)).is_file())

    def test_unsafe_value_refused(self) -> None:
        with self.assertRaises(registre.RegistreError):
            registre.dump_charge({"fichier": "a,b", "issue": "x", "charge_le": "t", "empreinte_fichier": "e",
                                  "empreinte_index": "i", "touchees": [], "elements": []})


class ContexteSolutionTests(Base):
    COUV = """type: couverture-solution
issue: HOM-1
touchees: [EX-001]
entrees:
  - {id: BA-001, issue: couverte}
  - {id: EX-001, issue: couverte}
conformite:
  - {ref: EA-P-001, verdict: conforme}
  - {ref: EA-C-001, verdict: conforme}
solution:
  reutilisation: reutilise
  enfermement: faible
  obsolescence: aucune
"""

    def setUp(self) -> None:
        super().setUp()
        self.load("EX-001")
        self.e.write(COUV_REL, self.COUV)

    def load(self, entrees: str) -> None:
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(registre_charger.main(["--projet", str(self.e.projet), "--entrees", entrees, "--issue", "HOM-1"]), 0)

    def edit_couv(self, old: str, new: str) -> None:
        p = self.e.projet / COUV_REL
        text = p.read_text(encoding="utf-8")
        assert old in text, old
        p.write_text(text.replace(old, new, 1), encoding="utf-8")

    def v(self) -> str:
        return self.e.verdict(CTX)

    def f(self) -> str:
        return self.e.findings(CTX)

    def test_nominal(self) -> None:
        self.assertEqual(self.v(), OK, self.f())

    def test_missing_couverture_is_unavailable(self) -> None:
        (self.e.projet / COUV_REL).unlink()
        self.assertEqual(self.v(), UNAVAILABLE)

    def test_missing_proof_is_unavailable(self) -> None:
        (self.e.projet / PROOF_REL).unlink()
        self.assertEqual(self.v(), UNAVAILABLE)
        self.assertIn("aucun chargement prouvé", self.f())

    def test_missing_registre_or_ae_is_unavailable(self) -> None:
        (self.e.client / ea.AE_NAME).unlink()
        self.assertEqual(self.v(), UNAVAILABLE)
        self.e.build()
        (self.e.projet / REG_REL).unlink()
        self.assertEqual(self.v(), UNAVAILABLE)

    def test_unreadable_files_are_unavailable(self) -> None:
        self.e.write(COUV_REL, "n'importe quoi\n")
        self.assertEqual(self.v(), UNAVAILABLE)
        self.e.write(COUV_REL, self.COUV)
        self.e.write(PROOF_REL, "type: contexte-registre\nligne\n")
        self.assertEqual(self.v(), UNAVAILABLE)

    def test_touched_not_loaded(self) -> None:
        self.load("BA-001")
        self.edit_couv("touchees: [EX-001]", "touchees: [EX-001, BA-001]")
        self.assertIn("entrées touchées de la preuve ≠", self.f())

    def test_neighbour_not_loaded(self) -> None:
        p = self.e.projet / PROOF_REL
        p.write_text("\n".join(ln for ln in p.read_text().splitlines() if "BA-001" not in ln) + "\n")
        self.assertEqual(self.v(), GAP)
        self.assertIn("contexte : BA-001 (voisine d'une entrée touchée) non chargée", self.f())

    def test_stale_fingerprint(self) -> None:
        self.e.edit_reg("Le système SHALL chiffrer", "Le système SHALL chiffrer et signer")
        self.assertIn("contexte : EX-001 relue avant sa dernière modification", self.f())

    def test_loaded_but_removed_from_registre(self) -> None:
        self.e.setup_registre(rows=ROWS.splitlines()[0] + "\n", matrix="")
        self.assertIn("EX-001 chargée mais absente du registre actuel", self.f())

    def test_identifier_cited_must_exist_and_be_loaded(self) -> None:
        self.edit_couv("  - {id: EX-001, issue: couverte}", "  - {id: EX-001, issue: couverte}\n  - {id: EX-099, issue: couverte}")
        self.assertIn("EX-099 cité mais inexistant", self.f())
        self.e.edit_reg("| EX-001 | EX |", "| EX-005 | EX | Autre | x | BA-001 | Must | solution | actif | HOM-1 |\n| EX-001 | EX |")
        self.edit_couv("  - {id: EX-099, issue: couverte}", "  - {id: EX-005, issue: couverte}")
        self.assertIn("EX-005 cité mais non chargé", self.f())

    def test_touched_must_exist(self) -> None:
        self.edit_couv("touchees: [EX-001]", "touchees: [EX-001, EX-077]")
        self.assertIn("EX-077 touchée mais inexistante", self.f())

    def test_each_loaded_entry_needs_an_issue(self) -> None:
        self.edit_couv("  - {id: BA-001, issue: couverte}\n", "")
        self.assertIn("BA-001 chargée sans issue", self.f())

    def test_issue_value_validated(self) -> None:
        self.edit_couv("{id: EX-001, issue: couverte}", "{id: EX-001, issue: reportee}")
        self.assertIn("issue « reportee » invalide", self.f())

    def test_every_principle_and_imposable_standard_needs_a_verdict(self) -> None:
        self.edit_couv("  - {ref: EA-P-001, verdict: conforme}\n  - {ref: EA-C-001, verdict: conforme}\n", "")
        f = self.f()
        self.assertIn("EA-P-001 imposable sans verdict", f)
        self.assertIn("EA-C-001 imposable sans verdict", f)

    def test_negotiable_standard_needs_no_verdict(self) -> None:
        self.e.edit("| EA-C-001 | Loi 25 | loi | imposable |", "| EA-C-001 | Loi 25 | loi | négociable |")
        self.edit_couv("  - {ref: EA-C-001, verdict: conforme}\n", "")
        self.assertEqual(self.v(), OK, self.f())

    def test_verdict_validated_and_reference_exists(self) -> None:
        self.edit_couv("{ref: EA-P-001, verdict: conforme}", "{ref: EA-P-001, verdict: peut-etre}")
        self.assertIn("verdict « peut-etre » invalide", self.f())
        self.edit_couv("{ref: EA-P-001, verdict: peut-etre}", "{ref: EA-P-099, verdict: conforme}")
        self.assertIn("EA-P-099 cité mais absent de l'architecture d'entreprise", self.f())

    def test_derogation_needs_existing_der(self) -> None:
        self.edit_couv("{ref: EA-C-001, verdict: conforme}", "{ref: EA-C-001, verdict: derogation}")
        self.assertIn("dérogation sans registre DER-nnn existant", self.f())
        self.edit_couv("{ref: EA-C-001, verdict: derogation}", "{ref: EA-C-001, verdict: derogation, der: DER-001}")
        self.assertEqual(self.v(), OK, self.f())

    def test_solution_block_required_and_validated(self) -> None:
        self.edit_couv("solution:\n  reutilisation: reutilise\n  enfermement: faible\n  obsolescence: aucune\n", "")
        self.assertIn("bloc `solution` absent", self.f())
        self.edit_couv("conformite:", "solution:\n  reutilisation: copie\n  enfermement: total\nconformite:")
        f = self.f()
        self.assertIn("reutilisation « copie » invalide", f)
        self.assertIn("enfermement « total » invalide", f)
        self.assertIn("obsolescence absente", f)


class GateTests(Base):
    def test_couverture_solution_probed_by_file(self) -> None:
        _, report = sensor.run_gate("inception-construction", self.e.projet, set(), "t")
        self.assertRegex(report, r"couverture_solution[^\n]*absent du projet")
        self.assertIn("contexte-solution", report)
        self.e.write(COUV_REL, "type: couverture-solution\n")
        _, report = sensor.run_gate("inception-construction", self.e.projet, set(), "t")
        self.assertNotRegex(report, r"couverture_solution[^\n]*absent du projet")


class ParseFlowTests(unittest.TestCase):
    def test_wrong_type_and_mixed_block(self) -> None:
        with self.assertRaises(registre.RegistreError):
            registre.parse_flow("type: autre\n", "contexte-registre")
        with self.assertRaises(registre.RegistreError):
            registre.parse_flow("type: x\nbloc:\n  a: 1\n  - {b: 2}\n", "x")

    def test_review_rel_and_issue_check(self) -> None:
        self.assertEqual(review.review_rel("a.yaml", "HOM-501"), ".a-valider/HOM-501/a.yaml")
        with self.assertRaises(review.ReviewError):
            review.check_issue("a..b")


if __name__ == "__main__":
    unittest.main()
