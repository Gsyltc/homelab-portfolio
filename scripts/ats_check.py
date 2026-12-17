#!/usr/bin/env python3
"""Contrôle de conformité ATS d'un CV livrable (DOCX ou PDF), en local, sans réseau.

Règles (ADR-0120) :
  taille            fichier d'au plus 2 Mo
  tableau           aucun tableau (DOCX)
  image             aucune image ni dessin (DOCX)
  zone-texte        aucune zone de texte (DOCX)
  entete-pied       aucun en-tête ni pied de page portant du contenu (DOCX)
  colonnes          une seule colonne (DOCX)
  sections          intitulés de section standard présents, dans l'ordre canonique
  styles-titre      titres de section en style Titre 1, rôle des expériences en Titre 2 (DOCX)
  justification     texte courant justifié (DOCX)
  sous-paragraphes  mandat avec projets et responsabilités : sous-titres « Projets » puis « Responsabilités et réalisations » en Titre 3 (DOCX)
  langue            texte en fr-FR : langue effective de chaque segment (DOCX)
  proprietes        propriétés du document vides (DOCX)
  texte-extractible texte extractible (PDF)
  dates             un seul format de dates
  jeton-residuel    aucun jeton « {{…}} »
  puce-longueur     puces d'au plus 200 caractères (DOCX)
  premiere-personne aucune première personne
  ouverture-puces   pas deux puces consécutives d'un mandat qui commencent par le même mot (DOCX)
  espaces-doubles   aucun espace multiple (hors séparateur « | »)

Niveau : bloquant pour le gabarit `cv-entretien` (code de sortie 1 si une règle échoue),
avertissement pour les autres gabarits (code de sortie 0).

Le script ne vérifie ni l'orthographe ni le temps des verbes : relecture du Gestionnaire CV.
Le document n'est jamais exécuté ni extrait sur disque. Aucun accès réseau.

Usage : ats_check.py <fichier.docx|fichier.pdf> --gabarit <type> [--format text|json] [--racine DIR]
Code de sortie : 0 conforme ou avertissements seuls, 1 règle bloquante en échec, 2 erreur d'usage ou de lecture.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import unicodedata
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

TAILLE_MAX_OCTETS = 2 * 1024 * 1024
TAILLE_LECTURE_MAX = 20 * 1024 * 1024
DOCX_MEMBRES_MAX = 500
DOCX_DECOMPRESSE_MAX = 100 * 1024 * 1024
PUCE_MAX_CARACTERES = 200
PDF_DELAI_SECONDES = 30
PDF_TEXTE_MIN = 200
GABARIT_BLOQUANT = "cv-entretien"
LANGUE_ATTENDUE = "fr-FR"

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS = {"w": W}

# Catégorie → synonymes normalisés (sans accent, minuscules). Ordre canonique = ordre des clés.
SECTIONS = {
    "profil": ("profil professionnel", "profil", "resume professionnel", "sommaire", "resume"),
    "competences-cles": ("competences cles",),
    "experience": ("experience professionnelle", "experiences professionnelles", "experience", "experiences"),
    "formation": ("formation", "etudes", "formation et etudes", "formation academique"),
    "certifications": ("certifications", "certification"),
    "competences-techniques": ("competences techniques", "competences", "competences et outils"),
}
SECTIONS_REQUISES = ("experience", "formation")
PREMIERE_PERSONNE = re.compile(r"(?<!\w)(?:je|moi|mon|ma|mes)(?!\w)|(?<!\w)j['’]", re.IGNORECASE)
JETON = re.compile(r"\{\{|\}\}")
MOIS = "janvier|février|fevrier|mars|avril|mai|juin|juillet|août|aout|septembre|octobre|novembre|décembre|decembre"
FORMATS_DATE = {
    "iso": re.compile(r"\b(?:19|20)\d{2}-(?:0[1-9]|1[0-2])\b"),
    "slash": re.compile(r"\b(?:0?[1-9]|1[0-2])/(?:19|20)\d{2}\b"),
    "texte": re.compile(rf"\b(?:{MOIS})\s+(?:19|20)\d{{2}}\b", re.IGNORECASE),
}


class ErreurLecture(Exception):
    """Fichier illisible, trop gros, hors racine ou outil absent (code de sortie 2)."""


# --- utilitaires ---------------------------------------------------------------------------

def normaliser(texte: str) -> str:
    sans_accent = unicodedata.normalize("NFD", texte)
    sans_accent = "".join(c for c in sans_accent if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", sans_accent).strip().lower()


def categorie_section(texte: str) -> str | None:
    court = normaliser(texte)
    if not court or len(court) > 45:
        return None
    for cat, synonymes in SECTIONS.items():
        if court in synonymes:
            return cat
    return None


def resultat(regle: str, statut: str, detail: str = "") -> dict:
    return {"regle": regle, "statut": statut, "detail": detail}


# --- lecture sécurisée ---------------------------------------------------------------------

def verifier_chemin(chemin: Path, racine: str | None) -> Path:
    if not chemin.is_file():
        raise ErreurLecture(f"fichier introuvable : {chemin}")
    reel = chemin.resolve(strict=True)
    if racine:
        base = Path(racine).resolve(strict=True)
        if base != reel and base not in reel.parents:
            raise ErreurLecture(f"fichier hors de la racine {base}")
    if reel.stat().st_size > TAILLE_LECTURE_MAX:
        raise ErreurLecture("fichier trop volumineux pour être lu")
    return reel


def lire_xml(zf: zipfile.ZipFile, nom: str) -> ET.Element | None:
    try:
        brut = zf.read(nom)
    except KeyError:
        return None
    if b"<!DOCTYPE" in brut or b"<!ENTITY" in brut:
        raise ErreurLecture(f"{nom} : déclaration DOCTYPE ou ENTITY refusée")
    try:
        return ET.fromstring(brut)
    except ET.ParseError as exc:
        raise ErreurLecture(f"{nom} : XML invalide ({exc})") from exc


def ouvrir_docx(chemin: Path) -> zipfile.ZipFile:
    try:
        zf = zipfile.ZipFile(chemin)
    except zipfile.BadZipFile as exc:
        raise ErreurLecture("archive DOCX invalide") from exc
    infos = zf.infolist()
    if len(infos) > DOCX_MEMBRES_MAX or sum(i.file_size for i in infos) > DOCX_DECOMPRESSE_MAX:
        zf.close()
        raise ErreurLecture("archive DOCX trop grosse (nombre de membres ou taille décompressée)")
    if "word/document.xml" not in zf.namelist():
        zf.close()
        raise ErreurLecture("word/document.xml absent")
    return zf


def texte_paragraphe(p: ET.Element) -> str:
    return "".join(t.text or "" for t in p.iter(f"{{{W}}}t"))


def styles_nommes(zf: zipfile.ZipFile) -> dict:
    """styleId → nom normalisé du style."""
    racine = lire_xml(zf, "word/styles.xml")
    resultat_ = {}
    if racine is None:
        return resultat_
    for st in racine.findall("w:style", NS):
        sid = st.get(f"{{{W}}}styleId")
        nom = st.find("w:name", NS)
        if sid and nom is not None:
            resultat_[sid] = normaliser(nom.get(f"{{{W}}}val", ""))
    return resultat_


def est_titre(nom_style: str, niveau: int) -> bool:
    return nom_style in (f"heading {niveau}", f"titre {niveau}")


def justifications_styles(zf: zipfile.ZipFile) -> dict:
    """styleId → alignement effectif du style (chaîne basedOn)."""
    racine = lire_xml(zf, "word/styles.xml")
    table: dict = {}
    if racine is None:
        return {}
    for st in racine.findall("w:style", NS):
        sid = st.get(f"{{{W}}}styleId")
        base = st.find("w:basedOn", NS)
        jc = st.find("w:pPr/w:jc", NS)
        table[sid] = (base.get(f"{{{W}}}val") if base is not None else None,
                      jc.get(f"{{{W}}}val") if jc is not None else None)
    effectif = {}
    for sid in table:
        courant, vus = sid, set()
        while courant and courant not in vus and courant in table:
            vus.add(courant)
            base, jc = table[courant]
            if jc:
                effectif[sid] = jc
                break
            courant = base
    return effectif


def paragraphes_docx(zf: zipfile.ZipFile) -> list[dict]:
    doc = lire_xml(zf, "word/document.xml")
    styles = styles_nommes(zf)
    jc_styles = justifications_styles(zf)
    sortie = []
    for p in doc.iter(f"{{{W}}}p"):
        ppr = p.find("w:pPr", NS)
        sid = None
        puce = False
        jc = None
        if ppr is not None:
            ps = ppr.find("w:pStyle", NS)
            sid = ps.get(f"{{{W}}}val") if ps is not None else None
            puce = ppr.find("w:numPr", NS) is not None
            direct = ppr.find("w:jc", NS)
            jc = direct.get(f"{{{W}}}val") if direct is not None else None
        if jc is None:
            jc = jc_styles.get(sid or "Normal")
        nom_style = styles.get(sid, normaliser(sid or ""))
        if nom_style in ("list bullet", "liste a puces", "list paragraph", "paragraphe de liste"):
            puce = True
        sortie.append({"texte": texte_paragraphe(p), "style": nom_style, "puce": puce, "jc": jc or "left"})
    return sortie


def texte_pdf(chemin: Path) -> str:
    try:
        proc = subprocess.run(
            ["pdftotext", "-q", "-enc", "UTF-8", str(chemin), "-"],
            capture_output=True, timeout=PDF_DELAI_SECONDES, check=False,
        )
    except FileNotFoundError as exc:
        raise ErreurLecture("pdftotext absent : contrôle du PDF impossible") from exc
    except subprocess.TimeoutExpired as exc:
        raise ErreurLecture("pdftotext : délai dépassé") from exc
    if proc.returncode != 0:
        raise ErreurLecture("pdftotext : lecture du PDF en échec")
    return proc.stdout.decode("utf-8", errors="replace")


# --- règles --------------------------------------------------------------------------------

def regle_taille(chemin: Path) -> dict:
    taille = chemin.stat().st_size
    if taille > TAILLE_MAX_OCTETS:
        return resultat("taille", "ko", f"{taille} octets (maximum {TAILLE_MAX_OCTETS})")
    return resultat("taille", "ok", f"{taille} octets")


def regles_structure_docx(zf: zipfile.ZipFile) -> list[dict]:
    doc = lire_xml(zf, "word/document.xml")
    res = []
    nb_tables = len(list(doc.iter(f"{{{W}}}tbl")))
    res.append(resultat("tableau", "ko" if nb_tables else "ok", f"{nb_tables} tableau(x)" if nb_tables else ""))
    noms = zf.namelist()
    medias = [n for n in noms if n.startswith("word/media/")]
    dessins = sum(1 for tag in ("drawing", "pict", "object") for _ in doc.iter(f"{{{W}}}{tag}"))
    res.append(resultat("image", "ko" if (medias or dessins) else "ok",
                        f"{len(medias)} fichier(s) image, {dessins} dessin(s)" if (medias or dessins) else ""))
    nb_zones = len(list(doc.iter(f"{{{W}}}txbxContent")))
    res.append(resultat("zone-texte", "ko" if nb_zones else "ok", f"{nb_zones} zone(s) de texte" if nb_zones else ""))
    contenus = []
    for nom in noms:
        if re.fullmatch(r"word/(header|footer)\d*\.xml", nom):
            racine = lire_xml(zf, nom)
            texte = "".join(t.text or "" for t in racine.iter(f"{{{W}}}t")).strip()
            if texte or any(True for _ in racine.iter(f"{{{W}}}drawing")) or any(True for _ in racine.iter(f"{{{W}}}pict")):
                contenus.append(nom)
    res.append(resultat("entete-pied", "ko" if contenus else "ok", ", ".join(contenus)))
    multi = []
    for cols in doc.iter(f"{{{W}}}cols"):
        num = cols.get(f"{{{W}}}num")
        if num and num.isdigit() and int(num) > 1:
            multi.append(num)
    res.append(resultat("colonnes", "ko" if multi else "ok", f"sections à {', '.join(multi)} colonnes" if multi else ""))
    return res


def langue_val(rpr: ET.Element | None) -> str | None:
    lang = rpr.find("w:lang", NS) if rpr is not None else None
    return lang.get(f"{{{W}}}val") if lang is not None else None


def langues_effectives(zf: zipfile.ZipFile) -> dict:
    """Langue effective du texte : run, puis style du paragraphe (chaîne basedOn), puis valeur par défaut.

    Retourne {langue: nombre de runs portant du texte}.
    """
    styles = lire_xml(zf, "word/styles.xml")
    doc = lire_xml(zf, "word/document.xml")
    defaut_doc = None
    table: dict = {}
    style_defaut = None
    if styles is not None:
        defaut_doc = langue_val(styles.find("w:docDefaults/w:rPrDefault/w:rPr", NS))
        for st in styles.findall("w:style", NS):
            sid = st.get(f"{{{W}}}styleId")
            base = st.find("w:basedOn", NS)
            table[sid] = (base.get(f"{{{W}}}val") if base is not None else None, langue_val(st.find("w:rPr", NS)))
            if st.get(f"{{{W}}}type") == "paragraph" and st.get(f"{{{W}}}default") == "1":
                style_defaut = sid

    def langue_style(sid: str | None) -> str | None:
        vus = set()
        sid = sid or style_defaut
        while sid and sid not in vus and sid in table:
            vus.add(sid)
            base, lang = table[sid]
            if lang:
                return lang
            sid = base
        return None

    compte: dict = {}
    for p in doc.iter(f"{{{W}}}p"):
        ps = p.find("w:pPr/w:pStyle", NS)
        lang_para = langue_style(ps.get(f"{{{W}}}val") if ps is not None else None)
        for r in p.iter(f"{{{W}}}r"):
            if not "".join(t.text or "" for t in r.iter(f"{{{W}}}t")).strip():
                continue
            lang = langue_val(r.find("w:rPr", NS)) or lang_para or defaut_doc or "non-declaree"
            compte[lang] = compte.get(lang, 0) + 1
    return compte


def regle_langue_proprietes(zf: zipfile.ZipFile) -> list[dict]:
    compte = langues_effectives(zf)
    autres = {k: v for k, v in compte.items() if k != LANGUE_ATTENDUE}
    if not compte:
        langue = resultat("langue", "ko", f"aucun texte à contrôler (attendu {LANGUE_ATTENDUE})")
    elif autres:
        detail = ", ".join(f"{k} ({v} segment(s))" for k, v in sorted(autres.items()))
        langue = resultat("langue", "ko", f"texte hors {LANGUE_ATTENDUE} : {detail}")
    else:
        langue = resultat("langue", "ok", LANGUE_ATTENDUE)
    core = lire_xml(zf, "docProps/core.xml")
    remplies = []
    if core is not None:
        for el in core.iter():
            nom = el.tag.rsplit("}", 1)[-1]
            if nom in ("creator", "lastModifiedBy", "title", "subject", "description", "keywords") and (el.text or "").strip():
                remplies.append(nom)
    props = resultat("proprietes", "ko" if remplies else "ok", f"propriétés renseignées : {', '.join(remplies)}" if remplies else "")
    return [langue, props]


def regle_sections(entetes: list[tuple[str, str]]) -> dict:
    """`entetes` : liste (catégorie, texte) dans l'ordre du document."""
    cats = [c for c, _ in entetes]
    manquantes = [c for c in SECTIONS_REQUISES if c not in cats]
    if "competences-cles" not in cats and "competences-techniques" not in cats:
        manquantes.append("competences")
    ordre = list(SECTIONS)
    indices = [ordre.index(c) for c in cats]
    desordre = indices != sorted(indices)
    detail = []
    if manquantes:
        detail.append("sections absentes : " + ", ".join(manquantes))
    if desordre:
        detail.append("ordre des sections non conforme : " + " > ".join(cats))
    return resultat("sections", "ko" if detail else "ok", " ; ".join(detail))


def detecter_entetes(paragraphes: list[dict]) -> list[tuple[str, str, dict]]:
    trouves = []
    for p in paragraphes:
        cat = categorie_section(p["texte"])
        if cat and not p["puce"]:
            trouves.append((cat, p["texte"].strip(), p))
    return trouves


def regle_styles_titre(paragraphes: list[dict], entetes: list) -> dict:
    sans_style = [t for _, t, p in entetes if not est_titre(p["style"], 1)]
    detail = []
    if sans_style:
        detail.append("titres de section sans style Titre 1 : " + ", ".join(sans_style))
    dans_exp = False
    titre2 = False
    for p in paragraphes:
        cat = categorie_section(p["texte"])
        if cat and not p["puce"]:
            dans_exp = cat == "experience"
            continue
        if dans_exp and est_titre(p["style"], 2):
            titre2 = True
    if any(c == "experience" for c, _, _ in entetes) and not titre2:
        detail.append("aucun style Titre 2 pour le rôle des expériences")
    return resultat("styles-titre", "ko" if detail else "ok", " ; ".join(detail))


def regle_dates(texte: str) -> dict:
    trouves = {nom: len(rx.findall(texte)) for nom, rx in FORMATS_DATE.items()}
    utilises = [n for n, c in trouves.items() if c]
    if len(utilises) > 1:
        return resultat("dates", "ko", "formats mélangés : " + ", ".join(f"{n} ({trouves[n]})" for n in utilises))
    return resultat("dates", "ok", utilises[0] if utilises else "aucune date détectée")


def regle_jeton(texte: str) -> dict:
    n = len(JETON.findall(texte))
    return resultat("jeton-residuel", "ko" if n else "ok", f"{n} marqueur(s) « {{{{ » ou « }}}} »" if n else "")


def regle_premiere_personne(texte: str) -> dict:
    hits = sorted({m.group(0).lower() for m in PREMIERE_PERSONNE.finditer(texte)})
    return resultat("premiere-personne", "ko" if hits else "ok", "formes : " + ", ".join(hits) if hits else "")


def regle_espaces(texte: str) -> dict:
    sans_sep = re.sub(r"\s*\|\s*", " | ", texte)
    lignes = [l for l in sans_sep.splitlines() if re.search(r"\S {2,}\S", l)]
    return resultat("espaces-doubles", "ko" if lignes else "ok", f"{len(lignes)} ligne(s)" if lignes else "")


LIBELLE_PROJETS = "projets"
LIBELLE_RESPONSABILITES = "responsabilites et realisations"


def regle_justification(paragraphes: list[dict]) -> dict:
    """Texte courant justifié : tout paragraphe non titre situé après le premier titre de section."""
    debut = next((i for i, p in enumerate(paragraphes) if categorie_section(p["texte"]) and not p["puce"]), None)
    if debut is None:
        return resultat("justification", "ko", "aucune section détectée")
    fautifs = [p["texte"].strip()[:30] + "…" for p in paragraphes[debut:]
               if p["texte"].strip() and not re.match(r"(heading|titre) \d", p["style"]) and p["jc"] != "both"]
    return resultat("justification", "ko" if fautifs else "ok",
                    f"{len(fautifs)} paragraphe(s) non justifié(s) : " + " | ".join(fautifs[:3]) if fautifs else "")


def regle_sous_paragraphes(paragraphes: list[dict]) -> dict:
    """Mandat avec projets et responsabilités : deux sous-titres (Titre 3), « Projets » d'abord ; jamais un seul."""
    mandats: list[dict] = []
    dans_exp = False
    for p in paragraphes:
        cat = categorie_section(p["texte"])
        if cat and not p["puce"]:
            dans_exp = cat == "experience"
            continue
        if not dans_exp:
            continue
        if est_titre(p["style"], 2):
            mandats.append({"nom": p["texte"].strip()[:40], "etiquettes": []})
            continue
        texte = normaliser(p["texte"])
        if mandats and texte in (LIBELLE_PROJETS, LIBELLE_RESPONSABILITES):
            mandats[-1]["etiquettes"].append((texte, est_titre(p["style"], 3)))
    detail = []
    for m in mandats:
        noms = [t for t, _ in m["etiquettes"]]
        if not noms:
            continue
        if any(not ok for _, ok in m["etiquettes"]):
            detail.append(f"{m['nom']} : sous-titre sans style Titre 3")
        if noms != [LIBELLE_PROJETS, LIBELLE_RESPONSABILITES]:
            detail.append(f"{m['nom']} : sous-titres attendus « Projets » puis « Responsabilités et réalisations » (trouvé : {len(noms)})")
    return resultat("sous-paragraphes", "ko" if detail else "ok", " ; ".join(detail))


def puces_experience(paragraphes: list[dict]) -> list[list[dict]]:
    """Listes de puces consécutives situées dans la section Expérience (une liste par mandat)."""
    listes: list[list[dict]] = []
    courante: list[dict] = []
    dans_exp = False
    for p in paragraphes:
        cat = categorie_section(p["texte"])
        if cat and not p["puce"]:
            dans_exp = cat == "experience"
        if dans_exp and p["puce"] and p["texte"].strip():
            courante.append(p)
        elif courante:
            listes.append(courante)
            courante = []
    if courante:
        listes.append(courante)
    return listes


def regles_puces(paragraphes: list[dict]) -> list[dict]:
    """Longueur : toutes les puces. Ouverture : puces d'expérience seulement (verbes d'action)."""
    puces = [p for p in paragraphes if p["puce"] and p["texte"].strip()]
    longues = [p["texte"].strip()[:40] + "…" for p in puces if len(p["texte"].strip()) > PUCE_MAX_CARACTERES]
    longueur = resultat("puce-longueur", "ko" if longues else "ok",
                        f"{len(longues)} puce(s) de plus de {PUCE_MAX_CARACTERES} caractères : " + " | ".join(longues[:3]) if longues else "")
    repetes = []
    for liste in puces_experience(paragraphes):
        precedent = None
        for p in liste:
            mots = normaliser(p["texte"]).split()
            mot = mots[0] if mots else None
            if mot and mot == precedent:
                repetes.append(mot)
            precedent = mot
    ouverture = resultat("ouverture-puces", "ko" if repetes else "ok",
                         "même mot d'ouverture sur des puces consécutives d'un mandat : " + ", ".join(sorted(set(repetes))) if repetes else "")
    return [longueur, ouverture]


# --- orchestration -------------------------------------------------------------------------

def controler(chemin: Path, gabarit: str, racine: str | None = None) -> dict:
    reel = verifier_chemin(chemin, racine)
    suffixe = reel.suffix.lower()
    if suffixe not in (".docx", ".pdf"):
        raise ErreurLecture("extension attendue : .docx ou .pdf")
    regles: list[dict] = [regle_taille(reel)]
    if suffixe == ".docx":
        with ouvrir_docx(reel) as zf:
            regles += regles_structure_docx(zf)
            paragraphes = paragraphes_docx(zf)
            entetes = detecter_entetes(paragraphes)
            regles.append(regle_sections([(c, t) for c, t, _ in entetes]))
            regles.append(regle_styles_titre(paragraphes, entetes))
            regles.append(regle_justification(paragraphes))
            regles.append(regle_sous_paragraphes(paragraphes))
            regles += regle_langue_proprietes(zf)
        texte = "\n".join(p["texte"] for p in paragraphes)
        regles.append(resultat("texte-extractible", "na", "sans objet pour un DOCX"))
        regles += regles_puces(paragraphes)
    else:
        texte = texte_pdf(reel)
        regles.append(resultat("texte-extractible", "ok" if len(texte.strip()) >= PDF_TEXTE_MIN else "ko",
                               f"{len(texte.strip())} caractères extraits"))
        cats = [(c, ligne.strip()) for ligne in texte.splitlines() for c in [categorie_section(ligne)] if c]
        regles.append(regle_sections(cats))
        for nom in ("tableau", "image", "zone-texte", "entete-pied", "colonnes", "styles-titre", "justification", "sous-paragraphes", "langue", "proprietes", "puce-longueur", "ouverture-puces"):
            regles.append(resultat(nom, "na", "sans objet pour un PDF"))
    regles += [regle_dates(texte), regle_jeton(texte), regle_premiere_personne(texte), regle_espaces(texte)]
    bloquant = gabarit == GABARIT_BLOQUANT
    echecs = [r["regle"] for r in regles if r["statut"] == "ko"]
    return {
        "fichier": str(reel),
        "gabarit": gabarit,
        "niveau": "bloquant" if bloquant else "avertissement",
        "regles": regles,
        "echecs": echecs,
        "verdict": "conforme" if not echecs else ("non-conforme" if bloquant else "avertissements"),
        "code": 1 if (bloquant and echecs) else 0,
    }


def rendu_texte(rapport: dict) -> str:
    icones = {"ok": "✅", "ko": "⛔" if rapport["niveau"] == "bloquant" else "⚠️", "na": "➖"}
    lignes = [f"Contrôle ATS — {rapport['fichier']} (gabarit {rapport['gabarit']}, niveau {rapport['niveau']})"]
    for r in rapport["regles"]:
        suite = f" : {r['detail']}" if r["detail"] else ""
        lignes.append(f"- {icones[r['statut']]} {r['regle']}{suite}")
    lignes.append(f"- verdict : {rapport['verdict']}")
    return "\n".join(lignes)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Contrôle de conformité ATS d'un CV livrable (DOCX ou PDF)")
    ap.add_argument("fichier", type=Path)
    ap.add_argument("--gabarit", required=True, help="type de gabarit : cv-entretien (bloquant), cv-long, cv-<client>…")
    ap.add_argument("--format", choices=("text", "json"), default="text")
    ap.add_argument("--racine", default=os.environ.get("ROOT_DIRECTORY"),
                    help="racine autorisée (défaut : variable ROOT_DIRECTORY) ; le fichier doit en dépendre")
    args = ap.parse_args(argv)
    try:
        rapport = controler(args.fichier, args.gabarit, args.racine)
    except ErreurLecture as exc:
        print(f"ERREUR : {exc}", file=sys.stderr)
        return 2
    print(json.dumps(rapport, ensure_ascii=False, indent=2) if args.format == "json" else rendu_texte(rapport))
    return rapport["code"]


if __name__ == "__main__":
    sys.exit(main())
