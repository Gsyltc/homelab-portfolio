"""Tests de validate_adr.py : `python3 -m unittest discover -s <skill>/scripts/tests`."""

from __future__ import annotations

import contextlib
import io
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import validate_adr as v  # noqa: E402

VALIDE = """---
auteurs: A
parties_prenantes: ""
accepte_par: ""
accepte_le: ""
supersedes: ""
superseded_by: ""
---

# Titre

## Status

Proposed

## Date de création

2026-12-01

## Contexte

- contexte

## Critères de décision

- critère

## Décision

Décision.

## Conséquences

### Positives

- **POS-001** : a

### Négatives

- **NEG-001** : b

## Alternatives étudiées

### ALT-001 - c

Rejetée.

## Notes d'implémentation

- **IMP-001** : d

## Références

- **REF-001** : e
"""


class TestValidateAdr(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "decisions").mkdir()

    def tearDown(self):
        self._tmp.cleanup()

    def code(self, text=None, name="0001-a.md"):
        if text is not None:
            (self.root / "decisions" / name).write_text(text, encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            return v.main(["--root", str(self.root), "--path", f"decisions/{name}"])

    def test_conforme(self):
        self.assertEqual(v.adr_gaps(VALIDE), [])
        self.assertEqual(self.code(VALIDE), 0)

    def test_ecarts(self):
        for old, new in (("## Contexte", "## Autre"), ("Proposed", "Brouillon"), ("POS-001", "x"),
                         ("2026-12-01", "bientôt"), ('supersedes: ""', 'supersedes: "0099"'),
                         ("- contexte", "<!-- vide -->")):
            self.assertEqual(self.code(VALIDE.replace(old, new, 1)), 1, old)

    def test_regles_de_statut_et_criteres(self):
        def gaps(old, new):
            return " ; ".join(v.adr_gaps(VALIDE.replace(old, new, 1)))

        self.assertIn("front matter absent", gaps("---\nauteurs", "# T\n---\nauteurs"))
        self.assertIn("parties_prenantes", gaps('parties_prenantes: ""\n', ""))
        self.assertIn("une seule ligne", gaps("Proposed", "Proposed\nAccepted"))
        self.assertEqual(gaps("Proposed", "Superseded par [ADR-0002](0002-b.md)"), "")
        self.assertIn("ALT-NNN", gaps("ALT-001", "x"))
        self.assertIn("Critères de décision", gaps("## Critères de décision", "## Autre"))
        old = VALIDE.replace("2026-12-01", "2026-01-01").replace("## Critères de décision", "## Autre")
        self.assertIn("Critères de décision", " ; ".join(v.adr_gaps(old)))
        self.assertIn("« Status »", gaps("Proposed", "Proposed depuis hier"))
        self.assertIn("seule est attendue", gaps("2026-12-01", "le 2026-12-01"))

    def test_cles_de_refus(self):
        refus = VALIDE.replace('accepte_par: ""', "rejete_par: B").replace('accepte_le: ""', "rejete_le: 2026-12-02")
        rejete = refus.replace("Proposed", "Rejected")
        self.assertIn("vide", " ; ".join(v.adr_gaps(rejete.replace("rejete_par: B", 'rejete_par: ""'))))
        melange = rejete.replace("rejete_par: B", 'accepte_par: ""')
        self.assertIn("interdit", " ; ".join(v.adr_gaps(melange)))
        self.assertEqual(v.adr_gaps(refus.replace("Proposed", "Rejected")), [])
        self.assertEqual(v.adr_gaps(VALIDE.replace("Proposed", "Rejected")), [])
        for status in ("Proposed", "Accepted"):
            found = " ; ".join(v.adr_gaps(refus.replace("Proposed", status)))
            self.assertIn("accepte_par", found, status)
            self.assertIn("accepte_le", found, status)
        sans_date = rejete.replace("rejete_le: 2026-12-02\n", "")
        self.assertIn("accepte_le", " ; ".join(v.adr_gaps(sans_date)))

    def test_gabarit_partiellement_rempli(self):
        markers = v.template_placeholders()
        self.assertGreater(len(markers), 20)
        for marker in ("[Critère]", "[situation à résoudre, en une phrase]", "[Résultat bénéfique ou avantage]"):
            self.assertIn(marker, markers)
            for text in (f"- **Problème** : {marker}", f"| CRI-001 | {marker} | must |"):
                self.assertIn("gabarit non rempli", " ".join(v.adr_gaps(VALIDE.replace("- contexte", text))), text)
        self.assertEqual(v.adr_gaps(VALIDE.replace("- contexte", "- [sécurité] et `[Critère]` cités")), [])
        template = (Path(v.__file__).parents[1] / "SKILL.md").read_text(encoding="utf-8").split("```md\n")[1].split("\n```")[0]
        self.assertGreater(len([g for g in v.adr_gaps(template) if "gabarit non rempli" in g]), 20)

    def test_sans_object_independant(self):
        for bullet in ("- **POS-001** : a", "- **NEG-001** : b", "### ALT-001 - c\n\nRejetée."):
            self.assertEqual(v.adr_gaps(VALIDE.replace(bullet, "Sans Object")), [], bullet)
            self.assertEqual(v.adr_gaps(VALIDE.replace(bullet, "- Sans objet.")), [], bullet)
            self.assertNotEqual(v.adr_gaps(VALIDE.replace(bullet, "Texte libre.")), [], bullet)

    def test_secrets_sans_valeur(self):
        for line in ("password = Sup3rSecret99", "client_secret: abcdef123456", "Mot de passe : Zx9Qw7Lm2",
                     "postgres://user:hunter22@db/app", "ghp_" + "a" * 24):
            found = " ".join(v.adr_gaps(VALIDE + "\n" + line + "\n"))
            self.assertIn("secret possible", found, line)
            self.assertNotIn("Sup3rSecret99", found)
        self.assertEqual(v.adr_gaps(VALIDE + "\nLu via vault:secret/app (clé `db_password_FILE`).\n"), [])

    def put(self, relative, text):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def check(self, relative):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            v.main(["--root", str(self.root), "--path", relative])
        return out.getvalue()

    def adr(self, status="Proposed", supersedes="", superseded_by=""):
        return (VALIDE.replace("Proposed", status).replace('supersedes: ""', f'supersedes: "{supersedes}"')
                .replace('superseded_by: ""', f'superseded_by: "{superseded_by}"'))

    def test_nom_numero_et_emplacement(self):
        base = "architecture/decisions/applications"
        self.put(f"{base}/grocy/0001-a.md", VALIDE)
        self.put(f"{base}/paperless/0001-a.md", VALIDE)
        self.assertIn("conforme", self.check(f"{base}/grocy/0001-a.md"))
        for relative, expected in ((f"{base}/Grocy/0002-a.md", "hors de `[a-z0-9-]+`"),
                                   ("architecture/decisions/0003-a.md", "emplacement"),
                                   ("decisions/0004-a.b.md", "nom de fichier")):
            self.put(relative, VALIDE)
            self.assertIn(expected, self.check(relative), relative)
        self.put(f"{base}/grocy/0001-b.md", VALIDE)
        self.assertIn("déjà porté", self.check(f"{base}/grocy/0001-a.md"))

    def test_remplacement_progressif_puis_reciproque(self):
        base = "architecture/decisions/applications"
        new, old = f"{base}/nouveau/0001-a.md", f"{base}/grocy/0001-a.md"
        self.put(new, self.adr(supersedes="../grocy/0001-a.md"))
        self.put(old, self.adr(status="Accepted"))
        self.assertIn("conforme", self.check(new))  # retrait pas encore confirmé
        self.put(old, self.adr(status="Superseded", superseded_by="../nouveau/0001-a.md"))
        self.assertIn("conforme", self.check(new))
        self.assertIn("conforme", self.check(old))
        self.put(new, self.adr())
        self.assertIn("ne cite pas", self.check(old))
        self.put(old, self.adr(status="Accepted", superseded_by="../nouveau/0001-a.md"))
        self.assertIn("Status `Superseded` attendu", self.check(old))
        self.put(old, self.adr(status="Superseded"))
        self.assertIn("`superseded_by` attendu", self.check(old))

    def test_valeur_de_remplacement_jamais_recopiee(self):
        token = "ghp_" + "A" * 30
        for key in ("supersedes", "superseded_by"):
            self.put("decisions/0001-a.md", self.adr(**{key: token}))
            out = self.check("decisions/0001-a.md")
            self.assertIn("valeur non affichée", out)
            self.assertNotIn(token, out)

    def test_remplacements_bornes_et_dans_decisions(self):
        self.put("decisions/0002-b.md", VALIDE)
        self.put("README.md", VALIDE)
        self.put("decisions/README.md", VALIDE)
        for token, expected in (("../README", "hors du périmètre"), ("README", "introuvable")):
            self.put("decisions/0001-a.md", self.adr(supersedes=token))
            self.assertIn(expected, self.check("decisions/0001-a.md"), token)
        self.put("decisions/0001-a.md", self.adr(supersedes=",".join(["0002"] * 30000)))
        start = time.monotonic()
        self.assertIn("conforme", self.check("decisions/0001-a.md"))
        many = ",".join(f"{n:04d}" for n in range(100, 200))
        self.put("decisions/0001-a.md", self.adr(supersedes=many))
        self.assertIn("plus de 20 ADR", self.check("decisions/0001-a.md"))
        self.assertLess(time.monotonic() - start, 5)

    def test_cible_hors_perimetre_non_lue(self):
        self.put("hors/0001-x.md", VALIDE)
        new = "architecture/decisions/applications/nouveau/0001-a.md"
        self.put(new, self.adr(supersedes="../../../../hors/0001-x.md"))
        self.assertIn("hors du périmètre", self.check(new))

    def test_commentaire_non_referme_et_chemin_hors_projet(self):
        self.assertEqual(self.code(VALIDE + "\n<!-- jamais refermé\n"), 1)
        self.assertEqual(self.code(VALIDE + "\n`<!--` cité\n"), 0)
        outside = self.root.parent / f"{self.root.name}-dehors.md"
        outside.write_text(VALIDE, encoding="utf-8")
        self.addCleanup(outside.unlink)
        self.assertEqual(self.code(name=f"../../{outside.name}"), 2)

    def test_indisponible(self):
        self.assertEqual(self.code(name="absent.md"), 2)
        self.assertEqual(self.code("x" * (v.MAX_BYTES + 1)), 2)

    def test_entrees_piegees_en_temps_borne(self):
        for text in ("<!--" * 49_000, "## a" + " " * 190_000 + "b", "## " + "#" * 190_000 + "x",
                     "## x\n" * 30_000, "|" * 190_000, "---\n" + "\n" * 190_000):
            start = time.monotonic()
            v.adr_gaps(text)
            self.assertLess(time.monotonic() - start, 10, text[:10])


if __name__ == "__main__":
    unittest.main()
