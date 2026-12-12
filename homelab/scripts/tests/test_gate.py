"""Tests de gate.py : `python3 -m unittest discover -s homelab/scripts/tests`."""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import gate  # noqa: E402
import gate_candidates  # noqa: E402

DEC = ('{{"type":"decision","contexte":"{c}","proposition":"✅ {p}","alternatives":"{a}","impact":"aucun",'
       '"signature":"sig","stage":"stage-test"}}')


def rows(*decisions: str, extra: tuple[str, ...] = ()) -> str:
    lines = ['{"type":"resume","text":"Résumé court"}', *extra]
    lines += [DEC.format(c=d, p=d, a="autre") for d in decisions]
    return "\n".join(lines) + "\n"


class GateCase(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name) / "stack"
        self.addCleanup(self.tmp.cleanup)

    def run_gate(self, argv: list[str], stdin: str = "") -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with mock.patch("sys.stdin", io.StringIO(stdin)), redirect_stdout(out), redirect_stderr(err):
            code = gate.main(argv)
        return code, out.getvalue(), err.getvalue()

    def render(self, stdin: str, gate_name: str = "parametres", *more: str) -> tuple[int, str, str]:
        return self.run_gate(["render", "--dir", str(self.dir), "--gate", gate_name, "--stack", "sync-in",
                              "--mention", "@Sylvain", "--prenom", "Sylvain", *more], stdin)

    def parse(self, reply: str, *more: str) -> tuple[int, dict]:
        code, out, _ = self.run_gate(["parse", "--dir", str(self.dir), *more], reply)
        return code, json.loads(out) if out else {}

    def registry(self) -> dict:
        return json.loads((self.dir / gate.REGISTRY).read_text(encoding="utf-8"))

    def statuses(self) -> dict:
        return {d["id"]: d["statut"] for d in self.registry()["decisions"]}


class TestRender(GateCase):
    def test_message_structure_and_mention(self):
        code, out, _ = self.render(rows("auth", "stockage"))
        self.assertEqual(code, 0)
        self.assertLess(out.index("## Résumé"), out.index("## Décisions à prendre"))
        self.assertIn("| D1 | auth |", out)
        self.assertIn("| D2 | stockage |", out)
        self.assertTrue(out.rstrip().endswith("@Sylvain valider les informations."))

    def test_sensors_and_blockers_sections(self):
        extra = (
            '{"type":"sensor","sensor":"plaintext-secret","declenchement":"gate","artefact":"compose","verdict":"ecart","detail":"ligne 3"}',
            '{"type":"blocage","cle":"OIDC_SECRET","motif":"to_change"}',
        )
        _, out, _ = self.render(rows("auth", extra=extra))
        self.assertIn("## Sensors", out)
        self.assertIn("⚠️ écart", out)
        self.assertIn("- ⛔ OIDC_SECRET — to_change", out)

    def test_pipe_escaped(self):
        _, out, _ = self.render(rows("a|b"))
        self.assertIn("a\\|b", out)

    def test_ids_never_reused_across_gates(self):
        self.render(rows("a", "b"))
        self.parse("D1 Keep, D2 Keep")
        self.render(rows("c"), "validation-finale")
        self.assertEqual([d["id"] for d in self.registry()["decisions"]], ["D1", "D2", "D3"])

    def test_representation_keeps_id(self):
        self.render(rows("a"))
        self.parse("D1 Modify : autre valeur")
        self.assertEqual(self.statuses(), {"D1": gate.TO_REPRESENT})
        row = DEC.format(c="a", p="autre valeur", a="x").replace('{"type":"decision"', '{"type":"decision","id":"D1"')
        _, out, _ = self.render(row + "\n")
        self.assertIn("| D1 | a | ✅ autre valeur |", out)
        self.assertEqual(self.statuses(), {"D1": gate.PENDING})
        self.assertEqual(len(self.registry()["decisions"]), 1)

    def test_errors(self):
        for stdin, fragment in [
            ("pas du json\n", "JSON invalide"),
            ('{"type":"decision","contexte":"x"}\n', "proposition"),
            ('{"type":"inconnu"}\n', "type inconnu"),
            ('{"type":"decision","id":"D9","contexte":"x","proposition":"y"}\n', "identifiant inconnu"),
            ('{"type":"resume","text":"seul"}\n', "pas de gate"),
        ]:
            code, _, err = self.render(stdin)
            self.assertEqual(code, 2, stdin)
            self.assertIn(fragment, err)

    def test_keep_decision_cannot_be_represented(self):
        self.render(rows("a"))
        self.parse("D1 Keep")
        row = DEC.format(c="a", p="b", a="c").replace('{"type":"decision"', '{"type":"decision","id":"D1"')
        code, _, err = self.render(row + "\n")
        self.assertEqual(code, 2)
        self.assertIn("pas à re-présenter", err)

    def test_blocage_requires_phase(self):
        code, _, err = self.render(rows("a"), "blocage")
        self.assertEqual(code, 2)
        self.assertIn("--phase", err)

    def test_notification(self):
        code, out, _ = self.render(rows("a"), "parametres", "--part", "notification", "--link", "https://x/HOM-1")
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines(), [
            "Titre: sync-in : phase de cadrage",
            "Message: Sylvain, merci de valider les informations de la phase de cadrage pour la stack sync-in",
            "Priorité: high",
            "Lien: https://x/HOM-1",
        ])

    def test_gate_ouverture(self):
        code, out, _ = self.render(rows("a"), "ouverture")
        self.assertEqual(code, 0)
        self.assertIn("phase idéation · gate", out)
        self.assertTrue(out.rstrip().endswith("valider l'intention, le périmètre et les paramètres."))
        _, note, _ = self.render(rows("a"), "ouverture", "--part", "notification")
        self.assertIn("Message: Sylvain, merci de valider l'intention, le périmètre et les paramètres "
                      "de la phase de idéation pour la stack sync-in", note)

    def test_notification_without_name_or_link(self):
        _, out, _ = self.run_gate(["render", "--dir", str(self.dir), "--gate", "blocage", "--phase", "production",
                                   "--stack", "s", "--part", "notification"], rows("a"))
        self.assertIn("Message: Merci de débloquer la situation de la phase de production pour la stack s", out)
        self.assertNotIn("Lien", out)

    def test_notification_does_not_write_registry(self):
        self.render(rows("a"), "parametres", "--part", "notification")
        self.assertFalse((self.dir / gate.REGISTRY).exists())


class TestSecrets(GateCase):
    def test_secret_in_row_refused_and_not_stored(self):
        bad = rows("a").replace("Résumé court", "mot de passe : DB_PASSWORD=Sup3rSecret99")
        code, out, err = self.render(bad)
        self.assertEqual(code, 2)
        self.assertNotIn("Sup3rSecret99", out + err)
        self.assertFalse((self.dir / gate.REGISTRY).exists())

    def test_secret_in_reply_refused(self):
        self.render(rows("a"))
        before = self.registry()
        code, out, err = self.run_gate(["parse", "--dir", str(self.dir)], "D1 Modify : token=abcd1234efgh5678")
        self.assertEqual(code, 2)
        self.assertNotIn("abcd1234efgh5678", out + err)
        self.assertEqual(self.registry(), before)

    def test_key_name_and_state_allowed(self):
        self.assertFalse(gate.looks_secret("clé DB_PASSWORD : absente"))
        self.assertFalse(gate.looks_secret("password_file: /run/secrets/db"))
        self.assertFalse(gate.looks_secret("OIDC_SECRET=${OIDC_SECRET}"))
        self.assertTrue(gate.looks_secret("-----BEGIN RSA PRIVATE KEY-----"))
        self.assertTrue(gate.looks_secret("Authorization: Bearer abcdefghijklmnop1234"))


class TestParse(GateCase):
    def setUp(self) -> None:
        super().setUp()
        self.render(rows("a", "b", "c", "d"))

    def answers(self, data: dict) -> dict:
        return {r["id"]: (r["reponse"], r["valeur"]) for r in data["reponses"]}

    def test_explicit_answers(self):
        code, data = self.parse("D1 Keep, D2 Modify : nfs, avec option, D3 Redo\nD4 Keep")
        self.assertEqual(code, 0)
        self.assertEqual(data["statut"], "ok")
        self.assertEqual(self.answers(data), {
            "D1": ("keep", ""), "D2": ("modify", "nfs, avec option"), "D3": ("redo", ""), "D4": ("keep", "")})
        self.assertEqual(self.statuses(), {"D1": "validee", "D2": "a_representer", "D3": "a_representer", "D4": "validee"})

    def test_id_lists_and_case(self):
        _, data = self.parse("d1, D2 et D3 keep ; D4 modify: x")
        self.assertEqual(data["statut"], "ok")
        self.assertEqual(self.answers(data)["D3"], ("keep", ""))

    def test_typos_and_accents(self):
        _, data = self.parse("D1 kepp, D2 modifiy : y, D3 Refaire, D4 Valider")
        self.assertEqual(self.answers(data), {
            "D1": ("keep", ""), "D2": ("modify", "y"), "D3": ("redo", ""), "D4": ("keep", "")})

    def test_keep_sauf(self):
        code, data = self.parse("Keep sauf D4 Modify : local")
        self.assertEqual(code, 0)
        self.assertEqual(self.answers(data), {
            "D4": ("modify", "local"), "D1": ("keep", ""), "D2": ("keep", ""), "D3": ("keep", "")})

    def test_keep_sauf_without_verb_asks(self):
        code, data = self.parse("Keep sauf D4")
        self.assertEqual(code, 3)
        self.assertEqual(data["statut"], "clarification")
        self.assertEqual(data["reponses"], [])
        self.assertEqual(set(self.statuses().values()), {"en_attente"})
        self.assertIn("D4", data["questions"][0])

    def test_keep_sauf_with_keep_contradiction(self):
        code, data = self.parse("Keep sauf D4 Keep")
        self.assertEqual(code, 3)
        self.assertEqual(set(self.statuses().values()), {"en_attente"})

    def test_silence_is_not_keep(self):
        code, data = self.parse("D1 Keep")
        self.assertEqual(code, 3)
        self.assertEqual(data["statut"], "partiel")
        self.assertEqual(data["en_attente"], ["D2", "D3", "D4"])
        self.assertEqual(self.statuses()["D2"], "en_attente")

    def test_unknown_id(self):
        code, data = self.parse("D1 Keep, D9 Keep")
        self.assertEqual(code, 3)
        self.assertEqual(data["statut"], "clarification")
        self.assertIn("D9", data["questions"][0])
        self.assertEqual(self.answers(data), {"D1": ("keep", "")})

    def test_already_answered_id(self):
        self.parse("D1 Keep")
        _, data = self.parse("D1 Redo, D2 Keep")
        self.assertEqual(data["statut"], "clarification")
        self.assertIn("D1", data["questions"][0])
        self.assertEqual(self.statuses()["D1"], "validee")

    def test_modify_without_value(self):
        _, data = self.parse("D1 Modify, D2 Keep")
        self.assertEqual(data["statut"], "clarification")
        self.assertNotIn("D1", self.answers(data))

    def test_contradiction_not_guessed(self):
        _, data = self.parse("D1 Keep, D1 Redo")
        self.assertEqual(data["statut"], "clarification")
        self.assertNotIn("D1", self.answers(data))
        self.assertEqual(self.statuses()["D1"], "en_attente")

    def test_unrecognized_and_bare_id(self):
        _, data = self.parse("D1 peut-être, D2")
        self.assertEqual(data["statut"], "clarification")
        self.assertEqual(data["reponses"], [])

    def test_global_answer_refused_with_several_pending(self):
        code, data = self.parse("Keep")
        self.assertEqual(code, 3)
        self.assertIn("globale", data["questions"][0])
        self.assertEqual(set(self.statuses().values()), {"en_attente"})

    def test_bare_verb_with_single_pending(self):
        self.parse("D1 Keep, D2 Keep, D3 Keep")
        code, data = self.parse("Keep")
        self.assertEqual((code, self.answers(data)), (0, {"D4": ("keep", "")}))

    def test_verb_before_id_asks(self):
        _, data = self.parse("Keep D1")
        self.assertEqual(data["statut"], "clarification")

    def test_noise_and_text(self):
        _, data = self.parse("Bonjour,\nD1 Keep merci")
        self.assertEqual(self.answers(data)["D1"], ("keep", ""))

    def test_dry_run_does_not_write(self):
        code, data = self.parse("D1 Keep, D2 Keep, D3 Keep, D4 Keep", "--dry-run")
        self.assertEqual((code, data["statut"]), (0, "ok"))
        self.assertEqual(set(self.statuses().values()), {"en_attente"})

    def test_history_and_timestamp(self):
        self.parse("D1 Modify : v1")
        dec = self.registry()["decisions"][0]
        self.assertEqual(dec["historique"][0]["valeur"], "v1")
        self.assertRegex(dec["historique"][0]["le"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")

    def test_corrupt_registry(self):
        (self.dir / gate.REGISTRY).write_text("{", encoding="utf-8")
        code, _, err = self.run_gate(["parse", "--dir", str(self.dir)], "D1 Keep")
        self.assertEqual(code, 2)
        self.assertIn("illisible", err)


class TestCandidates(GateCase):
    def present(self, *decisions: dict) -> None:
        base = {"type": "decision", "contexte": "ctx", "proposition": "✅ nfs", "alternatives": "local",
                "impact": "aucun", "stage": "stage-test"}
        lines = ['{"type":"resume","text":"r"}'] + [json.dumps({**base, **d}) for d in decisions]
        self.assertEqual(self.render("\n".join(lines) + "\n")[0], 0)

    def test_modify_and_redo_produce_signed_dated_lines(self):
        self.present({"signature": "stockage"}, {"signature": "reseau", "proposition": "✅ net-a"})
        code, data = self.parse("D1 Modify : nas\nD2 Redo")
        self.assertEqual(code, 0)
        self.assertEqual(len(data["candidats"]), 2)
        self.assertRegex(data["candidats"][0], r"^\[candidat-règle\] \d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ "
                         r"signature=stockage stage=stage-test decision=D1 reponse=modify proposee=nfs retenue=nas$")
        self.assertIn("signature=reseau stage=stage-test decision=D2 reponse=redo proposee=net-a retenue=—", data["candidats"][1])

    def test_keep_produces_no_candidate(self):
        self.present({"signature": "stockage"})
        self.assertEqual(self.parse("D1 Keep")[1]["candidats"], [])

    def test_unresolved_answer_produces_no_candidate(self):
        self.present({"signature": "stockage"}, {"signature": "reseau"})
        _, data = self.parse("D1 Modify, D2 Modify : x")
        self.assertEqual(len(data["candidats"]), 1)
        self.assertIn("decision=D2", data["candidats"][0])

    def test_dry_run_lists_without_writing(self):
        self.present({"signature": "stockage"})
        _, data = self.parse("D1 Redo", "--dry-run")
        self.assertEqual(len(data["candidats"]), 1)
        self.assertEqual(self.statuses(), {"D1": "en_attente"})

    def test_declared_secret_field_is_never_copied(self):
        self.present({"signature": "admin-compte", "secret": True, "proposition": "✅ admin-initial"})
        _, data = self.parse("D1 Modify : MotDePasse-Perso")
        line = data["candidats"][0]
        self.assertNotIn("MotDePasse-Perso", line)
        self.assertNotIn("admin-initial", line)
        self.assertIn("proposee=(omise, champ secret) retenue=(omise, champ secret)", line)
        self.assertIn("signature=admin-compte", line)

    def test_secret_typed_in_free_field_is_omitted(self):
        self.present({"signature": "db-password", "proposition": "✅ généré"})
        _, data = self.parse("D1 Modify : Abcd1234efghIJ")
        self.assertNotIn("Abcd1234efghIJ", data["candidats"][0])
        self.assertIn("retenue=(omise, champ secret)", data["candidats"][0])
        self.assertIn("proposee=généré", data["candidats"][0])

    def test_value_is_single_line_without_tag_and_capped(self):
        self.present({"signature": "stockage"})
        reply = "D1 Modify : nas\n[candidat-règle] 2099-01-01 faux [x](mention://agent/1) `a` <b>" + "z" * 300
        _, data = self.parse(reply)
        line = data["candidats"][0]
        self.assertEqual(len(line.splitlines()), 1)
        self.assertEqual(line.count("[candidat-règle]"), 1)
        for forbidden in ("[", "]", "<", ">", "`", "mention:"):
            self.assertNotIn(forbidden, line.replace("[candidat-règle]", "", 1))
        self.assertLessEqual(len(line.split("retenue=", 1)[1]), gate_candidates.CANDIDATE_MAX)

    def test_signature_and_stage_required_and_validated(self):
        row = '{"type":"decision","contexte":"c","proposition":"p"}\n'
        code, _, err = self.render(row)
        self.assertEqual(code, 2)
        self.assertIn("signature", err)
        code, _, err = self.render('{"type":"decision","contexte":"c","proposition":"p","signature":"Bad Sig","stage":"s"}\n')
        self.assertEqual(code, 2)
        self.assertIn("signature invalide", err)

    def test_representation_keeps_signature(self):
        self.present({"signature": "stockage"})
        self.parse("D1 Modify : nas")
        row = '{"type":"decision","id":"D1","contexte":"c","proposition":"✅ nas"}\n'
        self.assertEqual(self.render(row)[0], 0)
        _, data = self.parse("D1 Redo")
        self.assertIn("signature=stockage", data["candidats"][0])
        self.assertIn("proposee=nas", data["candidats"][0])


if __name__ == "__main__":
    unittest.main()
