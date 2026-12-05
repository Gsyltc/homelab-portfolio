---
name: format-cv
depth: standard
keywords: [format cv, formatage cv, traitement cv, extraction cv, mise à jour cv, archivage cv, cv only, format-cv]
description: "Traitement CV seul — chargement, extraction/formatage/archivage, mise à jour (sans AO ni matching)"
skeleton: off
---

# Scope `format-cv`

Parcours **CV uniquement** : ce scope sert exclusivement au traitement des CV des
collaborateurs. Il n'y a **ni analyse d'appel d'offres, ni croisement/classement de
profils, ni remplissage de grille d'évaluation**.

## Stages actifs

Seuls trois stages s'exécutent sous ce scope :

- **[`chargement-cv`](../common/stages/initialisation/chargement-cv.md)** (Initialisation) — repérage / inventaire des CV sources à traiter (pièces jointes de l'issue) et des analyses existantes.
- **[`extraction-cv`](../common/stages/analyse/extraction-cv.md)** (Analyse) — récupération des CV sources depuis les **pièces jointes de l'issue**, extraction des informations
  structurées (dont l'**équivalence MIFI** — objet `mifi` à 4 états, avec signalement au Coordinateur pour tout `a_verifier`), production de la **fiche d'analyse Markdown versionnée** à la racine de `${ROOT_DIRECTORY}/collaborateurs/<nom-prenom>/cv/` (anciennes
  fiches déplacées dans `${ROOT_DIRECTORY}/collaborateurs/<nom-prenom>/cv/archives/`) et du **YAML d'analyse versionné**, puis **suppression de la copie de
  travail téléchargée** — le tout daté du **jour**.
- **[`mise-a-jour-cv`](../common/stages/cloture/mise-a-jour-cv.md)** (Clôture) — mise à jour des CV et **production du CV livrable au format DOCX (par défaut) à partir des gabarits fournis** (CV long / CV court / format client spécifique, dans `${ROOT_DIRECTORY}/gabarits/cv/` — jamais inventés) — **Markdown possible sur demande explicite de l'humain** —, dans la même arborescence stricte enracinée sur `${ROOT_DIRECTORY}`.

> **Organisation stricte du répertoire `cv/`** — `${ROOT_DIRECTORY}/collaborateurs/<nom-prenom>/cv/` (enraciné sur `${ROOT_DIRECTORY}` ; voir la fiche de l'agent
> l'agent `Gestionnaire CV`) : les **sources PDF/DOCX** sont
> **fournis en pièces jointes de l'issue** et **supprimés après extraction** (non conservés, non stockés dans
> ce répertoire) · `${ROOT_DIRECTORY}/collaborateurs/<nom-prenom>/cv/archives/` (versions antérieures des deux artefacts — fiches Markdown **et** YAML) · **dernière analyse à la racine** : un seul couple `<YYYY-mm-dd>-<nom>.{yaml,md}` (fiche Markdown + YAML du jour, mémoire) · **CV livrable** (`<YYYY-mm-dd>-<nom>-<type-gabarit>.docx` en DOCX par défaut depuis un
> gabarit fourni — `${ROOT_DIRECTORY}/gabarits/cv/` —, ou `<YYYY-mm-dd>-<nom>-cv.md` en Markdown sur
> demande explicite). La date de dernière modification reportée est **toujours la date du jour**.

Depth par défaut : `standard`. Aucun `review_cap` — pas d'abaissement au niveau du scope.

## Exclusions explicites

Sont **hors périmètre** de `format-cv` (stages ignorés) :

- [`reception-ao`](../common/stages/initialisation/reception-ao.md), [`parse-ao`](../common/stages/analyse/parse-ao.md) — réception / analyse d'appel d'offres ;
- [`croisement-profils`](../common/stages/matching/croisement-profils.md), [`classement-profils`](../common/stages/matching/classement-profils.md) — croisement profils ↔ exigences et classement ;
- [`remplissage-grille`](../common/stages/validation/remplissage-grille.md), [`presentation-resultats`](../common/stages/validation/presentation-resultats.md) — remplissage de grille et présentation /
  validation granulaire liée au matching ;
- [`livraison`](../common/stages/cloture/livraison.md) — livraison finale liée au matching.

## Prérequis assoupli de `mise-a-jour-cv`

Sous `format-cv`, le stage [`mise-a-jour-cv`](../common/stages/cloture/mise-a-jour-cv.md) ne dépend **pas** de `livraison-finale`
(hors périmètre) : il s'appuie sur les **CV extraits/validés** (`cv-profils`) produits par
[`extraction-cv`](../common/stages/analyse/extraction-cv.md). Voir la fiche du stage `mise-a-jour-cv`.

## Garde-fous

Comme tout scope, `format-cv` ne désactive **aucun** invariant : validation humaine
granulaire, piste d'audit et communication YAML↔Markdown restent en vigueur.

Appartenance : voir le champ `scopes:` de chaque fiche de stage et la matrice du [protocole scopes-and-axes](../common/protocols/scopes-and-axes.md).
