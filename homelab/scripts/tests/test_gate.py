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

DEC = ('{{"type":"decision","contexte":"{c}","proposition":"✅ {p}","alternatives":["{a}"],"impact":"aucun",'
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
        self.parse("D1 Accepter, D2 Accepter")
        self.render(rows("c"), "validation-finale")
        self.assertEqual([d["id"] for d in self.registry()["decisions"]], ["D1", "D2", "D3"])

    def test_representation_keeps_id(self):
        self.render(rows("a"))
        self.parse("D1 Corriger : autre valeur")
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

    def test_accepter_decision_cannot_be_represented(self):
        self.render(rows("a"))
        self.parse("D1 Accepter")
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

    def test_notification_flow_gate(self):
        code, out, _ = self.render(rows("a"), "validation-n8n", "--gate-type", "explicit", "--part", "notification")
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines(), [
            "Titre: sync-in : phase de validation",
            "Message: Sylvain, merci de valider les modifications et les appels de la phase de validation pour le flux sync-in",
            "Priorité: high",
        ])

    def test_notification_home_assistant_gate(self):
        code, out, _ = self.render(rows("a"), "validation-home-assistant", "--gate-type", "explicit", "--part", "notification")
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines(), [
            "Titre: sync-in : phase de validation",
            "Message: Sylvain, merci de valider les modifications et les appels de la phase de validation pour l'élément sync-in",
            "Priorité: high",
        ])

    def test_notification_without_name_or_link(self):
        _, out, _ = self.run_gate(["render", "--dir", str(self.dir), "--gate", "blocage", "--phase", "production",
                                   "--stack", "s", "--part", "notification"], rows("a"))
        self.assertIn("Message: Merci de débloquer la situation de la phase de production pour la stack s", out)
        self.assertNotIn("Lien", out)

    def test_notification_does_not_write_registry(self):
        self.render(rows("a"), "parametres", "--part", "notification")
        self.assertFalse((self.dir / gate.REGISTRY).exists())


def quoi(signature: str = "scope-axes", ident: str = "scope") -> str:
    return DEC.format(c=ident, p=ident, a="autre").replace('"signature":"sig"', f'"signature":"{signature}"')


def lines(*rows_: str) -> str:
    return "\n".join(['{"type":"resume","text":"Résumé court"}', *rows_]) + "\n"


DEDUIT = '{"type":"deduit","parametre":"%s","valeur":"v","source":"s"}'
VAULT = '{"type":"vault","montage":"services/sync-in","cle":"DB_PASSWORD","categorie":"genere","etat":"a_renseigner"}'
ACTION = '{"type":"action","text":"Créer la clé DB_PASSWORD"}'


class TestPhaseGates(GateCase):
    """Gate léger de QUOI (Idéation) et message de Cadrage (COMMENT) : `output-format` § 3 et § 4."""

    def light(self, stdin: str, *more: str, gate_name: str = gate.LIGHT_GATE) -> tuple[int, str, str]:
        return self.render(stdin, gate_name, *more)

    def test_light_gate_is_default_type_of_quoi_gate(self):
        code, out, _ = self.light(lines(quoi(), DEDUIT % "intention"))
        self.assertEqual(code, 0)
        self.assertIn("phase idéation · gate `light`", out)
        self.assertIn("## Paramètres déduits", out)
        self.assertNotIn("## Valeurs Vault", out)
        self.assertTrue(out.rstrip().endswith("valider l'intention et le périmètre."))

    def test_light_only_for_quoi_gate(self):
        for argv, gate_name in [(("--gate-type", "granular"), gate.LIGHT_GATE), (("--gate-type", "light"), "parametres"),
                                (("--gate-type", "light"), "validation-finale")]:
            code, _, err = self.render(lines(quoi()), gate_name, *argv)
            self.assertEqual(code, 2, argv)
            self.assertIn("réservé au gate", err)
        code, out, _ = self.render(lines(quoi()), "validation-finale", "--gate-type", "explicit")
        self.assertEqual(code, 0)
        self.assertIn("gate `explicit`", out)

    def test_light_gate_refuses_comment_lines(self):
        for row, fragment in [
            (quoi("fqdn", "fqdn"), "hors QUOI"),
            (DEDUIT % "fqdn", "hors QUOI"),
            (VAULT, "non admis au gate"),
            (ACTION, "non admis au gate"),
        ]:
            code, out, err = self.light(lines(quoi(), row))
            self.assertEqual(code, 2, row)
            self.assertIn(fragment, err)
            self.assertEqual(out, "")
        self.assertFalse((self.dir / gate.REGISTRY).exists())

    def test_light_gate_refuses_comment_representation(self):
        self.render(lines(quoi("fqdn", "fqdn")))
        self.parse("D1 Corriger : autre valeur")
        row = quoi("fqdn", "fqdn").replace('{"type":"decision"', '{"type":"decision","id":"D1"')
        code, _, err = self.light(lines(row))
        self.assertEqual(code, 2)
        self.assertIn("hors QUOI", err)

    def test_no_decision_no_message_no_notification(self):
        for part in ("message", "notification"):
            code, out, err = self.light(lines(DEDUIT % "scope", DEDUIT % "cible"), "--part", part)
            self.assertEqual(code, 2, part)
            self.assertEqual(out, "")
            self.assertIn("gate non posté", err)
        self.assertFalse((self.dir / gate.REGISTRY).exists())

    def test_notification_for_posted_gate(self):
        code, out, _ = self.light(lines(quoi()), "--part", "notification")
        self.assertEqual(code, 0)
        self.assertIn("Titre: sync-in : phase de idéation", out)
        self.assertIn("valider l'intention et le périmètre de la phase de idéation", out)

    def test_blocage_alone_posts_a_gate(self):
        code, out, _ = self.render(lines('{"type":"blocage","text":"Verrou pris"}'), "blocage", "--phase", "idéation",
                                   "--part", "notification")
        self.assertEqual(code, 0)
        self.assertIn("Priorité: high", out)

    def test_cadrage_message_with_three_blocks(self):
        stdin = lines(quoi(), quoi("intention", "intention"), DEC.format(c="fqdn", p="x", a="y").replace('"sig"', '"fqdn"'),
                      DEDUIT % "reseau", VAULT, ACTION)
        code, out, _ = self.render(stdin, "parametres")
        self.assertEqual(code, 0)
        positions = [out.index(h) for h in ("## Décisions à prendre", "## Paramètres déduits", "## Valeurs Vault",
                                            "## Actions humaines à réaliser")]
        self.assertEqual(positions, sorted(positions))
        self.assertIn("| Paramètre | Valeur | Source |", out)
        self.assertIn("| `services/sync-in` | `DB_PASSWORD` | genere | — | a_renseigner | — |", out)
        self.assertIn("- Créer la clé DB_PASSWORD", out)
        self.assertIn("gate `granular`", out)
        self.assertTrue(out.index("| D1 | scope") < out.index("| D3 | fqdn"))

    def test_cadrage_quoi_decisions_come_first(self):
        stdin = lines(DEC.format(c="fqdn", p="x", a="y").replace('"sig"', '"fqdn"'), quoi())
        code, _, err = self.render(stdin, "parametres")
        self.assertEqual(code, 2)
        self.assertIn("ouvrent le message", err)
        self.assertFalse((self.dir / gate.REGISTRY).exists())

    def test_blocks_refused_outside_cadrage(self):
        for gate_name in ("validation-finale", "synthese-qa-securite", "regles"):
            for row in (DEDUIT % "scope", VAULT, ACTION):
                code, _, err = self.render(lines(quoi(), row), gate_name)
                self.assertEqual(code, 2, (gate_name, row))
                self.assertIn("non admis au gate", err)

    def test_block_rows_need_their_fields(self):
        for row, fragment in [('{"type":"deduit","parametre":"scope","valeur":"v"}', "source"),
                              ('{"type":"vault","montage":"m","cle":"K","categorie":"c"}', "etat"),
                              ('{"type":"action"}', "text")]:
            code, _, err = self.render(lines(quoi(), row), "parametres")
            self.assertEqual(code, 2, row)
            self.assertIn(fragment, err)

    def test_vault_block_refuses_secret_value(self):
        row = VAULT.replace('"etat":"a_renseigner"', '"etat":"a_renseigner","proposition":"password=Sup3rSecret99"')
        code, out, err = self.render(lines(quoi(), row), "parametres")
        self.assertEqual(code, 2)
        self.assertNotIn("Sup3rSecret99", out + err)


class TestCard(GateCase):
    def card(self, *decisions: str) -> tuple[str, Path]:
        self.dir.mkdir(parents=True, exist_ok=True)
        path = self.dir / "carte.json"
        code, out, err = self.render(rows(*decisions), "parametres", "--card", str(path))
        self.assertEqual(code, 0, err)
        return out, path

    def test_card_replaces_reply_table(self):
        out, path = self.card("un", "deux")
        self.assertIn("| # | Contexte | Impact |", out)
        self.assertNotIn("Réponse attendue", out)
        questions = json.loads(path.read_text(encoding="utf-8"))["questions"]
        self.assertEqual([q["id"] for q in questions], ["D1", "D2"])
        self.assertEqual([o["id"] for o in questions[0]["options"]], ["accepter", "corriger-1", "rejeter"])

    def test_more_than_ten_decisions_split(self):
        _, path = self.card(*[f"d{i}" for i in range(11)])
        self.assertEqual(len(json.loads(path.read_text(encoding="utf-8"))["questions"]), 10)
        second = path.with_name("carte-2.json")
        self.assertEqual(json.loads(second.read_text(encoding="utf-8"))["questions"][0]["id"], "D11")

    def answer(self, *blocks: tuple[str, str], tail: str = "", gate_decisions: tuple = ("un", "deux")) -> tuple[int, dict]:
        (self.dir / "decisions.json").unlink(missing_ok=True)
        _, path = self.card(*gate_decisions)
        titles = {q["id"]: q["title"] for q in json.loads(path.read_text(encoding="utf-8"))["questions"]}
        body = "".join(f"{titles[i]}\n{a}\n\n" for i, a in blocks)
        return self.parse("Answered the question:\n\n" + body + tail)

    def registry(self) -> list[str]:
        data = json.loads((self.dir / "decisions.json").read_text(encoding="utf-8"))
        return [d["statut"] for d in data["decisions"]]

    ACCEPT = "- Accepter (`accepter`)"
    REJECT = "- Rejeter (`rejeter`)"

    def test_card_answer(self):
        code, data = self.answer(("D1", self.ACCEPT), ("D2", "- Other: valeur-x\nD3 comprise"), ("D3", self.REJECT),
                                 gate_decisions=("un", "deux", "trois"))
        self.assertEqual(code, 0, data)
        self.assertEqual([(a["reponse"], a["valeur"]) for a in data["reponses"]],
                         [("accepter", ""), ("corriger", "valeur-x D3 comprise"), ("rejeter", "")])

    def test_card_not_answered_stays_pending(self):
        code, data = self.answer(("D1", self.ACCEPT), ("D2", "- Not answered"))
        self.assertEqual((code, data["statut"], data["en_attente"]), (3, "partiel", ["D2"]))

    def test_card_corriger_without_value(self):
        code, data = self.answer(("D1", "- Corriger (`corriger`)"))
        self.assertEqual((code, data["en_attente"]), (3, ["D1", "D2"]))

    def test_card_note_or_annotation_records_nothing(self):
        for tail in ("Additional note:\nrevoir D1\n", "Annotations:\n> citation\nrevoir D1\n"):
            with self.subTest(tail=tail):
                code, data = self.answer(("D1", self.ACCEPT), ("D2", self.REJECT), tail=tail)
                self.assertEqual((code, data["reponses"]), (3, []), data)
                self.assertIn("revoir D1", data["questions"][0])
                self.assertNotIn("validee", self.registry())

    def test_card_ambiguous_answers_record_nothing(self):
        cases = ("- Accepter (`accepter`)\nmais pas le port", "- surtout pas (`accepter`)", "- Other: Acceptable",
                 "- Other: Non", "- Other: non, surtout pas", "- valeur sans préfixe")
        for answer in cases:
            with self.subTest(answer=answer):
                code, data = self.answer(("D1", answer))
                self.assertEqual((code, data["reponses"]), (3, []), data)

    def test_card_free_text_is_not_an_acceptance(self):
        code, data = self.answer(("D1", "- Other: Acceptable seulement avec x"), gate_decisions=("un",))
        self.assertEqual(code, 0, data)
        self.assertEqual(data["reponses"][0], {"id": "D1", "reponse": "corriger",
                                               "valeur": "Acceptable seulement avec x"})

    def test_card_free_text_cannot_answer_another_decision(self):
        code, data = self.answer(("D1", "- Other: voir\nD2\n- Accepter"))
        self.assertEqual([a["id"] for a in data["reponses"]], ["D1"])
        self.assertEqual(data["en_attente"], ["D2"])

    def test_stale_cards_removed(self):
        _, path = self.card(*[f"d{i}" for i in range(11)])
        self.card("seule")
        self.assertFalse(path.with_name("carte-2.json").exists())
        blocked = json.dumps({"type": "blocage", "text": "arrêt"})
        code, _, err = self.render(blocked, "parametres", "--card", str(path))
        self.assertEqual(code, 0, err)
        self.assertFalse(path.exists())

    def test_foreign_files_kept(self):
        self.dir.mkdir(parents=True, exist_ok=True)
        other = self.dir / "carte-2.json"
        other.write_text("{}", encoding="utf-8")
        self.card("seule")
        self.assertTrue(other.exists())


class TestNamedOptions(GateCase):
    def present(self, alternatives: object, **fields: str) -> tuple[int, str, str]:
        self.dir.mkdir(parents=True, exist_ok=True)
        row = {"type": "decision", "contexte": "auth", "proposition": "oidc", "alternatives": alternatives,
               "signature": "auth", "stage": "stage-test", **fields}
        return self.render(json.dumps(row) + "\n", "parametres", "--card", str(self.dir / "carte.json"))

    def question(self) -> dict:
        return json.loads((self.dir / "carte.json").read_text(encoding="utf-8"))["questions"][0]

    def reply(self, choice: str) -> tuple[int, dict]:
        return self.parse(f"Answered the question:\n\nD1 — auth\n{choice}\n")

    def test_one_option_per_alternative(self):
        self.assertEqual(self.present(["forwardauth", "aucune"], justification="SSO natif.",
                                      compromis="moins intégré")[0], 0)
        question = self.question()
        self.assertEqual([o["label"] for o in question["options"]],
                         ["Accepter", "Corriger : forwardauth", "Corriger : aucune", "Rejeter"])
        self.assertEqual(question["description"],
                         "Proposition : oidc. Justification : SSO natif. Compromis : moins intégré")

    def test_no_alternative_no_corriger_option(self):
        self.present([])
        self.assertEqual([o["id"] for o in self.question()["options"]], ["accepter", "rejeter"])

    def test_chosen_alternative_is_recorded_as_corriger_with_value(self):
        self.present(["forwardauth", "basic (interne)"])
        code, data = self.reply("- Corriger : basic (interne) (`corriger-2`)")
        self.assertEqual(code, 0, data)
        self.assertEqual(data["reponses"], [{"id": "D1", "reponse": "corriger", "valeur": "basic (interne)"}])
        self.assertEqual(self.statuses(), {"D1": "validee"})
        self.assertIn("retenue=basic (interne)", data["candidats"][0])

    def test_alternative_typed_in_text_is_retained(self):
        self.present(["forwardauth"])
        self.parse("D1 Corriger : ForwardAuth")
        self.assertEqual(self.statuses(), {"D1": "validee"})

    def test_free_text_is_represented(self):
        self.present(["forwardauth"])
        self.reply("- Other: ldap")
        self.assertEqual(self.statuses(), {"D1": "a_representer"})

    def test_option_not_matching_the_registry_records_nothing(self):
        self.present(["forwardauth"])
        for choice in ("- Corriger : ldap (`corriger-1`)", "- Corriger : forwardauth (`corriger-2`)"):
            code, data = self.reply(choice)
            self.assertEqual((code, data["reponses"]), (3, []), choice)

    def test_rejected_line_gets_no_other_proposal(self):
        self.present(["forwardauth"])
        self.reply("- Rejeter (`rejeter`)")
        self.assertEqual(self.statuses(), {"D1": "rejetee"})
        code, _, err = self.present(["basic"], id="D1")
        self.assertEqual(code, 2)
        self.assertIn("statut rejetee", err)

    def test_alternatives_must_be_a_short_distinct_list(self):
        for value, fragment in [("forwardauth", "liste"), ([""], "liste"), ([1], "liste"),
                                (["a", "A"], "en double"), (list("abcde"), "4 alternatives au plus")]:
            code, _, err = self.present(value)
            self.assertEqual(code, 2, value)
            self.assertIn(fragment, err)
        self.assertFalse((self.dir / gate.REGISTRY).exists())
        self.assertEqual(self.present(list("abcd"))[0], 0)
        self.assertEqual(len(self.question()["options"]), 6)

    def test_pending_registry_with_text_alternatives_is_readable(self):
        self.present([])
        registry = self.registry()
        registry["decisions"][0]["alternatives"] = "forwardauth (plus simple)"
        gate.save_registry(self.dir, registry)
        self.assertEqual([o["id"] for o in gate.question(registry["decisions"][0])["options"]],
                         ["accepter", "rejeter"])
        code, data = self.reply("- Corriger (`corriger`)\n- Other: forwardauth")
        self.assertEqual(code, 0, data)
        self.assertEqual(self.statuses(), {"D1": "a_representer"})


class TestImpactYesNo(GateCase):
    def setUp(self) -> None:
        super().setUp()
        self.dir.mkdir(parents=True, exist_ok=True)
        base = {"type": "decision", "proposition": "oui", "alternatives": [], "stage": "stage-test"}
        lines_ = [json.dumps({**base, "contexte": s, "signature": s})
                  for s in ("depot-chemins", "vault-ecriture", "kestra-deploiement")]
        code, _, err = self.render("\n".join(lines_) + "\n", "validation-finale", "--card",
                                   str(self.dir / "carte.json"))
        self.assertEqual(code, 0, err)

    def test_card_offers_yes_as_accept_and_no_as_reject(self):
        for question in json.loads((self.dir / "carte.json").read_text(encoding="utf-8"))["questions"]:
            self.assertEqual([o["id"] for o in question["options"]], ["accepter", "rejeter"])

    def test_impact_question_refuses_alternatives(self):
        row = {"type": "decision", "contexte": "vault", "proposition": "oui", "alternatives": ["plus tard"],
               "signature": "vault-ecriture", "stage": "stage-test"}
        code, _, err = self.render(json.dumps(row) + "\n", "validation-finale")
        self.assertEqual(code, 2)
        self.assertIn("aucune alternative", err)

    def test_bulk_accept_leaves_impact_questions_pending(self):
        code, data = self.parse("Accepter sauf D1 Rejeter")
        self.assertEqual((code, data["statut"], data["en_attente"]), (3, "partiel", ["D2", "D3"]))
        code, data = self.parse("D2 Accepter, D3 Rejeter")
        self.assertEqual(code, 0, data)
        self.assertEqual(self.statuses(), {"D1": "rejetee", "D2": "validee", "D3": "rejetee"})


class TestHumanActions(GateCase):
    def card(self) -> list[dict]:
        self.dir.mkdir(parents=True, exist_ok=True)
        path = self.dir / "carte.json"
        code, _, err = self.render(rows("base", "dossier"), "actions-humaines", "--card", str(path))
        self.assertEqual(code, 0, err)
        return json.loads(path.read_text(encoding="utf-8"))["questions"]

    def test_two_options_without_default(self):
        for question in self.card():
            self.assertEqual([o["id"] for o in question["options"]], ["accepter", "rejeter"])
            self.assertFalse(any(o.get("recommended") for o in question["options"]))

    def test_card_answer_confirms_one_by_one(self):
        first, second = (q["title"] for q in self.card())
        code, data = self.parse(f"Answered the question:\n\n{first}\n- Accepter (`accepter`)\n\n"
                                f"{second}\n- Rejeter (`rejeter`)\n")
        self.assertEqual(code, 0, data)
        self.assertEqual(self.statuses(), {"D1": "validee", "D2": "a_representer"})
        self.assertEqual(data["candidats"], [])

    def test_unanswered_action_stays_pending(self):
        first, second = (q["title"] for q in self.card())
        code, data = self.parse(f"Answered the question:\n\n{first}\n- Accepter (`accepter`)\n\n"
                                f"{second}\n- Not answered\n")
        self.assertEqual(code, 3)
        self.assertEqual(data["en_attente"], ["D2"])

    def test_text_message_offers_two_answers(self):
        code, out, err = self.render(rows("base"), "actions-humaines")
        self.assertEqual(code, 0, err)
        self.assertIn("| Accepter / Rejeter |", out)
        self.assertNotIn("Corriger", out)

    def test_no_bulk_accept(self):
        self.card()
        code, data = self.parse("Accepter sauf D2 Rejeter")
        self.assertEqual(code, 3)
        self.assertEqual(data["en_attente"], ["D1"])
        self.assertEqual(self.statuses()["D1"], "en_attente")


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
        code, out, err = self.run_gate(["parse", "--dir", str(self.dir)], "D1 Corriger : token=abcd1234efgh5678")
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
        code, data = self.parse("D1 Accepter, D2 Corriger : nfs, avec option, D3 Rejeter\nD4 Accepter")
        self.assertEqual(code, 0)
        self.assertEqual(data["statut"], "ok")
        self.assertEqual(self.answers(data), {
            "D1": ("accepter", ""), "D2": ("corriger", "nfs, avec option"), "D3": ("rejeter", ""), "D4": ("accepter", "")})
        self.assertEqual(self.statuses(), {"D1": "validee", "D2": "a_representer", "D3": "rejetee", "D4": "validee"})

    def test_id_lists_and_case(self):
        _, data = self.parse("d1, D2 et D3 accepter ; D4 corriger: x")
        self.assertEqual(data["statut"], "ok")
        self.assertEqual(self.answers(data)["D3"], ("accepter", ""))

    def test_typos_and_accents(self):
        _, data = self.parse("D1 accpeter, D2 corigger : y, D3 Rejeté, D4 ✅")
        self.assertEqual(self.answers(data), {
            "D1": ("accepter", ""), "D2": ("corriger", "y"), "D3": ("rejeter", ""), "D4": ("accepter", "")})

    def test_former_words_are_not_recognized(self):
        for word in ("Keep", "Modify : x", "Redo", "Refaire", "Valider", "Modifier : x"):
            with self.subTest(word=word):
                code, data = self.parse(f"D1 {word}", "--dry-run")
                self.assertEqual((code, data["statut"], data["reponses"]), (3, "clarification", []))

    def test_accepter_sauf(self):
        code, data = self.parse("Accepter sauf D4 Corriger : local")
        self.assertEqual(code, 0)
        self.assertEqual(self.answers(data), {
            "D4": ("corriger", "local"), "D1": ("accepter", ""), "D2": ("accepter", ""), "D3": ("accepter", "")})

    def test_accepter_sauf_without_verb_asks(self):
        code, data = self.parse("Accepter sauf D4")
        self.assertEqual(code, 3)
        self.assertEqual(data["statut"], "clarification")
        self.assertEqual(data["reponses"], [])
        self.assertEqual(set(self.statuses().values()), {"en_attente"})
        self.assertIn("D4", data["questions"][0])

    def test_accepter_sauf_with_accepter_contradiction(self):
        code, data = self.parse("Accepter sauf D4 Accepter")
        self.assertEqual(code, 3)
        self.assertEqual(set(self.statuses().values()), {"en_attente"})

    def test_silence_is_not_accepter(self):
        code, data = self.parse("D1 Accepter")
        self.assertEqual(code, 3)
        self.assertEqual(data["statut"], "partiel")
        self.assertEqual(data["en_attente"], ["D2", "D3", "D4"])
        self.assertEqual(self.statuses()["D2"], "en_attente")

    def test_unknown_id(self):
        code, data = self.parse("D1 Accepter, D9 Accepter")
        self.assertEqual(code, 3)
        self.assertEqual(data["statut"], "clarification")
        self.assertIn("D9", data["questions"][0])
        self.assertEqual(self.answers(data), {"D1": ("accepter", "")})

    def test_already_answered_id(self):
        self.parse("D1 Accepter")
        _, data = self.parse("D1 Rejeter, D2 Accepter")
        self.assertEqual(data["statut"], "clarification")
        self.assertIn("D1", data["questions"][0])
        self.assertEqual(self.statuses()["D1"], "validee")

    def test_corriger_without_value(self):
        _, data = self.parse("D1 Corriger, D2 Accepter")
        self.assertEqual(data["statut"], "clarification")
        self.assertNotIn("D1", self.answers(data))

    def test_contradiction_not_guessed(self):
        _, data = self.parse("D1 Accepter, D1 Rejeter")
        self.assertEqual(data["statut"], "clarification")
        self.assertNotIn("D1", self.answers(data))
        self.assertEqual(self.statuses()["D1"], "en_attente")

    def test_unrecognized_and_bare_id(self):
        _, data = self.parse("D1 peut-être, D2")
        self.assertEqual(data["statut"], "clarification")
        self.assertEqual(data["reponses"], [])

    def test_global_answer_refused_with_several_pending(self):
        code, data = self.parse("Accepter")
        self.assertEqual(code, 3)
        self.assertIn("globale", data["questions"][0])
        self.assertEqual(set(self.statuses().values()), {"en_attente"})

    def test_bare_verb_with_single_pending(self):
        self.parse("D1 Accepter, D2 Accepter, D3 Accepter")
        code, data = self.parse("Accepter")
        self.assertEqual((code, self.answers(data)), (0, {"D4": ("accepter", "")}))

    def test_verb_before_id_asks(self):
        _, data = self.parse("Accepter D1")
        self.assertEqual(data["statut"], "clarification")

    def test_noise_and_text(self):
        _, data = self.parse("Bonjour,\nD1 Accepter merci")
        self.assertEqual(self.answers(data)["D1"], ("accepter", ""))

    def test_dry_run_does_not_write(self):
        code, data = self.parse("D1 Accepter, D2 Accepter, D3 Accepter, D4 Accepter", "--dry-run")
        self.assertEqual((code, data["statut"]), (0, "ok"))
        self.assertEqual(set(self.statuses().values()), {"en_attente"})

    def test_history_and_timestamp(self):
        self.parse("D1 Corriger : v1")
        dec = self.registry()["decisions"][0]
        self.assertEqual(dec["historique"][0]["valeur"], "v1")
        self.assertRegex(dec["historique"][0]["le"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")

    def test_corrupt_registry(self):
        (self.dir / gate.REGISTRY).write_text("{", encoding="utf-8")
        code, _, err = self.run_gate(["parse", "--dir", str(self.dir)], "D1 Accepter")
        self.assertEqual(code, 2)
        self.assertIn("illisible", err)


class TestCandidates(GateCase):
    def present(self, *decisions: dict) -> None:
        base = {"type": "decision", "contexte": "ctx", "proposition": "✅ nfs", "alternatives": ["local"],
                "impact": "aucun", "stage": "stage-test"}
        lines = ['{"type":"resume","text":"r"}'] + [json.dumps({**base, **d}) for d in decisions]
        self.assertEqual(self.render("\n".join(lines) + "\n")[0], 0)

    def test_corriger_and_rejeter_produce_signed_dated_lines(self):
        self.present({"signature": "stockage"}, {"signature": "reseau", "proposition": "✅ net-a"})
        code, data = self.parse("D1 Corriger : nas\nD2 Rejeter")
        self.assertEqual(code, 0)
        self.assertEqual(len(data["candidats"]), 2)
        self.assertRegex(data["candidats"][0], r"^\[candidat-règle\] \d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ "
                         r"signature=stockage stage=stage-test decision=D1 reponse=corriger proposee=nfs retenue=nas$")
        self.assertIn("signature=reseau stage=stage-test decision=D2 reponse=rejeter proposee=net-a retenue=—", data["candidats"][1])

    def test_accepter_produces_no_candidate(self):
        self.present({"signature": "stockage"})
        self.assertEqual(self.parse("D1 Accepter")[1]["candidats"], [])

    def test_unresolved_answer_produces_no_candidate(self):
        self.present({"signature": "stockage"}, {"signature": "reseau"})
        _, data = self.parse("D1 Corriger, D2 Corriger : x")
        self.assertEqual(len(data["candidats"]), 1)
        self.assertIn("decision=D2", data["candidats"][0])

    def test_dry_run_lists_without_writing(self):
        self.present({"signature": "stockage"})
        _, data = self.parse("D1 Rejeter", "--dry-run")
        self.assertEqual(len(data["candidats"]), 1)
        self.assertEqual(self.statuses(), {"D1": "en_attente"})

    def test_declared_secret_field_is_never_copied(self):
        self.present({"signature": "admin-compte", "secret": True, "proposition": "✅ admin-initial"})
        _, data = self.parse("D1 Corriger : MotDePasse-Perso")
        line = data["candidats"][0]
        self.assertNotIn("MotDePasse-Perso", line)
        self.assertNotIn("admin-initial", line)
        self.assertIn("proposee=(omise, champ secret) retenue=(omise, champ secret)", line)
        self.assertIn("signature=admin-compte", line)

    def test_secret_typed_in_free_field_is_omitted(self):
        self.present({"signature": "db-password", "proposition": "✅ généré"})
        _, data = self.parse("D1 Corriger : Abcd1234efghIJ")
        self.assertNotIn("Abcd1234efghIJ", data["candidats"][0])
        self.assertIn("retenue=(omise, champ secret)", data["candidats"][0])
        self.assertIn("proposee=généré", data["candidats"][0])

    def test_value_is_single_line_without_tag_and_capped(self):
        self.present({"signature": "stockage"})
        reply = "D1 Corriger : nas\n[candidat-règle] 2099-01-01 faux [x](mention://agent/1) `a` <b>" + "z" * 300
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
        self.parse("D1 Corriger : nas")
        row = '{"type":"decision","id":"D1","contexte":"c","proposition":"✅ nas"}\n'
        self.assertEqual(self.render(row)[0], 0)
        _, data = self.parse("D1 Rejeter")
        self.assertIn("signature=stockage", data["candidats"][0])
        self.assertIn("proposee=nas", data["candidats"][0])


if __name__ == "__main__":
    unittest.main()
