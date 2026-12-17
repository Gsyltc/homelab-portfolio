"""Tests de scripts/ats_check.py : règles ATS, niveaux de contrôle et garde-fous de lecture."""
from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import ats_check  # noqa: E402

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
STYLES = (
    f'<w:styles xmlns:w="{W_NS}">'
    '<w:docDefaults><w:rPrDefault><w:rPr><w:lang w:val="{lang}"/></w:rPr></w:rPrDefault></w:docDefaults>'
    '<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/></w:style>'
    '<w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/></w:style>'
    '<w:style w:type="paragraph" w:styleId="ListBullet"><w:name w:val="List Bullet"/></w:style>'
    "</w:styles>"
)
CORE = (
    '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
    'xmlns:dc="http://purl.org/dc/elements/1.1/">{contenu}</cp:coreProperties>'
)


def para(texte: str, style: str | None = None, jc: str | None = "both") -> str:
    titre = bool(style and style.startswith("Heading"))
    ppr = ""
    if style:
        ppr += f'<w:pStyle w:val="{style}"/>'
    if jc and not titre:
        ppr += f'<w:jc w:val="{jc}"/>'
    ppr = f"<w:pPr>{ppr}</w:pPr>" if ppr else ""
    return f"<w:p>{ppr}<w:r><w:t xml:space=\"preserve\">{texte}</w:t></w:r></w:p>"


def corps_conforme() -> list[str]:
    return [
        para("Jean Dupont"),
        para("PROFIL PROFESSIONNEL", "Heading1"),
        para("Architecte logiciel. Dix ans d'expérience. Pilotage de projets."),
        para("COMPÉTENCES CLÉS", "Heading1"),
        para("Architecture • Cloud"),
        para("EXPÉRIENCE PROFESSIONNELLE", "Heading1"),
        para("Architecte de solution", "Heading2"),
        para("Banque X | janvier 2020 – mars 2023 (39 mois)"),
        para("Conçu la plateforme de paiement.", "ListBullet"),
        para("Piloté la migration vers le nuage.", "ListBullet"),
        para("FORMATION", "Heading1"),
        para("Maîtrise en informatique"),
        para("CERTIFICATIONS", "Heading1"),
        para("AWS Solutions Architect"),
        para("COMPÉTENCES TECHNIQUES", "Heading1"),
        para("Technologies : Python, Terraform"),
    ]


def construire_docx(
    chemin: Path,
    corps: list[str] | None = None,
    lang: str = "fr-FR",
    proprietes: str = "",
    sect: str = "<w:sectPr><w:cols w:space=\"708\"/></w:sectPr>",
    extras: dict | None = None,
    styles: str | None = None,
) -> Path:
    corps = corps if corps is not None else corps_conforme()
    document = f'<w:document xmlns:w="{W_NS}"><w:body>{"".join(corps)}{sect}</w:body></w:document>'
    with zipfile.ZipFile(chemin, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", "<Types/>")
        zf.writestr("word/document.xml", document)
        zf.writestr("word/styles.xml", (styles or STYLES).replace("{lang}", lang))
        zf.writestr("docProps/core.xml", CORE.format(contenu=proprietes))
        for nom, contenu in (extras or {}).items():
            zf.writestr(nom, contenu)
    return chemin


def pdf_minimal(chemin: Path, lignes: list[str]) -> Path:
    flux = "BT /F1 10 Tf 40 780 Td 12 TL " + " ".join(f"({l}) Tj T*" for l in lignes) + " ET"
    objets = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R "
        "/Resources << /Font << /F1 5 0 R >> >> >>",
        f"<< /Length {len(flux)} >>\nstream\n{flux}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    sortie = "%PDF-1.4\n"
    offsets = []
    for i, o in enumerate(objets, 1):
        offsets.append(len(sortie.encode("latin-1")))
        sortie += f"{i} 0 obj\n{o}\nendobj\n"
    xref = len(sortie.encode("latin-1"))
    sortie += f"xref\n0 {len(objets) + 1}\n0000000000 65535 f \n"
    sortie += "".join(f"{o:010d} 00000 n \n" for o in offsets)
    sortie += f"trailer\n<< /Size {len(objets) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n"
    chemin.write_bytes(sortie.encode("latin-1"))
    return chemin


class BaseTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def docx(self, **kw) -> Path:
        return construire_docx(self.tmp / "cv.docx", **kw)

    def rapport(self, chemin: Path, gabarit: str = "cv-entretien", racine: str | None = None) -> dict:
        return ats_check.controler(chemin, gabarit, racine)

    def statut(self, rapport: dict, regle: str) -> str:
        return next(r["statut"] for r in rapport["regles"] if r["regle"] == regle)


class ConformiteTest(BaseTest):
    def test_docx_conforme(self) -> None:
        r = self.rapport(self.docx())
        self.assertEqual(r["echecs"], [], r["regles"])
        self.assertEqual(r["verdict"], "conforme")
        self.assertEqual(r["code"], 0)
        self.assertEqual(r["niveau"], "bloquant")

    def test_jeu_de_regles_identique_pour_pdf(self) -> None:
        if not shutil.which("pdftotext"):
            self.skipTest("pdftotext absent")
        pdf = pdf_minimal(self.tmp / "cv.pdf", ["COMPETENCES CLES", "EXPERIENCE", "FORMATION"] + ["Texte de contenu du CV."] * 12)
        self.assertEqual({x["regle"] for x in self.rapport(pdf)["regles"]}, {x["regle"] for x in self.rapport(self.docx())["regles"]})

    def test_regles_par_defaut_toutes_presentes(self) -> None:
        noms = {x["regle"] for x in self.rapport(self.docx())["regles"]}
        attendus = {"taille", "tableau", "image", "zone-texte", "entete-pied", "colonnes", "sections", "styles-titre",
                    "langue", "proprietes", "texte-extractible", "puce-longueur", "ouverture-puces", "dates",
                    "jeton-residuel", "premiere-personne", "espaces-doubles", "justification", "sous-paragraphes"}
        self.assertEqual(noms, attendus)


class EchecsStructureTest(BaseTest):
    def echec(self, regle: str, **kw) -> dict:
        r = self.rapport(self.docx(**kw))
        self.assertEqual(self.statut(r, regle), "ko", r["regles"])
        return r

    def test_tableau(self) -> None:
        self.echec("tableau", corps=corps_conforme() + ["<w:tbl><w:tr><w:tc>" + para("x") + "</w:tc></w:tr></w:tbl>"])

    def test_image_media(self) -> None:
        self.echec("image", extras={"word/media/image1.png": b"\x89PNG"})

    def test_image_dessin(self) -> None:
        self.echec("image", corps=corps_conforme() + ["<w:p><w:r><w:drawing/></w:r></w:p>"])

    def test_zone_texte(self) -> None:
        self.echec("zone-texte", corps=corps_conforme() + ["<w:p><w:r><w:txbxContent/></w:r></w:p>"])

    def test_entete_avec_contenu(self) -> None:
        entete = f'<w:hdr xmlns:w="{W_NS}">{para("Confidentiel")}</w:hdr>'
        self.echec("entete-pied", extras={"word/header1.xml": entete})

    def test_entete_vide_accepte(self) -> None:
        entete = f'<w:hdr xmlns:w="{W_NS}"><w:p/></w:hdr>'
        r = self.rapport(self.docx(extras={"word/header1.xml": entete}))
        self.assertEqual(self.statut(r, "entete-pied"), "ok")

    def test_deux_colonnes(self) -> None:
        self.echec("colonnes", sect='<w:sectPr><w:cols w:num="2"/></w:sectPr>')

    def test_langue_autre(self) -> None:
        self.echec("langue", lang="en-US")

    def test_langue_par_defaut_autre_mais_texte_fr_FR(self) -> None:
        corps = [c.replace("<w:r>", '<w:r><w:rPr><w:lang w:val="fr-FR"/></w:rPr>') for c in corps_conforme()]
        r = self.rapport(self.docx(corps=corps, lang="en-US"))
        self.assertEqual(self.statut(r, "langue"), "ok", r["regles"])

    def test_un_segment_hors_fr_FR(self) -> None:
        corps = [c.replace("<w:r>", '<w:r><w:rPr><w:lang w:val="fr-FR"/></w:rPr>') for c in corps_conforme()]
        corps[2] = corps[2].replace('w:val="fr-FR"', 'w:val="en-US"')
        r = self.rapport(self.docx(corps=corps, lang="fr-FR"))
        self.assertEqual(self.statut(r, "langue"), "ko")
        self.assertIn("en-US", next(x["detail"] for x in r["regles"] if x["regle"] == "langue"))

    def test_langue_du_style_du_paragraphe(self) -> None:
        styles_fr = STYLES.replace('<w:name w:val="heading 1"/>', '<w:name w:val="heading 1"/><w:rPr><w:lang w:val="fr-FR"/></w:rPr>')
        corps = [para("PROFIL PROFESSIONNEL", "Heading1"), para("EXPÉRIENCE PROFESSIONNELLE", "Heading1")]
        chemin = self.docx(corps=corps, lang="en-US", styles=styles_fr)
        self.assertEqual(self.statut(self.rapport(chemin), "langue"), "ok")

    def test_proprietes_renseignees(self) -> None:
        r = self.echec("proprietes", proprietes="<dc:creator>python-docx</dc:creator>")
        self.assertIn("creator", next(x["detail"] for x in r["regles"] if x["regle"] == "proprietes"))


class EchecsSectionsTest(BaseTest):
    def test_section_absente(self) -> None:
        corps = [c for c in corps_conforme() if "FORMATION" not in c and "Maîtrise" not in c]
        r = self.rapport(self.docx(corps=corps))
        self.assertEqual(self.statut(r, "sections"), "ko")

    def test_ordre_non_conforme(self) -> None:
        corps = corps_conforme()
        corps[1], corps[3] = corps[3], corps[1]
        corps[2], corps[4] = corps[4], corps[2]
        r = self.rapport(self.docx(corps=corps))
        self.assertEqual(self.statut(r, "sections"), "ko")

    def test_titre_sans_style(self) -> None:
        corps = [c.replace('<w:pPr><w:pStyle w:val="Heading1"/></w:pPr>', "") if "FORMATION" in c else c for c in corps_conforme()]
        r = self.rapport(self.docx(corps=corps))
        self.assertEqual(self.statut(r, "styles-titre"), "ko")
        self.assertIn("FORMATION", next(x["detail"] for x in r["regles"] if x["regle"] == "styles-titre"))

    def test_texte_non_justifie(self) -> None:
        corps = corps_conforme()
        corps[2] = para("Architecte logiciel. Dix ans d'expérience.", jc="left")
        r = self.rapport(self.docx(corps=corps))
        self.assertEqual(self.statut(r, "justification"), "ko")
        self.assertIn("Architecte", next(x["detail"] for x in r["regles"] if x["regle"] == "justification"))

    def test_justification_par_le_style(self) -> None:
        styles_jc = STYLES.replace('<w:name w:val="List Bullet"/>', '<w:name w:val="List Bullet"/><w:pPr><w:jc w:val="both"/></w:pPr>')
        corps = [para("PROFIL PROFESSIONNEL", "Heading1"), para("Texte du profil.", "ListBullet", jc=None),
                 para("EXPÉRIENCE PROFESSIONNELLE", "Heading1"), para("Rôle", "Heading2")]
        r = self.rapport(self.docx(corps=corps, styles=styles_jc))
        self.assertEqual(self.statut(r, "justification"), "ok")

    def test_en_tete_centre_non_controle(self) -> None:
        corps = corps_conforme()
        corps[0] = para("Jean Dupont", jc="center")
        r = self.rapport(self.docx(corps=corps))
        self.assertEqual(self.statut(r, "justification"), "ok")

    def test_sous_paragraphes_conformes(self) -> None:
        corps = corps_conforme()
        corps[7:7] = [para("Projets", "Heading3"), para("Plateforme de paiement (janvier 2020 – mars 2021)", "ListBullet"),
                      para("Responsabilités et réalisations", "Heading3")]
        r = self.rapport(self.docx(corps=corps, styles=STYLES.replace("</w:styles>", '<w:style w:type="paragraph" w:styleId="Heading3"><w:name w:val="heading 3"/></w:style></w:styles>')))
        self.assertEqual(self.statut(r, "sous-paragraphes"), "ok", r["regles"])

    def test_sous_paragraphe_projets_seul(self) -> None:
        corps = corps_conforme()
        corps[7:7] = [para("Projets", "Heading3"), para("Plateforme de paiement", "ListBullet")]
        r = self.rapport(self.docx(corps=corps, styles=STYLES.replace("</w:styles>", '<w:style w:type="paragraph" w:styleId="Heading3"><w:name w:val="heading 3"/></w:style></w:styles>')))
        self.assertEqual(self.statut(r, "sous-paragraphes"), "ko")

    def test_sous_paragraphe_sans_style_titre_3(self) -> None:
        corps = corps_conforme()
        corps[7:7] = [para("Projets"), para("Plateforme de paiement", "ListBullet"), para("Responsabilités et réalisations")]
        r = self.rapport(self.docx(corps=corps))
        self.assertEqual(self.statut(r, "sous-paragraphes"), "ko")

    def test_sous_paragraphes_dans_le_mauvais_ordre(self) -> None:
        corps = corps_conforme()
        corps[7:7] = [para("Responsabilités et réalisations", "Heading3"), para("Projets", "Heading3")]
        r = self.rapport(self.docx(corps=corps, styles=STYLES.replace("</w:styles>", '<w:style w:type="paragraph" w:styleId="Heading3"><w:name w:val="heading 3"/></w:style></w:styles>')))
        self.assertEqual(self.statut(r, "sous-paragraphes"), "ko")

    def test_role_sans_titre_2(self) -> None:
        corps = [c.replace("Heading2", "ListBullet") if "Architecte de solution" in c else c for c in corps_conforme()]
        r = self.rapport(self.docx(corps=corps))
        self.assertEqual(self.statut(r, "styles-titre"), "ko")


class EchecsContenuTest(BaseTest):
    def avec(self, *lignes: str) -> dict:
        return self.rapport(self.docx(corps=corps_conforme() + [para(l) for l in lignes]))

    def test_jeton_residuel(self) -> None:
        self.assertEqual(self.statut(self.avec("{{EXP_ROLE}}"), "jeton-residuel"), "ko")

    def test_dates_melangees(self) -> None:
        r = self.avec("Mission de 2021-03 à 03/2022")
        self.assertEqual(self.statut(r, "dates"), "ko")

    def test_dates_uniformes(self) -> None:
        r = self.avec("Mission de février 2021 à avril 2022")
        self.assertEqual(self.statut(r, "dates"), "ok")

    def test_premiere_personne(self) -> None:
        r = self.avec("J'ai dirigé l'équipe.")
        self.assertEqual(self.statut(r, "premiere-personne"), "ko")

    def test_premiere_personne_mot_proche(self) -> None:
        r = self.avec("Majeure en gestion de projet.")
        self.assertEqual(self.statut(r, "premiere-personne"), "ok")

    def test_espaces_doubles(self) -> None:
        self.assertEqual(self.statut(self.avec("Deux  espaces ici."), "espaces-doubles"), "ko")

    def test_separateur_barre_accepte(self) -> None:
        self.assertEqual(self.statut(self.avec("Montréal  |  Langues : français"), "espaces-doubles"), "ok")

    def test_puce_trop_longue(self) -> None:
        longue = "Conçu " + "x" * (ats_check.PUCE_MAX_CARACTERES + 5)
        r = self.rapport(self.docx(corps=corps_conforme() + [para(longue, "ListBullet")]))
        self.assertEqual(self.statut(r, "puce-longueur"), "ko")

    def test_ouverture_repetee(self) -> None:
        corps = corps_conforme() + [para("Conçu un autre module.", "ListBullet")]
        corps.insert(9, para("Conçu le référentiel.", "ListBullet"))
        r = self.rapport(self.docx(corps=corps))
        self.assertEqual(self.statut(r, "ouverture-puces"), "ko")

    def test_ouverture_repetee_hors_experience_acceptee(self) -> None:
        corps = corps_conforme() + [para("AWS Certified Cloud Practitioner", "ListBullet"), para("AWS Certified Developer", "ListBullet")]
        r = self.rapport(self.docx(corps=corps))
        self.assertEqual(self.statut(r, "ouverture-puces"), "ok")

    def test_ouverture_differente_apres_texte(self) -> None:
        corps = corps_conforme()
        corps.insert(9, para("Intermède", None))
        corps.insert(10, para("Conçu le référentiel.", "ListBullet"))
        r = self.rapport(self.docx(corps=corps))
        self.assertEqual(self.statut(r, "ouverture-puces"), "ok")


class NiveauTest(BaseTest):
    def corps_non_conforme(self) -> Path:
        return self.docx(corps=corps_conforme() + ["<w:tbl><w:tr><w:tc>" + para("x") + "</w:tc></w:tr></w:tbl>"])

    def test_bloquant_pour_cv_entretien(self) -> None:
        r = self.rapport(self.corps_non_conforme(), "cv-entretien")
        self.assertEqual((r["verdict"], r["code"]), ("non-conforme", 1))

    def test_avertissement_pour_autres_gabarits(self) -> None:
        for gabarit in ("cv-long", "cv-desjardins"):
            r = self.rapport(self.corps_non_conforme(), gabarit)
            self.assertEqual((r["verdict"], r["code"], r["niveau"]), ("avertissements", 0, "avertissement"), gabarit)
            self.assertIn("tableau", r["echecs"])


class TailleTest(BaseTest):
    def test_taille_superieure_a_2_mo(self) -> None:
        chemin = self.docx(extras={"word/media/gros.bin": os.urandom(ats_check.TAILLE_MAX_OCTETS + 1024)})
        r = self.rapport(chemin)
        self.assertEqual(self.statut(r, "taille"), "ko")


class GardeFousTest(BaseTest):
    def test_doctype_refuse(self) -> None:
        corps = f'<!DOCTYPE x [<!ENTITY a "b">]><w:document xmlns:w="{W_NS}"><w:body/></w:document>'
        chemin = self.tmp / "evil.docx"
        with zipfile.ZipFile(chemin, "w") as zf:
            zf.writestr("word/document.xml", corps)
        with self.assertRaises(ats_check.ErreurLecture):
            self.rapport(chemin)

    def test_archive_invalide(self) -> None:
        chemin = self.tmp / "faux.docx"
        chemin.write_bytes(b"pas une archive")
        with self.assertRaises(ats_check.ErreurLecture):
            self.rapport(chemin)

    def test_trop_de_membres(self) -> None:
        extras = {f"word/media/m{i}.bin": b"x" for i in range(ats_check.DOCX_MEMBRES_MAX + 1)}
        with self.assertRaises(ats_check.ErreurLecture):
            self.rapport(self.docx(extras=extras))

    def test_fichier_hors_racine(self) -> None:
        racine = self.tmp / "racine"
        racine.mkdir()
        with self.assertRaises(ats_check.ErreurLecture):
            self.rapport(self.docx(), racine=str(racine))

    def test_fichier_sous_racine(self) -> None:
        racine = self.tmp / "racine"
        racine.mkdir()
        chemin = construire_docx(racine / "cv.docx")
        self.assertEqual(self.rapport(chemin, racine=str(racine))["echecs"], [])

    def test_lien_symbolique_sortant_refuse(self) -> None:
        racine = self.tmp / "racine"
        racine.mkdir()
        cible = self.docx()
        lien = racine / "lien.docx"
        lien.symlink_to(cible)
        with self.assertRaises(ats_check.ErreurLecture):
            self.rapport(lien, racine=str(racine))

    def test_fichier_trop_volumineux_pour_lecture(self) -> None:
        chemin = self.docx()
        ancien = ats_check.TAILLE_LECTURE_MAX
        ats_check.TAILLE_LECTURE_MAX = 10
        self.addCleanup(setattr, ats_check, "TAILLE_LECTURE_MAX", ancien)
        with self.assertRaises(ats_check.ErreurLecture):
            self.rapport(chemin)

    def test_extension_refusee(self) -> None:
        chemin = self.tmp / "cv.txt"
        chemin.write_text("x")
        with self.assertRaises(ats_check.ErreurLecture):
            self.rapport(chemin)

    def test_fichier_introuvable(self) -> None:
        with self.assertRaises(ats_check.ErreurLecture):
            self.rapport(self.tmp / "absent.docx")


@unittest.skipUnless(shutil.which("pdftotext"), "pdftotext absent")
class PdfTest(BaseTest):
    def test_pdf_texte_extractible(self) -> None:
        lignes = ["COMPETENCES CLES", "EXPERIENCE PROFESSIONNELLE", "FORMATION"] + ["Concu la plateforme de paiement pour la banque."] * 6
        chemin = pdf_minimal(self.tmp / "cv.pdf", lignes)
        r = self.rapport(chemin)
        self.assertEqual(self.statut(r, "texte-extractible"), "ok", r["regles"])
        self.assertEqual(self.statut(r, "sections"), "ok", r["regles"])
        self.assertEqual(self.statut(r, "tableau"), "na")

    def test_pdf_sans_texte(self) -> None:
        chemin = pdf_minimal(self.tmp / "vide.pdf", ["a"])
        r = self.rapport(chemin)
        self.assertEqual(self.statut(r, "texte-extractible"), "ko")
        self.assertEqual(r["code"], 1)

    def test_pdf_illisible(self) -> None:
        chemin = self.tmp / "faux.pdf"
        chemin.write_bytes(b"pas un pdf")
        with self.assertRaises(ats_check.ErreurLecture):
            self.rapport(chemin)


class CliTest(BaseTest):
    def lancer(self, *args: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = ats_check.main(list(args))
        return code, out.getvalue(), err.getvalue()

    def test_code_zero_et_json(self) -> None:
        code, out, _ = self.lancer(str(self.docx()), "--gabarit", "cv-entretien", "--format", "json", "--racine", "")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["verdict"], "conforme")

    def test_code_un_si_bloquant(self) -> None:
        chemin = self.docx(lang="en-US")
        code, out, _ = self.lancer(str(chemin), "--gabarit", "cv-entretien", "--racine", "")
        self.assertEqual(code, 1)
        self.assertIn("langue", out)

    def test_code_deux_si_erreur(self) -> None:
        code, _, err = self.lancer(str(self.tmp / "absent.docx"), "--gabarit", "cv-entretien", "--racine", "")
        self.assertEqual(code, 2)
        self.assertIn("ERREUR", err)

    def test_gabarit_obligatoire(self) -> None:
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            ats_check.main([str(self.docx())])


if __name__ == "__main__":
    unittest.main()
