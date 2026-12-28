"""Formateur, lint, sensors `lint-<type>` et preuve de forme seule (faux outils, sans réseau)."""

from __future__ import annotations

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("SENSORS_SOURCE_COMMIT", "test")

import forme_seule  # noqa: E402
import format_livrable  # noqa: E402
import lint_livrable  # noqa: E402
import sensor  # noqa: E402
from sensorlib import outillage  # noqa: E402
from sensorlib.common import GAP, OK, UNAVAILABLE  # noqa: E402

# Faux outils : « non formaté » = présence d'un espace en fin de ligne.
FAKES = {
    "prettier": f"""case "$1" in --version) echo {outillage.PRETTIER_VERSION}; exit 0;; esac
for f; do :; done
case " $* " in *" --check "*) if grep -q ' $' "$f"; then exit 1; fi; exit 0;; esac; sed -i 's/ *$//' "$f" """,
    "yamllint": """for f; do :; done; grep -n ' $' "$f" && exit 1; exit 0""",
    "terraform": """for f; do :; done
if [ "$2" = -check ]; then grep -q ' $' "$f" && exit 3; exit 0; fi; sed -i 's/ *$//' "$f" """,
    "ansible-lint": """for f; do :; done; case "$1" in --fix) sed -i 's/ *$//' "$f";; esac
grep -q ' $' "$f" && exit 2; exit 0""",
}


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "projet"
        self.bin = Path(tmp.name) / "bin"
        self.bin.mkdir()
        self.write(".yamllint", "extends: default\n")
        for name, body in FAKES.items():
            (self.bin / name).write_text(f"#!/bin/sh\n{body}\n")
            (self.bin / name).chmod(0o755)
        patcher = mock.patch.dict(os.environ, {"PATH": f"{self.bin}{os.pathsep}{os.environ['PATH']}",
                                               "PRETTIER_BIN": ""})
        patcher.start()
        self.addCleanup(patcher.stop)

    def write(self, rel: str, text: str) -> Path:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def cli(self, module, type_: str, rel: str) -> int:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return module.main(["--type", type_, "--root", str(self.root), "--path", rel])

    def passage(self, type_: str, rel: str) -> str:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            sensor.main(["--root", str(self.root), "fire", f"lint-{type_}", "--format", "json",
                         "--path", str(self.root / rel)])
        return json.loads(out.getvalue())["verdict"]


CASES = {"compose": ".a-valider/T-1/app/app.yml", "terraform": ".a-valider/T-1/app/config.tfvars",
         "ansible": "ansible/playbooks/play.yml"}


class Passage(Base):
    def test_formate_puis_lint_puis_conforme(self):
        for type_, rel in CASES.items():
            with self.subTest(type_):
                self.write(rel, "a: 1   \n")
                self.assertEqual(self.cli(lint_livrable, type_, rel), 1)
                self.assertEqual(self.cli(format_livrable, type_, rel), 0)
                self.assertEqual(self.cli(lint_livrable, type_, rel), 0)
                self.assertEqual(self.passage(type_, rel), OK)

    def test_outils_non_executes(self):
        self.write(CASES["compose"], "a: 1\n")
        self.assertEqual(self.passage("compose", CASES["compose"]), GAP)

    def test_preuve_de_formatage_non_declarative(self):
        rel = CASES["compose"]
        path = self.write(rel, "a: 1   \n")
        for step in ("format", "lint"):
            outillage.record(path, "compose", step)
        (self.bin / "yamllint").write_text("#!/bin/sh\nexit 0\n")
        self.assertEqual(self.passage("compose", rel), GAP)

    def test_type_selon_le_dossier(self):
        self.assertEqual(outillage.kind_of(".a-valider/T-1/ansible/docker-compose.yml"), "compose")
        self.assertEqual(outillage.kind_of("docker/stacks/ansible-semaphore/s.yml"), "compose")
        self.assertEqual(outillage.kind_of("ansible/playbooks/p.yml"), "ansible")

    def test_fichier_modifie_apres_les_outils(self):
        rel = CASES["terraform"]
        self.write(rel, "a = 1\n")
        self.cli(format_livrable, "terraform", rel)
        self.cli(lint_livrable, "terraform", rel)
        self.write(rel, "a = 2\n")
        self.assertEqual(self.passage("terraform", rel), GAP)

    def test_outil_absent_indisponible(self):
        rel = CASES["compose"]
        self.write(rel, "a: 1\n")
        (self.bin / "prettier").unlink()
        with mock.patch.dict(os.environ, {"PATH": str(self.bin)}):
            self.assertEqual(self.cli(format_livrable, "compose", rel), 3)

    def test_version_de_prettier_fixee(self):
        rel = CASES["compose"]
        self.write(rel, "a: 1\n")
        (self.bin / "prettier").write_text("#!/bin/sh\necho 2.0.0\n")
        self.assertEqual(self.cli(format_livrable, "compose", rel), 3)

    def test_type_et_perimetre_controles(self):
        self.write(CASES["compose"], "a: 1\n")
        self.assertEqual(self.cli(format_livrable, "terraform", CASES["compose"]), 2)
        self.assertEqual(self.cli(format_livrable, "compose", "../bin/prettier"), 2)
        self.assertEqual(self.passage("terraform", CASES["compose"]), UNAVAILABLE)

    def test_bloquant_sur_tous_les_scopes(self):
        manifests = sensor.load_manifests()
        for type_ in outillage.TYPES:
            self.assertEqual(sensor.resolve_severity(manifests[f"lint-{type_}"], "stack-update"), "blocking")


class FormeSeule(Base):
    def verdict(self, name: str, before: str, after: str) -> int:
        a, b = self.write(f"avant/{name}", before), self.write(f"apres/{name}", after)
        with contextlib.redirect_stdout(io.StringIO()):
            return forme_seule.main([str(a), str(b)])

    def test_yaml(self):
        before = "# titre\na:    [1, 2]   # note\nb: 'x # pas un commentaire'\n"
        self.assertEqual(self.verdict("s.yml", before, "# titre\na: [1, 2] # note\nb: \"x # pas un commentaire\"\n"), 0)
        self.assertEqual(self.verdict("s.yml", before, before.replace("[1, 2]", "[1, 3]")), 1)
        self.assertEqual(self.verdict("s.yml", before, before.replace("# note", "# autre")), 1)
        self.assertEqual(self.verdict("s.yml", "a: 1\n", "a: true\n"), 1)
        self.assertEqual(self.verdict("s.yml", "a: |\n  x\n", "a: |\n  x  \n"), 1)
        self.assertEqual(self.verdict("s.yml", "a: 1\n", "a: 2\na: 1\n"), 2)
        self.assertEqual(self.verdict("s.yml", "a: !vault x\n", "a: !vault x\n"), 2)

    def test_alias_en_cascade_refuses(self):
        bomb = "a0: &a0 [x,x,x,x,x,x,x,x,x]\n" + "".join(
            f"a{i}: &a{i} [{','.join([f'*a{i-1}'] * 9)}]\n" for i in range(1, 10))
        self.assertEqual(self.verdict("s.yml", bomb, bomb), 2)

    def test_terraform(self):
        self.assertEqual(self.verdict("c.tfvars", "a = 1   \n", "a = 1\n"), 0)
        self.assertEqual(self.verdict("c.tfvars", "a = 1\n", "a = 2\n"), 1)

    def test_autre_type(self):
        self.assertEqual(self.verdict("adr.md", "a\n", "a\n"), 2)


if __name__ == "__main__":
    unittest.main()
