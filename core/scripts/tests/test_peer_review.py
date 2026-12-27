"""Tests de `peer_review.py` : `python3 -m unittest discover -s core/scripts/tests`."""

from __future__ import annotations

import io
import json
import re
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent
REPO = SCRIPTS.parents[1]
PROTOCOL = REPO / "core" / "common" / "protocols" / "architecture-checklist.md"
sys.path.insert(0, str(SCRIPTS))

import peer_review as pr  # noqa: E402

ALICE = "11111111-1111-4111-8111-111111111111"
BOB = "22222222-2222-4222-8222-222222222222"
CAROL = "33333333-3333-4333-8333-333333333333"
AGENT = "44444444-4444-4444-8444-444444444444"


def mention(uid: str, kind: str = "member") -> str:
    return f"[@x](mention://{kind}/{uid})"


class Base(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.projet = Path(self.tmp.name) / "odc"
        self.projet.mkdir()
        self.n = 0

    def annonce(self, author: str, content: str = "Relu : DAS.", author_type: str = "member", **extra) -> str:
        self.n += 1
        record = {"id": f"c-{self.n:04d}", "author_type": author_type, "author_id": author, "content": content, **extra}
        path = self.projet / "exports" / f"c{self.n}.json"
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps(record), encoding="utf-8")
        return str(path.relative_to(self.projet))

    def call(self, *argv: str) -> tuple[int, dict | None, str]:
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = pr.main(list(argv))
        return code, (json.loads(out.getvalue()) if out.getvalue() else None), err.getvalue()

    def write(self, cmd: str, annonce: str, element: str = "livrable-das", *extra: str) -> tuple[int, dict | None, str]:
        return self.call(cmd, "--projet", str(self.projet), "--issue", "HOM-1", "--element", element,
                         "--annonce", annonce, *extra)

    def part(self, element: str = "livrable-das") -> tuple[int, dict]:
        code, out, _ = self.call("lire", "--projet", str(self.projet), "--issue", "HOM-1")
        return code, out["elements"][element]

    @property
    def state(self) -> Path:
        return self.projet / ".a-valider" / "HOM-1" / pr.OUTPUT_NAME


class ElementsTests(Base):
    def test_quinze_elements_alignes_sur_la_section_2_du_protocole(self) -> None:
        text = PROTOCOL.read_text(encoding="utf-8")
        section = text.split("## 2.", 1)[1].split("\n> ", 1)[0]
        labels = []
        for line in section.splitlines():
            m = re.match(r"^- \*\*(.+?)\*\*(?: — (.+))?$", line)
            if not m:
                continue
            items = [m.group(1)] if not m.group(2) else [re.sub(r"\*\*|\s*\(.*élément décomposé.*\)", "", i).strip()
                                                         for i in m.group(2).split(" · ")]
            labels.extend(items)
        self.assertEqual(labels, [label for _, label in pr.ELEMENTS.values()])
        self.assertEqual(len(pr.ELEMENTS), 15)

    def test_commande_elements(self) -> None:
        code, out, _ = self.call("elements")
        self.assertEqual((code, len(out)), (0, 15))


class ConstaterTests(Base):
    def test_pair_auteur_sans_mention(self) -> None:
        code, out, _ = self.write("constater", self.annonce(ALICE))
        self.assertEqual((code, out["part"], out["pair"], out["motif"]), (0, 1, ALICE, "revue_constatee"))
        code, value = self.part()
        self.assertEqual((code, value["part"], value["pair"], value["reference"]), (0, 1, ALICE, "c-0001"))

    def test_pair_mentionne_rapporte_par_un_autre_humain(self) -> None:
        code, out, _ = self.write("constater", self.annonce(ALICE, f"{mention(BOB)} a relu le DAS."))
        self.assertEqual((code, out["pair"]), (0, BOB))

    def test_mention_d_agent_ignoree(self) -> None:
        code, out, _ = self.write("constater", self.annonce(ALICE, f"relu avec {mention(AGENT, 'agent')}"))
        self.assertEqual((code, out["pair"]), (0, ALICE))

    def test_auteur_agent_refuse(self) -> None:
        code, out, err = self.write("constater", self.annonce(AGENT, author_type="agent"))
        self.assertEqual((code, out), (2, None))
        self.assertIn("aucun agent", err)
        self.assertFalse(self.state.exists())

    def test_type_inconnu_refuse(self) -> None:
        code, _, _ = self.write("constater", self.annonce(ALICE, author_type="system"))
        self.assertEqual(code, 2)

    def test_pair_ambigu_refuse(self) -> None:
        code, _, err = self.write("constater", self.annonce(ALICE, f"{mention(BOB)} et {mention(CAROL)}"))
        self.assertEqual(code, 2)
        self.assertIn("ambigu", err)
        self.assertFalse(self.state.exists())

    def test_meme_humain_mentionne_deux_fois(self) -> None:
        code, out, _ = self.write("constater", self.annonce(ALICE, f"{mention(BOB)} {mention(BOB)}"))
        self.assertEqual((code, out["pair"]), (0, BOB))

    def test_element_inconnu_refuse(self) -> None:
        code, _, err = self.write("constater", self.annonce(ALICE), "livrable-inconnu")
        self.assertEqual(code, 2)
        self.assertIn("élément inconnu", err)

    def test_enregistrement_invalide(self) -> None:
        bad = self.projet / "exports" / "bad.json"
        bad.parent.mkdir(exist_ok=True)
        for text in ("{", "[]", json.dumps({"id": "c-1", "author_type": "member", "content": "x"}),
                     json.dumps({"id": "c-1", "author_type": "member", "author_id": "a b", "content": "x"})):
            with self.subTest(text=text):
                bad.write_text(text, encoding="utf-8")
                self.assertEqual(self.write("constater", "exports/bad.json")[0], 2)

    def test_enregistrement_hors_projet_ou_lien(self) -> None:
        outside = Path(self.tmp.name) / "dehors.json"
        outside.write_text(json.dumps({"id": "c-1", "author_type": "member", "author_id": ALICE, "content": ""}))
        self.assertEqual(self.write("constater", str(outside))[0], 2)
        link = self.projet / "lien.json"
        link.symlink_to(outside)
        self.assertEqual(self.write("constater", "lien.json")[0], 2)

    def test_export_de_fil(self) -> None:
        thread = [{"id": "c-0001", "author_type": "agent", "author_id": AGENT, "content": "question"},
                  {"id": "c-0002", "author_type": "member", "author_id": ALICE, "content": f"{mention(BOB)} a relu"}]
        path = self.projet / "fil.json"
        path.write_text(json.dumps(thread), encoding="utf-8")
        self.assertEqual(self.write("constater", "fil.json")[0], 2)
        code, out, _ = self.write("constater", "fil.json", "livrable-das", "--commentaire", "c-0002")
        self.assertEqual((code, out["pair"], out["reference"]), (0, BOB, "c-0002"))
        self.assertEqual(self.write("constater", "fil.json", "livrable-das", "--commentaire", "c-0001")[0], 2)
        self.assertEqual(self.write("constater", "fil.json", "livrable-das", "--commentaire", "c-9999")[0], 2)

    def test_commentaire_ne_correspond_pas(self) -> None:
        self.assertEqual(self.write("constater", self.annonce(ALICE), "livrable-das", "--commentaire", "c-9999")[0], 2)


class AcceptationTests(Base):
    def test_acceptant_distinct_garde_la_part(self) -> None:
        self.write("constater", self.annonce(ALICE, f"{mention(BOB)} a relu"))
        code, out, _ = self.write("accepter", self.annonce(ALICE))
        self.assertEqual((code, out["part"], out["acceptant"]), (0, 1, ALICE))

    def test_acceptant_pair_apres_revue(self) -> None:
        self.write("constater", self.annonce(ALICE, f"{mention(BOB)} a relu"))
        code, out, _ = self.write("accepter", self.annonce(BOB))
        self.assertEqual((code, out["part"], out["motif"]), (0, 0, "pair_egal_acceptant"))
        self.assertTrue(out["avertissements"])
        self.assertEqual(self.part()[1]["part"], 0)

    def test_revue_apres_acceptation_par_le_pair(self) -> None:
        self.write("accepter", self.annonce(ALICE))
        code, out, _ = self.write("constater", self.annonce(ALICE))
        self.assertEqual((code, out["part"], out["motif"]), (0, 0, "pair_egal_acceptant"))
        code, out, _ = self.write("constater", self.annonce(ALICE, f"{mention(BOB)} a relu"))
        self.assertEqual((out["part"], out["pair"]), (1, BOB))

    def test_acceptant_agent_refuse(self) -> None:
        self.assertEqual(self.write("accepter", self.annonce(AGENT, author_type="agent"))[0], 2)

    def test_acceptation_ne_cree_pas_de_part(self) -> None:
        code, out, _ = self.write("accepter", self.annonce(ALICE))
        self.assertEqual((code, out["part"]), (0, 0))

    def test_elements_independants(self) -> None:
        self.write("constater", self.annonce(ALICE), "cadrage")
        self.write("accepter", self.annonce(ALICE), "livrable-das")
        self.assertEqual(self.part("cadrage")[1]["part"], 1)


class RetraitEtLectureTests(Base):
    def test_retrait(self) -> None:
        self.write("constater", self.annonce(ALICE))
        code, out, _ = self.write("retirer", self.annonce(BOB))
        self.assertEqual((code, out["part"], out["motif"], out["pair"]), (0, 0, "retiree", None))

    def test_retrait_par_un_agent_refuse(self) -> None:
        self.write("constater", self.annonce(ALICE))
        self.assertEqual(self.write("retirer", self.annonce(AGENT, author_type="agent"))[0], 2)
        self.assertEqual(self.part()[1]["part"], 1)

    def test_lire_fichier_absent(self) -> None:
        code, out, _ = self.call("lire", "--projet", str(self.projet), "--issue", "HOM-1")
        self.assertEqual(code, 1)
        self.assertEqual({v["part"] for v in out["elements"].values()}, {0})
        self.assertEqual(len(out["elements"]), 15)
        self.assertEqual(out["motif"], "non_evalue:fichier_absent")

    def test_fichier_modifie_toutes_parts_a_zero(self) -> None:
        self.write("constater", self.annonce(ALICE))
        data = json.loads(self.state.read_text(encoding="utf-8"))
        data["elements"]["cadrage"] = {**data["elements"]["livrable-das"]}
        self.state.write_text(json.dumps(data), encoding="utf-8")
        code, out, _ = self.call("lire", "--projet", str(self.projet), "--issue", "HOM-1")
        self.assertEqual((code, out["motif"]), (1, "non_evalue:fichier_modifie"))
        self.assertEqual({v["part"] for v in out["elements"].values()}, {0})
        self.assertEqual(self.write("constater", self.annonce(ALICE))[0], 2)

    def test_part_1_sans_pair_invalide(self) -> None:
        self.write("constater", self.annonce(ALICE))
        data = json.loads(self.state.read_text(encoding="utf-8"))
        data["elements"]["livrable-das"]["pair"] = None
        data["empreinte"] = pr.fingerprint(data)
        self.state.write_text(json.dumps(data), encoding="utf-8")
        self.assertEqual(self.part()[0], 1)

    def test_historique_complet(self) -> None:
        self.write("constater", self.annonce(ALICE))
        self.write("accepter", self.annonce(ALICE))
        self.write("retirer", self.annonce(BOB))
        history = json.loads(self.state.read_text(encoding="utf-8"))["historique"]
        self.assertEqual([h["action"] for h in history], ["constater", "accepter", "retirer"])
        self.assertEqual([(h["avant"], h["apres"]) for h in history], [(0, 1), (1, 0), (0, 0)])
        self.assertTrue(all(h["empreinte_annonce"] and h["reference"] for h in history))
        self.assertNotIn("Relu", self.state.read_text(encoding="utf-8"))

    def test_ecriture_concurrente_refusee(self) -> None:
        self.write("constater", self.annonce(ALICE), "cadrage")
        real = pr.read_existing
        calls = {"n": 0}

        def racing(path: Path):
            # Écriture d'un autre processus entre la lecture et le verrou : simulée sans repasser par le verrou
            # (un second `flock` du même processus attendrait le premier, interblocage).
            calls["n"] += 1
            if calls["n"] == 2:
                data, _ = real(path)
                data["elements"]["projet-couts"] = {**data["elements"]["cadrage"]}
                pr.write_output(path, data)
            return real(path)

        with mock.patch.object(pr, "read_existing", side_effect=racing):
            code, _, err = self.write("constater", self.annonce(BOB), "projet-risques")
        self.assertEqual(code, 2)
        self.assertIn("ecriture_concurrente", err)
        self.assertEqual(self.part("projet-couts")[1]["part"], 1)
        self.assertEqual(self.part("projet-risques")[1]["part"], 0)

    def test_mention_citee_ignoree(self) -> None:
        for content in (f"> {mention(BOB)} a relu", f"voir `{mention(BOB)}`", f"```\n{mention(BOB)}\n```", f"```\n{mention(BOB)}", f"voir ``{mention(BOB)}``"):
            with self.subTest(content=content):
                code, out, _ = self.write("constater", self.annonce(ALICE, content))
                self.assertEqual((code, out["pair"]), (0, ALICE))

    def test_casse_des_identifiants(self) -> None:
        self.write("constater", self.annonce(ALICE, f"[@x](mention://member/{BOB.upper()})"))
        code, out, _ = self.write("accepter", self.annonce(BOB))
        self.assertEqual((code, out["part"]), (0, 0))

    def test_etat_mal_forme_sans_trace(self) -> None:
        self.write("constater", self.annonce(ALICE))
        for patch in ({"motif": ["x"]}, {"part": True}, {"acceptant": ALICE}):
            with self.subTest(patch=patch):
                data = json.loads(self.state.read_text(encoding="utf-8"))
                data["elements"]["livrable-das"].update(patch)
                data["empreinte"] = pr.fingerprint(data)
                bad = self.projet / ".a-valider" / "HOM-2" / pr.OUTPUT_NAME
                bad.parent.mkdir(parents=True, exist_ok=True)
                bad.write_text(json.dumps(data), encoding="utf-8")
                code, out, _ = self.call("lire", "--projet", str(self.projet), "--issue", "HOM-2")
                self.assertEqual((code, out["motif"]), (1, "non_evalue:fichier_invalide"))

    def test_annonce_trop_imbriquee(self) -> None:
        path = self.projet / "deep.json"
        path.write_text("[" * 100000 + "]" * 100000, encoding="utf-8")
        self.assertEqual(self.write("constater", "deep.json")[0], 2)

    def test_lire_issue_invalide(self) -> None:
        code, out, _ = self.call("lire", "--projet", str(self.projet), "--issue", "../x")
        self.assertEqual((code, {v["part"] for v in out["elements"].values()}), (1, {0}))

    def test_issue_refusee(self) -> None:
        code, _, _ = self.call("constater", "--projet", str(self.projet), "--issue", "../x", "--element", "cadrage",
                               "--annonce", self.annonce(ALICE))
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
