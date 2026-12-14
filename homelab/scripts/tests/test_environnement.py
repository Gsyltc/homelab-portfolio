"""Tests de la lecture des valeurs d'environnement : `python3 -m unittest discover -s homelab/scripts/tests`."""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sensorlib import environnement as env  # noqa: E402


class TestEnvironnement(unittest.TestCase):
    def test_domaine_lu_dans_la_variable(self):
        with mock.patch.dict(os.environ, {"HOMELAB_DOMAIN": " Example.Test "}):
            self.assertEqual(env.homelab_domain(), "example.test")

    def test_domaine_variable_absente_ou_vide_donne_none(self):
        with mock.patch.dict(os.environ, {"HOMELAB_DOMAIN": "  "}):
            self.assertIsNone(env.homelab_domain())
        with mock.patch.dict(os.environ):
            os.environ.pop("HOMELAB_DOMAIN", None)
            self.assertIsNone(env.homelab_domain())

    def test_protocole_sans_valeur_de_domaine(self):
        text = env.ENV_SRC.read_text(encoding="utf-8")
        self.assertIn("HOMELAB_DOMAIN", text)
        row = next(line for line in text.splitlines() if line.startswith("| `homelab_domain`"))
        self.assertNotRegex(row, r"`[^`]*\.[a-z]{2,}`")

    def test_valeurs_de_reference(self):
        self.assertEqual(env.nfs_server(), "truenas")
        self.assertEqual(env.traefik_networks(), {"traefik_frontend", "traefik_auth", "traefik_admin", "traefik_telemetry", "internal_monitoring"})

    def test_reseau_par_defaut_unique(self):
        text = env.ENV_SRC.read_text(encoding="utf-8")
        section = text.split("## Réseaux Traefik", 1)[1]
        defaults = [line for line in section.splitlines() if line.startswith("| `") and line.rstrip().endswith("| oui |")]
        self.assertEqual(len(defaults), 1)
        self.assertIn("traefik_frontend", defaults[0])

    def test_source_illisible_donne_none(self):
        with mock.patch.object(env, "ENV_SRC", Path("/inexistant/environnement-homelab.md")):
            self.assertIsNone(env.nfs_server())
            self.assertIsNone(env.traefik_networks())


if __name__ == "__main__":
    unittest.main()
