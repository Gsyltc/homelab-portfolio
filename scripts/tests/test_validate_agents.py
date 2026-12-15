"""Tests de scripts/validate_agents.py : périmètre des fiches d'agents."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import validate_agents  # noqa: E402


class AgentsCommunsTest(unittest.TestCase):
    def test_common_agents_dans_le_perimetre(self) -> None:
        rel = {p.relative_to(validate_agents.ROOT).as_posix() for p in validate_agents.agent_files()}
        self.assertIn("common/agents/notification-agent.md", rel)
        self.assertIn("common/agents/archiving-agent.md", rel)

    def test_common_agents_valides(self) -> None:
        for p in (validate_agents.ROOT / "common" / "agents").glob("*-agent.md"):
            self.assertEqual(validate_agents.validate(p), [], p.name)

    def test_common_agents_agnostiques(self) -> None:
        for p in (validate_agents.ROOT / "common" / "agents").glob("*-agent.md"):
            text = p.read_text(encoding="utf-8")
            for motif in ("core/common", "conductor.md", "delivery-handoff", "consolidation-handoff"):
                self.assertNotIn(motif, text, f"{p.name} cite {motif}")


if __name__ == "__main__":
    unittest.main()
