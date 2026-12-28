"""Tests de workflow_check.py : `python3 -m unittest discover -s scripts/tests -p 'test_workflow_check.py'`."""

from __future__ import annotations

import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import workflow_check as wc  # noqa: E402

WF = "core"
GOV_OK = "# Gouvernance\n" + "\n".join(f"- SG-{k} : clause" for k in range(1, 7)) + "\n- Aucune action sans validation humaine.\n"
AGENT = '---\nname: {name}\ndisplay_name: "{display}"\ndescription: x\n---\n\nCorps\n'


def write(root: Path, rel: str, text: str) -> Path:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return p


def sain(root: Path) -> None:
    """Workflow minimal conforme : un protocole de gouvernance, un agent et un scope référencés."""
    write(root, f"{WF}/common/protocols/governance-security.md", GOV_OK)
    write(root, f"{WF}/common/conductor.md", "# Conducteur\nVoir [gouvernance](protocols/governance-security.md), `chef-agent`, scope standard, protocole stage-protocol.\n")
    write(root, f"{WF}/agents/chef-agent.md", AGENT.format(name="chef-agent", display="Chef"))
    write(root, f"{WF}/scopes/standard.md", "# standard\n")
    write(root, f"{WF}/common/protocols/stage-protocol.md", "# Protocole\nLe Chef suit le scope standard et la gouvernance governance-security.\n")


def verdict(check: wc.Check) -> str:
    return check.verdict


class TmpRepo(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        sain(self.root)

    def tearDown(self):
        self._tmp.cleanup()

    def texts(self, check: wc.Check) -> str:
        return "\n".join(t for _, t in check.details)


class TestLinks(TmpRepo):
    def test_sain(self):
        self.assertEqual(verdict(wc.check_links(self.root, WF)), wc.OK)

    def test_lien_casse(self):
        write(self.root, f"{WF}/common/protocols/x.md", "Voir [absent](absent.md).\n")
        c = wc.check_links(self.root, WF)
        self.assertEqual(verdict(c), wc.BLOQUANT)
        self.assertIn("absent.md", self.texts(c))

    def test_lien_dans_bloc_de_code_ignore(self):
        write(self.root, f"{WF}/common/protocols/x.md", "```md\n[absent](absent.md)\n```\nCode `[a](b.md)`.\n")
        self.assertEqual(verdict(wc.check_links(self.root, WF)), wc.OK)

    def test_lien_externe_et_ancre_ignores(self):
        write(self.root, f"{WF}/common/protocols/x.md", "[a](https://exemple.org/x.md) [b](#ancre) [c](gabarit)\n")
        self.assertEqual(verdict(wc.check_links(self.root, WF)), wc.OK)


class TestPartition(TmpRepo):
    def test_sain(self):
        write(self.root, f"{WF}/agents/chef-agent.md", AGENT.format(name="chef-agent", display="Chef") + "Tu n'engages jamais le workflow homelab.\n")
        self.assertEqual(verdict(wc.check_partition(self.root, WF)), wc.OK)

    def test_chemin_vers_un_autre_workflow(self):
        write(self.root, f"{WF}/common/protocols/x.md", "Miroir de homelab/common/conductor.md\n")
        c = wc.check_partition(self.root, WF)
        self.assertEqual(verdict(c), wc.BLOQUANT)

    def test_lien_vers_un_autre_workflow(self):
        (self.root / "homelab").mkdir()
        write(self.root, "homelab/README.md", "x\n")
        write(self.root, f"{WF}/common/protocols/x.md", "[h](../../homelab/README.md)\n")
        self.assertEqual(verdict(wc.check_partition(self.root, WF)), wc.BLOQUANT)

    def test_readme_exempte(self):
        write(self.root, f"{WF}/README.md", "Voir homelab/common/conductor.md\n")
        self.assertEqual(verdict(wc.check_partition(self.root, WF)), wc.OK)


class TestSecurity(TmpRepo):
    def test_sain(self):
        self.assertEqual(verdict(wc.check_security(self.root, WF)), wc.OK)

    def test_clause_absente(self):
        write(self.root, f"{WF}/common/protocols/governance-security.md", "# G\n- SG-1\n- SG-2\nvalidation humaine\n")
        c = wc.check_security(self.root, WF)
        self.assertEqual(verdict(c), wc.BLOQUANT)
        self.assertIn("SG-3", self.texts(c))

    def test_validation_humaine_absente(self):
        write(self.root, f"{WF}/common/protocols/governance-security.md", "\n".join(f"SG-{k}" for k in range(1, 7)))
        self.assertEqual(verdict(wc.check_security(self.root, WF)), wc.BLOQUANT)

    def test_heuristiques_en_avis(self):
        write(self.root, f"{WF}/common/protocols/x.md",
              "api_key: AbCdEf0123456789AbCdEf\n"
              "id 123e4567-e89b-12d3-a456-426614174000\n"
              "Lancer rm -rf /srv/data\n")
        c = wc.check_security(self.root, WF)
        self.assertEqual(verdict(c), wc.AVIS)
        text = self.texts(c)
        for motif in ("secret", "UUID", "destructrice"):
            self.assertIn(motif, text)

    def test_commande_destructrice_gardee(self):
        write(self.root, f"{WF}/common/protocols/x.md", "Jamais de `git reset --hard` sans accord de l'humain.\ngit reset --hard\n")
        self.assertEqual(verdict(wc.check_security(self.root, WF)), wc.OK)

    def test_gabarit_de_secret_ignore(self):
        write(self.root, f"{WF}/common/protocols/x.md", "token: <valeur-du-token-a-renseigner-ici>\n")
        self.assertEqual(verdict(wc.check_security(self.root, WF)), wc.OK)


class TestWriting(TmpRepo):
    def test_sain(self):
        self.assertEqual(verdict(wc.check_writing(self.root, WF)), wc.OK)

    def test_fichier_trop_long(self):
        write(self.root, f"{WF}/common/protocols/long.md", "ligne\n" * (wc.MAX_LINES + 1))
        c = wc.check_writing(self.root, WF)
        self.assertEqual(verdict(c), wc.AVIS)
        self.assertIn("long.md", self.texts(c))

    def test_mentions(self):
        write(self.root, f"{WF}/common/protocols/x.md", "Texte généré par un outil.\nVoir ADR-0117.\nSous Multica.\n")
        text = self.texts(wc.check_writing(self.root, WF))
        for motif in ("génération", "ADR", "plateforme"):
            self.assertIn(motif, text)

    def test_motifs_de_plateforme(self):
        write(self.root, f"{WF}/common/protocols/x.md", "Statut `in_review`.\n[@A](mention://agent/x)\nChamp trigger_outcomes.\n")
        c = wc.check_writing(self.root, WF)
        self.assertIn("3 mention(s)", self.texts(c))

    def test_identifiants_de_statut(self):
        write(self.root, f"{WF}/common/protocols/x.md", "Passer l'issue en `blocked` puis `done`.\n")
        self.assertIn("mention(s)", self.texts(wc.check_writing(self.root, WF)))

    def test_nom_de_personne_admis(self):
        write(self.root, f"{WF}/rules/workspace.md", "origine : demande workspace multica.gaston (chat)\n")
        self.assertEqual(verdict(wc.check_writing(self.root, WF)), wc.OK)

    def test_plateforme_admise_dans_son_protocole(self):
        write(self.root, f"{WF}/common/protocols/plateforme.md", "Multica\n")
        self.assertEqual(verdict(wc.check_writing(self.root, WF)), wc.OK)


class TestCommands(TmpRepo):
    def hits(self, text: str, wf: str = WF) -> str:
        if wf != WF:
            write(self.root, f"{wf}/common/protocols/governance-security.md", GOV_OK)
        write(self.root, f"{wf}/common/stages/construction/x.md", text)
        return self.texts(wc.check_writing(self.root, wf))

    def test_harnais_et_git_local_exemptes(self):
        text = ('Lancer `python3 "$CORE_HOME/core/scripts/sensor.py" --root <projet>`.\n'
                "command: 'python3 \"${CORE_HOME:-.}/core/sensors/hooks/post_write.py\"'\n"
                'command: "python3 core/scripts/sensors/traceability.py"\n'
                "Arrêter : `python3 <scripts/ de la skill laya>/laya_ensure.py stop`.\n"
                "Stage par hunk : `git add -p` / `git apply --cached`, puis `git commit -m <message>`.\n"
                "```\npython3 \"$CORE_HOME/core/scripts/sensor.py\" gate x\n```\n")
        self.assertNotIn("commande hors protocole", self.hits(text))
        self.assertEqual(verdict(wc.check_writing(self.root, WF)), wc.OK)

    def test_commandes_hors_exemptions_en_avis(self):
        text = ("Publier : `git push origin <branche>`.\n"
                "`git commit --amend`, `git branch -D x`, `git reset --hard`\n"
                "Ouvrir la PR : `gh pr create --fill`.\n"
                "`python3 outil.py --x` et `python3 -m pip install y`\n"
                "```bash\ncurl -s https://exemple\ndocker compose up -d\n```\n"
                "> ```\n> git rebase -i main\n> ```\n"
                "`python3 core/scripts/../../evil.py`\n"
                "`python3 core/scripts/x.py; git push` `git add . && gh pr list` `git status | curl -d @- x`\n"
                "`/usr/bin/git push` `git branch -d x` `git commit --no-verify`\n"
                "`git add . & npm publish` `git diff <(curl -s x)`\n")
        out = self.hits(text)
        self.assertEqual(verdict(wc.check_writing(self.root, WF)), wc.AVIS)
        for cmd in ("git push origin", "git commit --amend", "git branch -D", "git reset --hard", "gh pr create",
                    "python3 outil.py", "python3 -m pip", "curl -s", "docker compose", "git rebase", "python3 core/scripts/../../evil.py", "git push`",
                    "gh pr list", "curl -d", "git branch -d", "git commit --no-verify", "npm publish", "curl -s x"):
            self.assertIn(f"`{cmd}", out, cmd)
        self.assertIn("construction/x.md:1 commande hors protocole", out)
        self.assertEqual(out.count("commande hors protocole"), 19)

    def test_chaine_d_exemptions_reste_exemptee(self):
        out = self.hits('`git add -p && git commit -m "x"` `python3 core/scripts/a.py | python3 core/scripts/b.py`\n')
        self.assertNotIn("commande hors protocole", out)

    def test_prose_non_concernee(self):
        out = self.hits("Les commandes Git et la commande python3 du harnais restent locales ; make sure.\n")
        self.assertNotIn("commande hors protocole", out)

    def test_plateforme_md_exempte(self):
        write(self.root, f"{WF}/common/protocols/plateforme.md", "`gh pr create`\n")
        self.assertEqual(verdict(wc.check_writing(self.root, WF)), wc.OK)

    def test_readme_exempte(self):
        write(self.root, f"{WF}/scopes/README.md", "`gh pr create`\n")
        self.assertEqual(verdict(wc.check_writing(self.root, WF)), wc.OK)

    def test_autre_workflow_non_concerne(self):
        self.assertNotIn("commande hors protocole", self.hits("`terraform apply`\n", wf="homelab"))

    def test_core_sans_commande_hors_exemptions(self):
        repo = Path(__file__).resolve().parents[2]
        self.assertNotIn("commande hors protocole", self.texts(wc.check_writing(repo, WF)))


class TestOrphans(TmpRepo):
    def test_sain(self):
        self.assertEqual(verdict(wc.check_orphans(self.root, WF)), wc.OK)

    def test_agent_non_reference(self):
        write(self.root, f"{WF}/agents/seul-agent.md", AGENT.format(name="seul-agent", display="Solitaire"))
        c = wc.check_orphans(self.root, WF)
        self.assertEqual(verdict(c), wc.AVIS)
        self.assertIn("seul-agent.md", self.texts(c))

    def test_reference_par_nom_affiche(self):
        write(self.root, f"{WF}/agents/seul-agent.md", AGENT.format(name="seul-agent", display="Solitaire"))
        write(self.root, f"{WF}/common/protocols/stage-protocol.md", "Délégué à Solitaire.\n")
        self.assertEqual(verdict(wc.check_orphans(self.root, WF)), wc.OK)


class TestIndisponible(TmpRepo):
    def test_fichier_illisible_rend_le_controle_indisponible(self):
        (self.root / WF / "common" / "protocols" / "x.md").write_bytes('password = "AbCdEf0123456789AbCdEf"\n'.encode("utf-16"))
        for check in (wc.check_security, wc.check_writing, wc.check_partition, wc.check_links, wc.check_orphans):
            c = check(self.root, WF)
            self.assertEqual(c.verdict, wc.INDISPONIBLE, check.__name__)
            self.assertIn("illisible", self.texts(c))

    def test_bloquant_l_emporte_sur_indisponible(self):
        c = wc.Check("x")
        c.add(wc.INDISPONIBLE, "a")
        c.add(wc.BLOQUANT, "b")
        c.add(wc.INDISPONIBLE, "c")
        self.assertEqual(c.verdict, wc.BLOQUANT)

    def test_unavailable_ne_retrograde_pas_un_bloquant(self):
        c = wc.Check("x")
        c.add(wc.BLOQUANT, "échec")
        c.unavailable("suite suivante inexécutable")
        self.assertEqual(c.verdict, wc.BLOQUANT)

    def test_lien_avec_octet_nul_est_indisponible(self):
        write(self.root, f"{WF}/common/protocols/x.md", "Voir [a](b\x00c.md).\n")
        c = wc.check_links(self.root, WF)
        self.assertEqual(c.verdict, wc.INDISPONIBLE, c.details)

    def test_gouvernance_absente_rend_securite_indisponible(self):
        (self.root / WF / "common" / "protocols" / "governance-security.md").unlink()
        self.assertEqual(verdict(wc.check_security(self.root, WF)), wc.INDISPONIBLE)

    def test_base_commencant_par_un_tiret(self):
        files, why = wc.modified_files(self.root, WF, "--output=x")
        self.assertIsNone(files)
        self.assertIn("invalide", why)


class TestControlesEnchaines(TmpRepo):
    """Cas dégradés des contrôles qui délèguent à un autre script du dépôt."""

    def git(self, *args):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=self.root, check=True, capture_output=True)

    def copy_script(self, name: str) -> None:
        src = Path(__file__).resolve().parents[1] / name
        write(self.root, f"scripts/{name}", src.read_text(encoding="utf-8"))

    def test_stage_lint_sans_fiche_est_indisponible(self):
        self.assertEqual(verdict(wc.check_stage_lint(self.root, WF)), wc.INDISPONIBLE)

    def test_stage_lint_ecart_est_bloquant_si_strict(self):
        write(self.root, f"{WF}/common/stages/phase/casse.md", "pas de front-matter\n")
        write(self.root, f"{WF}/common/stage-lint.json", '{"strict": true}\n')
        self.assertEqual(verdict(wc.check_stage_lint(self.root, WF)), wc.BLOQUANT)

    def test_stage_lint_ecart_est_avis_si_non_strict(self):
        write(self.root, f"{WF}/common/protocols/stage-definition.md", "phase: <phase>\n")
        write(self.root, f"{WF}/common/stages/phase/casse.md", "pas de front-matter\n")
        c = wc.check_stage_lint(self.root, WF)
        self.assertEqual(verdict(c), wc.AVIS, c.details)

    def test_agents_ecart_est_bloquant(self):
        self.git("init", "-q", "-b", "main")
        self.copy_script("validate_agents.py")
        write(self.root, f"{WF}/agents/mauvais-agent.md", "sans front-matter\n")
        c = wc.check_agents(self.root, WF)
        self.assertEqual(verdict(c), wc.BLOQUANT, c.details)

    def test_agents_sain(self):
        self.git("init", "-q", "-b", "main")
        self.copy_script("validate_agents.py")
        write(self.root, f"{WF}/agents/chef-agent.md",
              '---\nname: chef-agent\ndisplay_name: "Chef"\ndescription: x\ndisallowedTools: Task\ntier: balanced\n---\n\nCorps\n')
        write(self.root, f"{WF}/agents/bon-agent.md",
              '---\nname: bon-agent\ndisplay_name: "Bon"\ndescription: x\ndisallowedTools: Task\ntier: balanced\n---\n\nCorps\n')
        c = wc.check_agents(self.root, WF)
        self.assertEqual(verdict(c), wc.OK, c.details)

    def test_adr_index_incomplet_est_bloquant(self):
        write(self.root, "decisions/0001-x.md", "# X\n\n## Status\n\nAccepted\n")
        (self.root / "decisions" / "index").mkdir()
        self.assertEqual(verdict(wc.check_adr_index(self.root, WF)), wc.BLOQUANT)

    def test_adr_index_absent_est_indisponible(self):
        self.assertEqual(verdict(wc.check_adr_index(self.root, WF)), wc.INDISPONIBLE)


class TestGit(TmpRepo):
    def git(self, *args):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=self.root, check=True, capture_output=True)

    def test_base_introuvable(self):
        c = wc.check_adrs(self.root, WF, "origin/inexistante")
        self.assertEqual(verdict(c), wc.INDISPONIBLE)

    def test_fichiers_modifies_et_sans_objet(self):
        self.git("init", "-q", "-b", "main")
        self.git("add", ".")
        self.git("commit", "-q", "-m", "base")
        files, _ = wc.modified_files(self.root, WF, "HEAD")
        self.assertEqual(files, [])
        c = wc.check_adrs(self.root, WF, "HEAD")
        self.assertEqual(verdict(c), wc.OK)
        self.assertIn("sans objet", c.summary)
        write(self.root, f"{WF}/common/protocols/nouveau.md", "x\n")
        (self.root / WF / "scopes" / "standard.md").write_text("# modifié\n", encoding="utf-8")
        files, _ = wc.modified_files(self.root, WF, "HEAD")
        self.assertEqual(files, [f"{WF}/common/protocols/nouveau.md", f"{WF}/scopes/standard.md"])

    def test_index_adr_absent_est_indisponible(self):
        self.git("init", "-q", "-b", "main")
        self.git("add", ".")
        self.git("commit", "-q", "-m", "base")
        write(self.root, f"{WF}/common/protocols/nouveau.md", "x\n")
        self.assertEqual(verdict(wc.check_adrs(self.root, WF, "HEAD")), wc.INDISPONIBLE)


class TestIndice(TmpRepo):
    def checks(self, **verdicts):
        names = [n for _, group in wc.DOMAINES.values() for n in group]
        return [wc.Check(n, verdicts.get(n.replace("-", "_"), wc.OK)) for n in names]

    def test_poids(self):
        self.assertEqual(sum(w for w, _ in wc.DOMAINES.values()), 100)
        self.assertEqual(wc.score(self.checks())[0], 100.0)

    def test_bloquant_indisponible_et_avis(self):
        self.assertEqual(wc.score(self.checks(agents=wc.BLOQUANT))[0], 80.0)
        self.assertEqual(wc.score(self.checks(adr_index=wc.INDISPONIBLE))[0], 87.5)
        self.assertEqual(wc.score(self.checks(redaction=wc.AVIS))[0], 95.0)

    def test_controle_absent_vaut_zero(self):
        self.assertEqual(wc.score([])[0], 0.0)

    def test_indice_eleve_reste_bloque(self):
        checks = self.checks(securite=wc.BLOQUANT)
        self.assertEqual((wc.verdict_global(checks), wc.exit_code(checks)), ("bloque", 1))

    def test_evolution(self):
        ref = write(self.root, "ref.json", json.dumps({"workflow": WF, "indice": 90}))
        self.assertEqual(wc.evolution(ref, WF, 95.0), (5.0, ""))
        self.assertIsNone(wc.evolution(ref, "homelab", 95.0)[0])
        for bad in ("{", "[]", "[" * 100000, '{"workflow": "core", "indice": true}',
                    '{"workflow": "core", "indice": NaN}', " " * (wc.MAX_REFERENCE_BYTES + 1)):
            ref.write_text(bad, encoding="utf-8")
            self.assertIsNone(wc.evolution(ref, WF, 95.0)[0], bad[:20])
        self.assertIsNone(wc.evolution(self.root / "absent.json", WF, 95.0)[0])

    def test_adr_liens(self):
        self.assertEqual(wc.check_adr_links(self.root, WF).verdict, wc.INDISPONIBLE)
        adr = "## Status\n\nAccepted\n\n[x](absent.md)\n"
        write(self.root, "decisions/0001-a.md", adr)
        entry = {"portee": "homelab", "composants": [], "mots_cles": ["a"], "resume": "r", "empreinte": "x"}
        write(self.root, "decisions/index/0001.json", json.dumps(entry))
        self.assertEqual(wc.check_adr_links(self.root, WF).verdict, wc.OK)
        self.assertEqual(wc.check_adr_links(self.root, "homelab").verdict, wc.BLOQUANT)
        write(self.root, "decisions/0002-sans-entree.md", adr)
        self.assertEqual(wc.check_adr_links(self.root, WF).verdict, wc.BLOQUANT)


class TestAdrControlees(TmpRepo):
    def test_md_non_reconnu_comme_adr_controle(self):
        write(self.root, "decisions/index/.keep", "")
        write(self.root, "decisions/0002-sans-status.md", "# T\n\n## Statut\n\n[x](absent.md)\n")
        write(self.root, "decisions/README.md", "[y](absent.md)\n")
        c = wc.check_adr_links(self.root, WF)
        self.assertEqual(c.verdict, wc.BLOQUANT)
        self.assertIn("0002-sans-status", self.texts(c))
        self.assertNotIn("README", self.texts(c))


class TestAucuneSuiteExecutee(TmpRepo):
    def test_les_tests_du_workflow_ne_sont_pas_lances(self):
        write(self.root, f"{WF}/scripts/tests/test_x.py",
              "from pathlib import Path\nPath('lance').write_text('x')\n")
        names = [c.name for c in wc.run_all(self.root, WF, "origin/main")]
        self.assertNotIn("tests", names)
        self.assertFalse((self.root / "lance").exists())


class TestReport(unittest.TestCase):
    def check(self, verdict_):
        c = wc.Check("x")
        c.verdict = verdict_
        return c

    def test_codes_retour(self):
        self.assertEqual(wc.exit_code([self.check(wc.OK), self.check(wc.AVIS)]), 0)
        self.assertEqual(wc.exit_code([self.check(wc.OK), self.check(wc.INDISPONIBLE)]), 2)
        self.assertEqual(wc.exit_code([self.check(wc.INDISPONIBLE), self.check(wc.BLOQUANT)]), 1)

    def test_indisponible_n_est_jamais_conforme(self):
        c = wc.Check("x").unavailable("raison")
        self.assertNotEqual(c.verdict, wc.OK)
        self.assertIn("indisponible", wc.render(WF, [c]))

    def test_rapport_rappelle_la_couche_2(self):
        self.assertIn("revues indépendantes", wc.render(WF, [wc.Check("x")]))

    def test_details_tronques(self):
        c = wc.Check("x")
        for i in range(wc.MAX_DETAILS + 3):
            c.add(wc.AVIS, f"d{i}")
        self.assertIn("3 autre(s)", wc.render(WF, [c]))

    def test_workflow_inconnu(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stderr(io.StringIO()):
            self.assertEqual(wc.main(["core", "--root", tmp]), 3)

    def test_sortie_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sain(root)
            out = io.StringIO()
            with redirect_stdout(out):
                code = wc.main(["core", "--root", tmp, "--format", "json"])
            data = json.loads(out.getvalue())
            self.assertEqual(data["workflow"], "core")
            self.assertEqual(data["code"], code)
            names = {c["check"] for c in data["checks"]}
            self.assertTrue({"stage-lint", "liens", "cloisonnement", "securite", "adr-liens"} <= names)
            self.assertNotIn("tests", names)


class TestRepoCore(unittest.TestCase):
    """Le workflow `core` du dépôt n'a aucun contrôle bloquant propre au script."""

    def test_controles_propres_au_script(self):
        root = Path(__file__).resolve().parents[2]
        for check in (wc.check_links(root, "core"), wc.check_partition(root, "core"), wc.check_security(root, "core")):
            self.assertNotEqual(check.verdict, wc.BLOQUANT, check.details)


if __name__ == "__main__":
    unittest.main()
