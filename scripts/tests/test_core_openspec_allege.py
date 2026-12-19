"""OpenSpec allégé du workflow `core` : modes, condition de saut, lot sous `poc` et `express`.

Contrôle statique des fiches réelles de `core` : `python3 -m unittest discover -s scripts/tests`.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import stage_lint  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
CORE = REPO / "core"
PHRASE_LOT = "avant** l'ouverture du contrôle final"


def stages() -> dict[str, stage_lint.Stage]:
    found = {}
    for path in sorted((CORE / "common" / "stages").glob("*/*.md")):
        st = stage_lint.load_stage(path, REPO, "core")
        found[st.slug] = st
    return found


def body(st: stage_lint.Stage) -> str:
    return "\n".join(text for _, text in st.body)


class CoreOpenspecAllegeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.stages = stages()

    def test_contexte_inline_et_saute_sans_specs(self):
        st = self.stages["openspec-context"]
        self.assertEqual(st.meta["mode"], "inline")
        self.assertEqual(st.meta["execution"], "CONDITIONAL")
        self.assertIn("openspec/specs/", st.meta["condition"])
        text = body(st)
        self.assertIn("stage sauté", text)
        self.assertIn("openspec-context sauté : aucune spec", text)

    def test_proposition_subagent_au_front_matter_inline_sous_poc_et_express(self):
        st = self.stages["openspec-proposal"]
        self.assertEqual(st.meta["mode"], "subagent")
        self.assertIn("Sous `express` et `poc`** : exécution `inline`", body(st))

    def test_artefact_du_contexte_reste_facultatif_en_aval(self):
        for slug, st in self.stages.items():
            for item in st.meta.get("consumes") or []:
                if isinstance(item, dict) and item.get("artifact") == "capacites_touchees":
                    self.assertFalse(item.get("required"), slug)

    def test_phrase_du_lot_dans_les_deux_fichiers(self):
        handoff = body(self.stages["consolidation-handoff"])
        scopes = (CORE / "common" / "protocols" / "scopes-and-axes.md").read_text(encoding="utf-8")
        for name, text in (("consolidation-handoff", handoff), ("scopes-and-axes", scopes)):
            self.assertIn("unique unité de travail", text, name)
            self.assertIn("liste des fichiers modifiés", text, name)
            self.assertIn(PHRASE_LOT, text, name)

    def test_gates_humains_inchanges(self):
        gates = {}
        for slug, st in self.stages.items():
            gates.setdefault(st.meta.get("human_gate"), set()).add(slug)
        self.assertEqual(gates["granular"], {"openspec-proposal", "design-and-decisions", "consolidation-handoff"})
        self.assertEqual(gates["light"], {"intent-scope-approval"})
        self.assertEqual(gates["explicit"], {"deployment-under-validation"})
        self.assertEqual(len(self.stages), 20)


if __name__ == "__main__":
    unittest.main()
