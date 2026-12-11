#!/usr/bin/env python3
"""Tests de l'extrait déterministe : un groupe de termes ne chasse pas les autres, plafond, mémoire basse."""

from __future__ import annotations

import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))

import laya_extract as lx  # noqa: E402

CONTRACT = {"questions": {"oidc_disponible": {"preuve": "oidc|openid"}, "saml_disponible": {"preuve": "saml"},
                          "auth_locale_disponible": {}}, "extrait_contexte": "password"}


class ExtractTests(unittest.TestCase):
    def test_deterministe_et_plafonne(self) -> None:
        text = ("bruit " * 400 + "OIDC est supporté. ") * 20
        first, second = lx.excerpt_groups(text, ["oidc"], 3000), lx.excerpt_groups(text, ["oidc"], 3000)
        self.assertEqual(first, second)
        self.assertLessEqual(len(first), 3000)
        self.assertIn("OIDC", first)

    def test_sans_terme_extrait_vide(self) -> None:
        self.assertEqual(lx.excerpt_groups("rien d'utile ici", ["oidc"], 3000), "")

    def test_chaque_groupe_garde_une_fenetre(self) -> None:
        noise = "LDAP bind, LDAP search, LDAP group. " * 400
        text = noise + "x" * 2000 + "OIDC est supporté ici." + "y" * 2000
        extract = lx.excerpt_groups(text, ["ldap", "oidc|openid"], 3000)
        self.assertIn("OIDC", extract)
        self.assertIn("LDAP", extract)

    def test_groupes_du_contrat_et_contexte(self) -> None:
        self.assertEqual(lx.focus_patterns(CONTRACT), ["oidc|openid", "saml", "password"])
        text = "OIDC ici. " + "x" * 800 + " SAML là. " + "y" * 800 + " mot de passe: password."
        extract = lx.build_extract(CONTRACT, text, 3000)
        self.assertTrue(all(term in extract for term in ("OIDC", "SAML", "password")))

    def test_page_tres_courte_conservee(self) -> None:
        self.assertEqual(lx.excerpt_groups("OpenID Connect", ["openid"], 3000), "OpenID Connect")

    def test_sans_information_extrait_vide(self) -> None:
        self.assertEqual(lx.build_extract(CONTRACT, "Un lecteur de musique portable."), "")


class LimitTests(unittest.TestCase):
    def test_defaut_et_plafond(self) -> None:
        with mock.patch.dict(os.environ, {}, clear=False), mock.patch.object(lx, "available_memory_mb", return_value=7000):
            os.environ.pop("LAYA_EXCERPT_MAX", None)
            self.assertEqual(lx.excerpt_limit(), lx.DEFAULT_MAX)
            os.environ["LAYA_EXCERPT_MAX"] = "50000"
            self.assertEqual(lx.excerpt_limit(), lx.CEILING)
            os.environ["LAYA_EXCERPT_MAX"] = "n'importe quoi"
            self.assertEqual(lx.excerpt_limit(), lx.DEFAULT_MAX)
            os.environ["LAYA_EXCERPT_MAX"] = "10"
            self.assertEqual(lx.excerpt_limit(), 500)

    def test_memoire_basse_replie_le_plafond(self) -> None:
        with mock.patch.dict(os.environ, {"LAYA_EXCERPT_MAX": "9000"}), mock.patch.object(lx, "available_memory_mb", return_value=1500):
            self.assertEqual(lx.excerpt_limit(), lx.FLOOR)

    def test_memoire_illisible_garde_le_plafond_configure(self) -> None:
        with mock.patch.dict(os.environ, {"LAYA_EXCERPT_MAX": "4000"}), mock.patch.object(lx, "available_memory_mb", return_value=None):
            self.assertEqual(lx.excerpt_limit(), 4000)


class CliTests(unittest.TestCase):
    def test_affiche_l_extrait(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            contract, page = Path(tmp) / "c.json", Path(tmp) / "p.txt"
            contract.write_text(json.dumps(CONTRACT), encoding="utf-8")
            page.write_text("OpenID Connect est supporté.", encoding="utf-8")
            out = io.StringIO()
            with redirect_stdout(out):
                code = lx.main(["--contract", str(contract), "--page", str(page)])
        self.assertEqual(code, 0)
        self.assertIn("OpenID", out.getvalue())


if __name__ == "__main__":
    unittest.main()
