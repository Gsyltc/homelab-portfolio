"""Tests de adr_index.py : `python3 -m unittest discover -s scripts/tests`."""

from __future__ import annotations

import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import adr_index  # noqa: E402



def adr_text(
    title="Titre",
    status="Accepted",
    supersedes="",
    superseded_by="",
    contexte="Contexte initial.",
    decision="Décision initiale.",
    impl="- **IMP-001** : faire.",
    historique=None,
    alternatives="Aucune.",
) -> str:
    text = (
        f'---\nauteurs: X\nsupersedes: "{supersedes}"\nsuperseded_by: "{superseded_by}"\n---\n\n'
        f"# {title}\n\n## Status\n\n{status}\n\n## Date de création\n\n2026-01-02\n\n"
        f"## Contexte\n\n{contexte}\n\n## Décision\n\n{decision}\n\n"
        f"## Alternatives étudiées\n\n{alternatives}\n\n## Notes d'implémentation\n\n{impl}\n"
    )
    if historique is not None:
        text += f"\n## Historique des amendements\n\n{historique}\n"
    return text


def entry(portee="core", composants=(), mots=("a",), resume="Résumé.", empreinte="") -> dict:
    return {"portee": portee, "composants": list(composants), "mots_cles": list(mots),
            "resume": resume, "empreinte": empreinte}


class Repo:
    """Dépôt temporaire avec `decisions/` ; les entrées reçoivent l'empreinte courante par défaut."""

    def __init__(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "decisions" / "index").mkdir(parents=True)

    def close(self) -> None:
        self._tmp.cleanup()

    def adr(self, name: str, **kwargs) -> None:
        (self.root / "decisions" / f"{name}.md").write_text(adr_text(**kwargs), encoding="utf-8")

    def entry(self, key: str, fingerprint_of: str | None = None, **kwargs) -> None:
        data = entry(**kwargs)
        if not data["empreinte"]:
            path = next((self.root / "decisions").glob(f"{fingerprint_of or key}*.md"))
            data["empreinte"] = adr_index.fingerprint(adr_index.parse_adr(path.name, path.read_text(encoding="utf-8")))
        self.write_entry(key, data)

    def write_entry(self, key: str, data) -> None:
        text = data if isinstance(data, str) else json.dumps(data, ensure_ascii=False)
        (self.root / "decisions" / "index" / f"{key}.json").write_text(text, encoding="utf-8")

    def run(self, *argv: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            try:
                code = adr_index.main(["--root", str(self.root), *argv])
            except SystemExit as exc:
                code = exc.code if isinstance(exc.code, int) else 2
                if isinstance(exc.code, str):
                    err.write(exc.code)
        return code, out.getvalue(), err.getvalue()


class Base(unittest.TestCase):
    def setUp(self) -> None:
        self.repo = Repo()
        self.addCleanup(self.repo.close)


class ParsingTests(Base):
    def parse(self, **kwargs):
        return adr_index.parse_adr("0001-x.md", adr_text(**kwargs))

    def test_statuts_simples(self):
        for raw, kind in (("Accepted", "accepted"), ("Proposed", "proposed"), ("Rejected", "rejected"),
                          ("Superseded", "superseded")):
            self.assertEqual(self.parse(status=raw).status, kind)

    def test_statut_superseded_par_lien(self):
        adr = self.parse(status="Superseded par [ADR-0032](0032-refonte-ponderation-scoring-matching.md)")
        self.assertEqual(adr.status, "superseded")
        self.assertEqual(adr.superseded_by, ["0032-refonte-ponderation-scoring-matching.md"])

    def test_statut_avec_note_sous_la_ligne(self):
        adr = self.parse(status="Accepted\n\n> Statut **Accepted** : acceptation du 2026-12-06.")
        self.assertEqual(adr.status, "accepted")

    def test_front_matter_supersedes_liste(self):
        adr = self.parse(supersedes="0014-a, 0079-b.md", superseded_by="0108-c")
        self.assertEqual(adr.supersedes, ["0014-a", "0079-b.md"])
        self.assertEqual(adr.superseded_by, ["0108-c"])

    def test_titre_date_et_sections(self):
        adr = self.parse(title="Mon titre")
        self.assertEqual(adr.title, "Mon titre")
        self.assertEqual(adr.date, "2026-01-02")
        self.assertEqual(adr.section("decision"), "Décision initiale.")
        self.assertIsNone(adr.section("historique"))

    def test_titre_de_section_avec_suffixe(self):
        text = adr_text().replace("## Notes d'implémentation", "## Notes d'implémentation — scénario complet")
        self.assertEqual(adr_index.parse_adr("0001-x.md", text).section("impl"), "- **IMP-001** : faire.")

    def test_bloc_de_code_ne_coupe_pas_la_section(self):
        adr = self.parse(decision="Avant.\n\n```md\n## Faux titre\n```\n\nAprès.")
        self.assertIn("## Faux titre", adr.section("decision"))
        self.assertIn("Après.", adr.section("decision"))

    def test_fichier_sans_status_n_est_pas_une_adr(self):
        self.assertIsNone(adr_index.parse_adr("0039-plan.md", "# Plan\n\n## Écart\n\nTexte.\n"))


    def test_numero_partage_cle_par_nom(self):
        self.repo.adr("0032-a")
        self.repo.adr("0032-b")
        self.repo.adr("0033-c")
        adrs = adr_index.Source(self.repo.root).adrs()
        self.assertEqual(sorted(adr_index.entry_key(a, adrs) for a in adrs), ["0032-a", "0032-b", "0033"])


class FingerprintTests(Base):
    def fp(self, **kwargs) -> str:
        return adr_index.fingerprint(adr_index.parse_adr("0001-x.md", adr_text(**kwargs)))

    def test_statut_exclu(self):
        self.assertEqual(self.fp(status="Accepted"), self.fp(status="Superseded par [ADR-0002](0002-y.md)"))

    def test_front_matter_exclu(self):
        self.assertEqual(self.fp(), self.fp(superseded_by="0002-y"))

    def test_sections_hachees(self):
        base = self.fp()
        self.assertNotEqual(base, self.fp(contexte="Autre."))
        self.assertNotEqual(base, self.fp(decision="Autre."))
        self.assertNotEqual(base, self.fp(impl="Autre."))
        self.assertNotEqual(base, self.fp(historique="Amendement."))

    def test_section_non_hachee(self):
        self.assertEqual(self.fp(), self.fp(alternatives="Autre."))

    def test_espaces_de_fin_ignores(self):
        self.assertEqual(self.fp(), self.fp(decision="Décision initiale.   "))


class SectionsTests(Base):
    def setUp(self):
        super().setUp()
        self.repo.adr("0049-x", title="ADR x", contexte="TEXTE-CONTEXTE", decision="TEXTE-DECISION", impl="TEXTE-IMPL")

    def test_extraction_decision_et_impl(self):
        code, out, _ = self.repo.run("show", "0049", "--sections", "decision,impl")
        self.assertEqual(code, 0)
        for wanted in ("# 0049 — ADR x", "## Status", "Accepted", "## Décision", "TEXTE-DECISION",
                       "## Notes d'implémentation", "TEXTE-IMPL"):
            self.assertIn(wanted, out)
        self.assertNotIn("TEXTE-CONTEXTE", out)

    def test_sans_sections_adr_complete(self):
        _, out, _ = self.repo.run("show", "0049")
        for wanted in ("TEXTE-CONTEXTE", "TEXTE-DECISION", "TEXTE-IMPL", "supersedes"):
            self.assertIn(wanted, out)

    def test_section_absente_signalee(self):
        _, out, _ = self.repo.run("show", "0049", "--sections", "historique")
        self.assertIn("(section absente)", out)

    def test_section_inconnue(self):
        code, _, err = self.repo.run("show", "0049", "--sections", "bidon")
        self.assertNotEqual(code, 0)
        self.assertIn("section inconnue", err)

    def test_adr_introuvable_ou_ambigue(self):
        self.repo.adr("0050-a")
        self.repo.adr("0050-b")
        self.assertIn("introuvable", self.repo.run("show", "0999")[2])
        self.assertIn("ambigu", self.repo.run("show", "0050")[2])
        self.assertEqual(self.repo.run("show", "0050-a")[0], 0)


class QueryTests(Base):
    def setUp(self):
        super().setUp()
        self.repo.adr("0001-composant", title="Composant")
        self.repo.entry("0001", composants=["core/sensors/**"], mots=["autre"], resume="Rien.")
        self.repo.adr("0002-motcle", title="Mot clé")
        self.repo.entry("0002", composants=["core/agents/x.md"], mots=["hook", "gate"], resume="Rien.")
        self.repo.adr("0003-texte", title="Texte")
        self.repo.entry("0003", composants=[], mots=["divers"], resume="Parle du hook seulement.")
        self.repo.adr("0004-homelab", title="Homelab")
        self.repo.entry("0004", portee="homelab", composants=["homelab/stacks"], mots=["hook"], resume="x")

    def numbers(self, *argv: str) -> list[str]:
        code, out, _ = self.repo.run(*argv)
        self.assertEqual(code, 0)
        return [line.split(" | ")[0] for line in out.splitlines() if " | " in line]

    def test_classement_composant_puis_mots_cles_puis_texte(self):
        got = self.numbers("--portee", "core", "--composant", "core/sensors/hooks/post_write.py", "--mots", "hook")
        self.assertEqual(got, ["0001", "0002", "0003"])

    def test_composant_glob_et_repertoire_parent(self):
        self.assertEqual(self.numbers("--composant", "core/sensors/hooks/x.py"), ["0001"])
        self.assertEqual(self.numbers("--composant", "core/**"), ["0002", "0001"])
        self.assertEqual(self.numbers("--composant", "core/sensors"), ["0001"])

    def test_repli_sans_composant_portee_et_mots(self):
        self.assertEqual(self.numbers("--portee", "core", "--mots", "hook"), ["0002", "0003"])

    def test_filtre_portee(self):
        self.assertEqual(self.numbers("--portee", "homelab", "--mots", "hook"), ["0004"])
        self.assertEqual(self.numbers("--portee", "core,homelab", "--mots", "hook"), ["0004", "0002", "0003"])

    def test_mots_sans_accent_ni_casse(self):
        self.assertEqual(self.numbers("--mots", "HOOK", "--portee", "core"), ["0002", "0003"])

    def test_raison_du_match(self):
        _, out, _ = self.repo.run("--composant", "core/sensors", "--mots", "hook", "--portee", "core")
        first = out.splitlines()[0]
        self.assertIn("composant core/sensors/**", first)
        self.assertIn("Composant", first)

    def test_egalite_plus_recente_d_abord(self):
        self.repo.adr("0005-b")
        self.repo.entry("0005", mots=["hook"], resume="x")
        self.assertEqual(self.numbers("--portee", "core", "--mots", "hook")[:2], ["0005", "0002"])

    def test_aucune_correspondance(self):
        _, out, _ = self.repo.run("--mots", "inexistant")
        self.assertIn("Aucune ADR correspondante", out)

    def test_requete_sans_critere(self):
        code, _, err = self.repo.run()
        self.assertNotEqual(code, 0)
        self.assertIn("préciser", err)

    def test_portee_inconnue(self):
        self.assertIn("portée inconnue", self.repo.run("--portee", "x", "--mots", "a")[2])

    def test_portee_seule(self):
        self.assertEqual(self.numbers("--portee", "homelab"), ["0004"])

    def test_max_et_compteur_de_rejets(self):
        _, out, _ = self.repo.run("--mots", "hook", "--max", "2")
        lines = out.splitlines()
        self.assertEqual(len([ln for ln in lines if " | " in ln]), 2)
        self.assertEqual(lines[-1], "1 autres ADR faiblement liées non affichées")

    def test_pas_de_compteur_quand_tout_est_affiche(self):
        _, out, _ = self.repo.run("--mots", "hook")
        self.assertNotIn("non affichées", out)

    def test_elargir_au_dela_de_cinq(self):
        for n in range(10, 18):
            self.repo.adr(f"00{n}-m")
            self.repo.entry(f"00{n}", mots=["zzz"], resume="x")
        _, out, _ = self.repo.run("--mots", "zzz")
        self.assertEqual(len([ln for ln in out.splitlines() if " | " in ln]), 5)
        self.assertIn("3 autres ADR faiblement liées non affichées", out)
        _, wide, _ = self.repo.run("--mots", "zzz", "--elargir")
        self.assertEqual(len([ln for ln in wide.splitlines() if " | " in ln]), 8)
        self.assertNotIn("non affichées", wide)

    def test_mots_cle_nomme_comme_une_sous_commande(self):
        self.repo.adr("0006-c")
        self.repo.entry("0006", mots=["check"], resume="x")
        self.assertEqual(self.numbers("--mots", "check"), ["0006"])

    def test_entree_invalide_ignoree_avec_avertissement(self):
        self.repo.write_entry("0001", "{pas du json")
        code, out, err = self.repo.run("--mots", "hook", "--portee", "core")
        self.assertEqual(code, 0)
        self.assertIn("entrée 0001 ignorée", err)
        self.assertNotIn("0001 |", out)


class ActivesTests(Base):
    def setUp(self):
        super().setUp()
        self.repo.adr("0010-rejetee", status="Rejected")
        self.repo.entry("0010", mots=["volume"], resume="x")
        self.repo.adr("0011-ancienne", status="Superseded par [ADR-0012](0012-milieu.md)", superseded_by="0012-milieu")
        self.repo.entry("0011", mots=["volume"], resume="x")
        self.repo.adr("0012-milieu", superseded_by="0013-tete.md", supersedes="0011-ancienne")
        self.repo.entry("0012", mots=["autre"], resume="x")
        self.repo.adr("0013-tete", supersedes="0012-milieu")
        self.repo.entry("0013", mots=["autre"], resume="x")
        self.repo.adr("0014-proposee", status="Proposed")
        self.repo.entry("0014", mots=["volume"], resume="x")

    def numbers(self, *argv: str) -> list[str]:
        _, out, _ = self.repo.run(*argv)
        return [line.split(" | ")[0] for line in out.splitlines() if " | " in line]

    def test_sans_actives_tout_est_liste_avec_statut(self):
        _, out, _ = self.repo.run("--mots", "volume")
        self.assertEqual(sorted(self.numbers("--mots", "volume")), ["0010", "0011", "0014"])
        self.assertIn("[Rejected]", out)
        self.assertIn("[Superseded]", out)

    def test_actives_exclut_rejetee_et_remplacee(self):
        got = self.numbers("--mots", "volume", "--actives")
        self.assertNotIn("0010", got)
        self.assertNotIn("0011", got)
        self.assertIn("0014", got)

    def test_actives_reporte_le_score_sur_la_tete_de_chaine(self):
        _, out, _ = self.repo.run("--mots", "volume", "--actives")
        self.assertIn("0013 |", out)
        self.assertIn("remplace 0011", out)
        self.assertNotIn("0012 |", out)

    def test_actives_garde_le_score_propre_de_la_tete_s_il_est_plus_haut(self):
        _, out, _ = self.repo.run("--mots", "autre", "--actives")
        self.assertNotIn("remplace", out)

    def test_remplacement_par_front_matter_sur_adr_accepted(self):
        self.repo.adr("0015-vieille", superseded_by="0013-tete")
        self.repo.entry("0015", mots=["volume"], resume="x")
        self.assertNotIn("0015", self.numbers("--mots", "volume", "--actives"))

    def test_remplacement_inverse_par_adr_accepted_seulement(self):
        self.repo.adr("0016-cible")
        self.repo.entry("0016", mots=["zeta"], resume="x")
        self.repo.adr("0017-proposee", status="Proposed", supersedes="0016-cible")
        self.assertEqual(self.numbers("--mots", "zeta", "--actives"), ["0016"])
        self.repo.adr("0017-proposee", status="Accepted", supersedes="0016-cible")
        self.assertNotIn("0016", self.numbers("--mots", "zeta", "--actives"))

    def test_cycle_sans_boucle_infinie(self):
        self.repo.adr("0020-a", superseded_by="0021-b")
        self.repo.adr("0021-b", superseded_by="0020-a")
        adrs = adr_index.Source(self.repo.root).adrs()
        succ = adr_index.successors(adrs)
        self.assertEqual(adr_index.chain_heads("0020-a", adrs, succ), [])

    def test_chaine_a_plusieurs_tetes(self):
        self.repo.adr("0030-x", superseded_by="0031-n8n, 0032-ha")
        self.repo.adr("0031-n8n")
        self.repo.adr("0032-ha")
        adrs = adr_index.Source(self.repo.root).adrs()
        succ = adr_index.successors(adrs)
        self.assertEqual(adr_index.chain_heads("0030-x", adrs, succ), ["0031-n8n", "0032-ha"])


class VoisinsTests(Base):
    def test_citees_et_citantes(self):
        self.repo.adr("0001-a", decision="Voir [ADR-0002](0002-b.md).")
        self.repo.adr("0002-b")
        self.repo.adr("0003-c", contexte="Suite de l'ADR 0001.")
        self.repo.adr("0004-d")
        code, out, _ = self.repo.run("--voisins", "0001")
        self.assertEqual(code, 0)
        self.assertIn("0002 |", out)
        self.assertIn("citée par 0001", out)
        self.assertIn("0003 |", out)
        self.assertIn("cite 0001", out)
        self.assertNotIn("0004", out)

    def test_supersedes_compte_comme_citation(self):
        self.repo.adr("0001-a", supersedes="0002-b")
        self.repo.adr("0002-b")
        self.assertIn("0002 |", self.repo.run("--voisins", "0001")[1])

    def test_aucun_voisin(self):
        self.repo.adr("0001-a")
        self.assertIn("Aucune ADR liée", self.repo.run("--voisins", "0001")[1])


class AddValiderTests(Base):
    def test_add_cree_une_entree_a_completer(self):
        self.repo.adr("0049-x", decision="Voir `core/sensors/hooks/post_write.py` et `core/scripts/sensor.py`.")
        code, _, _ = self.repo.run("add", "0049")
        self.assertEqual(code, 0)
        data = json.loads((self.repo.root / "decisions/index/0049.json").read_text(encoding="utf-8"))
        self.assertEqual(data["portee"], "core")
        self.assertIn("core/sensors/hooks/post_write.py", data["composants"])
        self.assertEqual(data["resume"], "A_COMPLETER")
        self.assertEqual(data["mots_cles"], ["A_COMPLETER"])
        adr = adr_index.Source(self.repo.root).adrs()[0]
        self.assertEqual(data["empreinte"], adr_index.fingerprint(adr))

    def test_add_sans_chemin_est_hors_workflow(self):
        self.repo.adr("0049-x")
        self.repo.run("add", "0049")
        data = json.loads((self.repo.root / "decisions/index/0049.json").read_text(encoding="utf-8"))
        self.assertEqual((data["portee"], data["composants"]), ("hors-workflow", []))

    def test_add_portee_ambigue(self):
        self.repo.adr("0049-x", decision="`core/a/b.md` `homelab/c/d.md`.")
        self.repo.run("add", "0049")
        data = json.loads((self.repo.root / "decisions/index/0049.json").read_text(encoding="utf-8"))
        self.assertEqual(data["portee"], "A_COMPLETER")

    def test_add_portee_majoritaire(self):
        self.repo.adr("0049-x", decision="`core/a.md` `core/b.md` `core/c.md` `homelab/d.md`.")
        self.repo.run("add", "0049")
        data = json.loads((self.repo.root / "decisions/index/0049.json").read_text(encoding="utf-8"))
        self.assertEqual(data["portee"], "core")

    def test_add_refuse_une_entree_existante(self):
        self.repo.adr("0049-x")
        self.repo.entry("0049")
        code, _, err = self.repo.run("add", "0049")
        self.assertNotEqual(code, 0)
        self.assertIn("existe déjà", err)

    def test_add_numero_partage_utilise_le_nom(self):
        self.repo.adr("0032-a")
        self.repo.adr("0032-b")
        self.assertIn("ambigu", self.repo.run("add", "0032")[2])
        self.assertEqual(self.repo.run("add", "0032-b")[0], 0)
        self.assertTrue((self.repo.root / "decisions/index/0032-b.json").exists())

    def test_add_ne_modifie_pas_l_adr(self):
        self.repo.adr("0049-x")
        path = self.repo.root / "decisions/0049-x.md"
        before = path.read_text(encoding="utf-8")
        self.repo.run("add", "0049")
        self.assertEqual(path.read_text(encoding="utf-8"), before)

    def test_valider_met_a_jour_l_empreinte(self):
        self.repo.adr("0049-x")
        self.repo.entry("0049")
        self.repo.adr("0049-x", decision="Amendée.")
        self.assertEqual(len(adr_index.check(adr_index.Source(self.repo.root))), 1)
        code, out, _ = self.repo.run("valider", "0049")
        self.assertEqual(code, 0)
        self.assertIn("mise à jour", out)
        self.assertEqual(adr_index.check(adr_index.Source(self.repo.root)), [])
        self.assertIn("inchangée", self.repo.run("valider", "0049")[1])

    def test_valider_conserve_les_champs_rediges(self):
        self.repo.adr("0049-x")
        self.repo.entry("0049", mots=["k1", "k2"], resume="Mon résumé.", composants=["core/a"])
        self.repo.adr("0049-x", decision="Amendée.")
        self.repo.run("valider", "0049")
        data = json.loads((self.repo.root / "decisions/index/0049.json").read_text(encoding="utf-8"))
        self.assertEqual((data["mots_cles"], data["resume"], data["composants"]), (["k1", "k2"], "Mon résumé.", ["core/a"]))

    def test_valider_signale_a_completer(self):
        self.repo.adr("0049-x")
        self.repo.run("add", "0049")
        self.assertIn("A_COMPLETER", self.repo.run("valider", "0049")[2])

    def test_valider_sans_entree(self):
        self.repo.adr("0049-x")
        code, _, err = self.repo.run("valider", "0049")
        self.assertNotEqual(code, 0)
        self.assertIn("add 0049", err)


class CheckTests(Base):
    def errors(self) -> list[str]:
        return adr_index.check(adr_index.Source(self.repo.root))

    def codes(self) -> list[str]:
        return [e.split(" ")[0] for e in self.errors()]

    def setUp(self):
        super().setUp()
        self.repo.adr("0001-a")
        self.repo.entry("0001")

    def test_index_conforme(self):
        self.assertEqual(self.errors(), [])
        code, out, _ = self.repo.run("check")
        self.assertEqual(code, 0)
        self.assertIn("conforme", out)

    def test_code_retour_en_ecart(self):
        self.repo.adr("0002-b")
        code, out, _ = self.repo.run("check")
        self.assertEqual(code, 1)
        self.assertIn("erreur sans-entree 0002", out)

    def test_adr_sans_entree(self):
        self.repo.adr("0002-b")
        self.assertEqual(self.codes(), ["sans-entree"])

    def test_entree_orpheline(self):
        self.repo.entry("0009", fingerprint_of="0001-a")
        self.assertEqual(self.codes(), ["entree-orpheline"])

    def test_champ_a_completer(self):
        for kwargs in ({"resume": "A_COMPLETER"}, {"mots": ["A_COMPLETER"]}, {"portee": "A_COMPLETER"},
                       {"composants": ["A_COMPLETER"]}):
            self.repo.entry("0001", **kwargs)
            self.assertEqual(self.codes(), ["a-completer"], kwargs)

    def test_empreinte_perimee(self):
        self.repo.adr("0001-a", impl="Notes amendées.")
        self.assertEqual(self.codes(), ["empreinte-perimee"])

    def test_changement_de_statut_sans_effet(self):
        self.repo.adr("0001-a", status="Superseded par [ADR-0002](0002-b.md)", superseded_by="0002-b")
        self.repo.adr("0002-b", supersedes="0001-a")
        self.repo.entry("0002")
        self.assertEqual(self.errors(), [])

    def test_portee_invalide(self):
        self.repo.entry("0001", portee="autre")
        self.assertEqual(self.codes(), ["portee-invalide"])

    def test_portees_valides(self):
        for portee in adr_index.PORTEES:
            self.repo.entry("0001", portee=portee)
            self.assertEqual(self.errors(), [], portee)

    def test_composants_et_mots_cles_vides(self):
        self.repo.entry("0001", composants=[], mots=[])
        self.assertEqual(self.codes(), ["cibles-vides"])

    def test_composants_seuls_suffisent(self):
        self.repo.entry("0001", composants=["core/a"], mots=[])
        self.assertEqual(self.errors(), [])

    def test_mots_cles_seuls_suffisent(self):
        self.repo.entry("0001", composants=[], mots=["a"])
        self.assertEqual(self.errors(), [])

    def test_supersedes_inexistant(self):
        self.repo.adr("0001-a", supersedes="0099-fantome")
        self.repo.entry("0001")
        self.assertEqual(self.codes(), ["supersedes-inexistant"])

    def test_superseded_by_inexistant(self):
        self.repo.adr("0001-a", status="Superseded par [ADR-0099](0099-fantome.md)")
        self.assertEqual(self.codes(), ["supersedes-inexistant"])

    def test_supersedes_existant(self):
        self.repo.adr("0002-b", supersedes="0001-a.md")
        self.repo.entry("0002")
        self.assertEqual(self.errors(), [])

    def test_entree_invalide(self):
        for bad in ("{pas du json", "[]", json.dumps({"portee": "core"}),
                    json.dumps(entry(resume="  ", empreinte="x")),
                    json.dumps({**entry(), "composants": "core/a"})):
            self.repo.write_entry("0001", bad)
            self.assertEqual(self.codes(), ["entree-invalide"], bad)

    def test_fichier_sans_status_ignore(self):
        (self.repo.root / "decisions" / "0039-plan.md").write_text("# Plan\n\nTexte.\n", encoding="utf-8")
        self.assertEqual(self.errors(), [])

    def test_numero_partage(self):
        self.repo.adr("0032-a")
        self.repo.adr("0032-b")
        self.repo.entry("0032", fingerprint_of="0032-a")
        self.assertEqual(sorted(self.codes()), ["entree-orpheline", "sans-entree", "sans-entree"])
        (self.repo.root / "decisions/index/0032.json").unlink()
        self.repo.entry("0032-a")
        self.repo.entry("0032-b")
        self.assertEqual(self.errors(), [])


@unittest.skipUnless(shutil.which("git"), "git absent")

def refs(*lines: str) -> str:
    return "\n".join(lines)


class RemplacementTests(Base):
    def errors(self) -> list[str]:
        return adr_index.check(adr_index.Source(self.repo.root))

    def codes(self) -> list[str]:
        return [e.split(" ")[0] for e in self.errors()]

    def pair(self, old_status="Superseded par [ADR-0002](0002-b.md)", old_by="0002-b", new_supersedes="0001-a"):
        self.repo.adr("0001-a", status=old_status, superseded_by=old_by)
        self.repo.entry("0001")
        self.repo.adr("0002-b", supersedes=new_supersedes)
        self.repo.entry("0002")

    def test_remplacement_total_coherent(self):
        self.pair()
        self.assertEqual(self.errors(), [])

    def test_superseded_sans_remplacante(self):
        self.repo.adr("0001-a", status="Superseded")
        self.repo.entry("0001")
        self.assertEqual(self.codes(), ["remplacement-sans-remplacante"])

    def test_superseded_remplacee_par_supersedes_de_la_nouvelle(self):
        self.repo.adr("0001-a", status="Superseded")
        self.repo.entry("0001")
        self.repo.adr("0002-b", supersedes="0001-a")
        self.repo.entry("0002")
        self.assertEqual(self.errors(), [])

    def test_superseded_by_non_reciproque(self):
        self.pair(new_supersedes="")
        self.assertEqual(self.codes(), ["remplacement-non-reciproque"])

    def test_remplacement_partiel_reste_valide(self):
        # cas 0108 / 0109 : l'ancienne reste Accepted, la nouvelle porte `supersedes`
        self.repo.adr("0001-a", historique="2026-12-13 : partie remplacée par 0002.")
        self.repo.entry("0001")
        self.repo.adr("0002-b", supersedes="0001-a")
        self.repo.entry("0002")
        self.assertEqual(self.errors(), [])

    def test_superseded_by_inexistant_signale_une_seule_erreur(self):
        self.repo.adr("0001-a", status="Superseded par [ADR-0099](0099-fantome.md)")
        self.repo.entry("0001")
        self.assertEqual(self.codes(), ["supersedes-inexistant"])


class RelationsTypeesTests(Base):
    def relations(self) -> list[str]:
        return adr_index.relation_errors(adr_index.Source(self.repo.root).adrs())

    def write(self, name: str, references: str, date="2026-12-20", **kwargs) -> None:
        text = adr_text(**kwargs).replace("2026-01-02", date) + f"\n## Références\n\n{references}\n"
        (self.repo.root / "decisions" / f"{name}.md").write_text(text, encoding="utf-8")

    def setUp(self):
        super().setUp()
        self.repo.adr("0001-a")
        self.repo.entry("0001")

    def test_lien_non_type_est_une_erreur(self):
        self.write("0002-b", "- **REF-001** : [ADR-0001](0001-a.md)")
        self.assertEqual([w.split(" ")[0] for w in self.relations()], ["relation-non-typee"])

    def test_lien_type_sans_erreur(self):
        for mot in ("remplace", "complète", "dépend de"):
            with self.subTest(mot=mot):
                self.write("0002-b", f"- **REF-001** : [ADR-0001 - titre](0001-a.md) — {mot}")
                self.assertEqual(self.relations(), [])

    def test_mot_dans_le_titre_ne_type_pas_le_lien(self):
        self.write("0002-b", "- **REF-001** : [ADR-0001 - Complète le reste](0001-a.md)")
        self.assertEqual(len(self.relations()), 1)

    def test_adr_anterieure_a_la_date_exemptee(self):
        self.write("0002-b", "- **REF-001** : [ADR-0001](0001-a.md)", date="2026-12-19")
        self.assertEqual(self.relations(), [])

    def test_adr_remplacee_ignoree(self):
        self.repo.adr("0001-a", status="Superseded par [ADR-0003](0003-c.md)", superseded_by="0003-c")
        self.repo.adr("0003-c", supersedes="0001-a")
        self.write("0002-b", "- **REF-001** : [ADR-0001](0001-a.md)")
        self.assertEqual(self.relations(), [])

    def test_adr_de_supersedes_consideree_typee(self):
        self.write("0002-b", "- **REF-001** : [ADR-0001](0001-a.md)", supersedes="0001-a", status="Proposed")
        self.assertEqual(self.relations(), [])

    def test_lien_externe_ou_ligne_sans_adr_ignores(self):
        self.write("0002-b", "- **REF-001** : [Doc](https://exemple.org/doc)")
        self.assertEqual(self.relations(), [])

    def test_check_echoue_sur_un_lien_non_type(self):
        self.write("0002-b", "- **REF-001** : [ADR-0001](0001-a.md)")
        self.repo.entry("0002")
        code, out, _ = self.repo.run("check")
        self.assertEqual(code, 1)
        self.assertIn("erreur relation-non-typee 0002", out)
        self.assertNotIn("conforme", out)


class ReconstituerTests(Base):
    def setUp(self):
        super().setUp()
        shutil.rmtree(self.repo.root / "decisions" / "index", ignore_errors=True)

    def test_index_reconstitue_conforme_et_portees(self):
        self.repo.adr("0001-a", decision="Voir `homelab/x`.")
        self.repo.adr("0002-b", decision="Le workflow core change.")
        self.repo.adr("0003-c")
        code, _, _ = self.repo.run("reconstituer")
        self.assertEqual(code, 0)
        src = adr_index.Source(self.repo.root)
        self.assertEqual(adr_index.check(src), [])
        entries = src.entries()[0]
        self.assertEqual([entries[k]["portee"] for k in ("0001", "0002", "0003")],
                         ["homelab", "core", "hors-workflow"])

    def test_refuse_un_index_existant(self):
        self.repo.adr("0001-a")
        (self.repo.root / "decisions" / "index").mkdir()
        self.repo.entry("0001", resume="Saisi.")
        self.assertNotEqual(self.repo.run("reconstituer")[0], 0)
        self.assertEqual(adr_index.Source(self.repo.root).entries()[0]["0001"]["resume"], "Saisi.")


class PorteeCheckTests(Base):
    def test_ecarts_limites_aux_adr_de_la_portee(self):
        self.repo.adr("0001-a")
        self.repo.entry("0001", portee="homelab")
        self.repo.adr("0002-b", status="Superseded")
        self.repo.entry("0002", portee="homelab")
        src = adr_index.Source(self.repo.root)
        self.assertEqual(adr_index.check(src, "core"), [])
        self.assertEqual(len(adr_index.check(src, "homelab")), 1)

    def test_adr_commune_controlee_par_tous(self):
        self.repo.adr("0001-a", status="Superseded")
        self.repo.entry("0001", portee="hors-workflow")
        src = adr_index.Source(self.repo.root)
        for portee in ("core", "homelab", "matching-cv-ao"):
            self.assertEqual(len(adr_index.check(src, portee)), 1, portee)

    def test_adr_sans_entree_reste_signalee(self):
        self.repo.adr("0001-a")
        self.assertEqual(len(adr_index.check(adr_index.Source(self.repo.root), "core")), 1)


class CandidatesTests(Base):
    def test_add_liste_les_adr_citees_et_a_composant_commun(self):
        self.repo.adr("0001-citee")
        self.repo.entry("0001", composants=["core/x"], resume="Résumé citée.")
        self.repo.adr("0002-commune")
        self.repo.entry("0002", composants=["core/sensors/a.md"], resume="Résumé commune.")
        self.repo.adr("0003-autre")
        self.repo.entry("0003", composants=["homelab/y"], resume="Autre.")
        self.repo.adr("0010-nouvelle", status="Proposed",
                      decision="Voir [ADR-0001](0001-citee.md) et `core/sensors/a.md`.")
        code, out, _ = self.repo.run("add", "0010")
        self.assertEqual(code, 0)
        self.assertIn("ADR actives à qualifier", out)
        self.assertIn("0001 |", out)
        self.assertIn("citée par la nouvelle ADR", out)
        self.assertIn("0002 |", out)
        self.assertIn("composant core/sensors/a.md", out)
        self.assertNotIn("0003 |", out)

    def test_add_ecarte_les_adr_remplacees_et_rejetees(self):
        self.repo.adr("0001-ancienne", status="Superseded par [ADR-0002](0002-b.md)", superseded_by="0002-b")
        self.repo.entry("0001")
        self.repo.adr("0002-b", supersedes="0001-ancienne")
        self.repo.entry("0002")
        self.repo.adr("0003-rejetee", status="Rejected")
        self.repo.entry("0003")
        self.repo.adr("0010-nouvelle", status="Proposed",
                      decision="Voir [a](0001-ancienne.md) et [c](0003-rejetee.md).")
        out = self.repo.run("add", "0010")[1]
        self.assertIn("Aucune ADR active liée", out)

    def test_add_signale_supersedes_declare(self):
        self.repo.adr("0001-a")
        self.repo.entry("0001")
        self.repo.adr("0010-nouvelle", status="Proposed", supersedes="0001-a")
        out = self.repo.run("add", "0010")[1]
        self.assertIn("déclarée dans supersedes", out)

    def test_add_sans_candidate(self):
        self.repo.adr("0010-nouvelle", status="Proposed")
        self.assertIn("Aucune ADR active liée", self.repo.run("add", "0010")[1])

    def test_add_limite_la_liste(self):
        for n in range(1, 13):
            self.repo.adr(f"{n:04d}-a")
            self.repo.entry(f"{n:04d}", composants=["core/x"])
        self.repo.adr("0020-nouvelle", status="Proposed", decision="Voir `core/x`.")
        out = self.repo.run("add", "0020")[1]
        self.assertIn("2 autres ADR actives non affichées", out)


class StagedTests(Base):
    def git(self, *args: str) -> None:
        subprocess.run(["git", *args], cwd=self.repo.root, check=True, capture_output=True,
                       env={"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
                            "GIT_COMMITTER_EMAIL": "t@t", "PATH": "/usr/bin:/bin:/usr/local/bin", "HOME": str(self.repo.root)})

    def setUp(self):
        super().setUp()
        self.repo.adr("0001-a")
        self.repo.entry("0001")
        self.git("init", "-q")
        self.git("add", "decisions")

    def test_etat_indexe_conforme(self):
        code, out, _ = self.repo.run("check", "--staged")
        self.assertEqual(code, 0, out)

    def test_lit_l_etat_indexe_pas_l_arbre_de_travail(self):
        self.repo.adr("0001-a", decision="Modifiée hors index.")
        self.assertEqual(self.repo.run("check", "--staged")[0], 0)
        self.assertEqual(self.repo.run("check")[0], 1)

    def test_adr_indexee_sans_entree(self):
        self.repo.adr("0002-b")
        self.git("add", "decisions/0002-b.md")
        code, out, _ = self.repo.run("check", "--staged")
        self.assertEqual(code, 1)
        self.assertIn("sans-entree 0002", out)

    def test_entree_hors_index_ne_compte_pas(self):
        self.repo.adr("0002-b")
        self.repo.entry("0002")
        self.git("add", "decisions/0002-b.md")
        self.assertEqual(self.repo.run("check", "--staged")[0], 1)
        self.git("add", "decisions/index/0002.json")
        self.assertEqual(self.repo.run("check", "--staged")[0], 0)


if __name__ == "__main__":
    unittest.main()
