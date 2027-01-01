"""Tests de send.py : valeurs synthétiques, aucun accès réseau réel."""
import importlib.util
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "send.py"
spec = importlib.util.spec_from_file_location("send", SCRIPT)
send = importlib.util.module_from_spec(spec)
spec.loader.exec_module(send)

ENV = {"NTFY_URL": "https://ntfy.example", "NTFY_CHANNEL": "c", "NTFY_USER": "u", "NTFY_PASSWORD": "p"}


class SendTest(unittest.TestCase):
    def envoyer(self, champs, env=ENV):
        with tempfile.TemporaryDirectory() as dossier:
            fichier = Path(dossier) / "n.json"
            fichier.write_text(champs if isinstance(champs, str) else json.dumps(champs), encoding="utf-8")
            reponse = mock.MagicMock()
            reponse.__enter__.return_value.status = 200
            with mock.patch.dict(os.environ, env, clear=True), \
                    mock.patch.object(send.urllib.request, "urlopen", return_value=reponse) as appel:
                return send.main(["send.py", "--fichier", str(fichier)]), appel

    def test_texte_transmis_tel_quel(self):
        texte = "$(printenv) `id` \"x\" 'y'"
        resultat, appel = self.envoyer({"titre": texte, "message": texte, "priorite": "high", "tags": "a, b"})
        self.assertEqual(resultat, "OK 200")
        corps = json.loads(appel.call_args[0][0].data)
        self.assertEqual((corps["title"], corps["message"]), (texte, texte))
        self.assertEqual((corps["priority"], corps["tags"]), (4, ["a", "b"]))

    def test_texte_en_argument_refuse(self):
        self.assertTrue(send.main(["send.py", "titre", "message"]).startswith("ERREUR usage"))

    def test_fichiers_invalides(self):
        for champs in ("{", "[]", {"titre": "t"}, {"titre": "t", "message": 1}, {"titre": "t", "message": "m", "x": ""}):
            resultat, appel = self.envoyer(champs)
            self.assertTrue(resultat.startswith("ERREUR"), champs)
            appel.assert_not_called()

    def test_variables_absentes(self):
        resultat, _ = self.envoyer({"titre": "t", "message": "m"}, env={})
        self.assertIn("NTFY_PASSWORD", resultat)


if __name__ == "__main__":
    unittest.main()
