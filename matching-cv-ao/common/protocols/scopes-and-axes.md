# Protocole — scopes & axes d'exécution

Table partagée référencée par le [conductor.md](../conductor.md) et les fiches de stage. Le routage repose sur un **scope** nommé (parcours d'étapes déterministe et auditable) et un **axe** — **Depth** (détail des artefacts).

> **Source d'identité vs vue lisible.** L'**identité** de chaque scope est portée en données, **un fichier par scope**, sous [`../../scopes/`](../../scopes/). Ce document reste la **vue lisible** consolidée.

## Table des scopes

| Scope | Intention type | Traitement |
| --- | --- | --- |
| `standard` *(défaut)* | AO de complexité moyenne | Parcours standard complet |
| `complex` | AO multi-profils, exigences nombreuses | Parcours complet + approfondissement |
| `express` | AO simple, 1-2 profils | Chemin court, allégé |
| `format-cv` | Acquisition CV seule (sans AO ni matching) | Chargement + extraction/formatage/archivage + mise à jour des données CV |
| `export-cv` | Export d'un CV livrable PDF ou DOCX | Production seule depuis le dernier YAML (stage `export-cv`) |

Défaut : `standard`. **Invariants non négociables quel que soit le scope** : validation humaine granulaire, piste d'audit, communication YAML↔Markdown.

## Déclaration d'un scope

Un scope se déclare en **deux endroits**, liés par son **nom** :

1. **L'identité** vit dans son propre fichier, `scopes/<name>.md` (un fichier par scope) : nom, métadonnées de routage (`keywords`) et **valeurs par défaut** d'axes (`depth`).
2. **L'appartenance** (quels stages s'exécutent sous ce scope) est **déclarée sur les stages** : chaque fiche de stage nomme dans son front-matter `scopes:` les scopes sous lesquels elle s'exécute.

```yaml
name: <scope>                 # requis — nom du scope (= stem du fichier)
depth: minimal|standard|comprehensive   # requis — détail des artefacts par défaut
keywords: [ ... ]             # optionnel — déclencheurs d'auto-détection FR / EN
description: "<une ligne>"    # optionnel — libellé court
skeleton: on|off              # optionnel
```

L'auto-détection est un **plancher** : la confirmation humaine peut monter le contrôle, jamais le descendre sans validation tracée.

## Auto-détection & désambiguïsation

Scope auto-détecté par mots-clés (FR / EN) puis **confirmé explicitement** avant démarrage. Les mots-clés déclencheurs sont **déclarés en données** dans le champ `keywords:` de chaque fichier [`../../scopes/<name>.md`](../../scopes/). Ordre de priorité en cas de correspondances multiples :

`complex` > `express` > `standard`

Le scope `export-cv` porte des mots-clés d'export (`export cv`, `cv pdf`, `cv docx`, `export-cv`…) : détectés sans intention d'AO / matching, il prime.

Le scope `format-cv` porte des mots-clés très spécifiques au traitement CV seul
(`format cv`, `formatage cv`, `traitement cv`, `cv only`, `format-cv`…). Lorsqu'un de ces
mots-clés est détecté sans intention d'AO / matching, `format-cv` prime ; en cas de
co-occurrence avec des mots-clés d'AO / matching, l'ordre ci-dessus s'applique et la
confirmation humaine tranche.

## Axe — Depth

- **Depth** : `minimal` / `standard` / `comprehensive` (détail des artefacts).

| Scope | Depth défaut |
| --- | --- |
| `standard` | standard |
| `complex` | comprehensive |
| `express` | minimal |
| `format-cv` | standard |
| `export-cv` | minimal |

## Matrice stage × scope

Légende : ✅ activé · ➖ allégé / optionnel · ❌ ignoré.

| Stage | `standard` | `complex` | `express` | `format-cv` | `export-cv` |
| --- | --- | --- | --- | --- | --- |
| Initialisation (0.x) | ✅ | ✅ | ✅ | ✅¹ | ❌ |
| Analyse (1.x) | ✅ | ✅ | ✅ | ✅² | ❌ |
| Matching (2.x) | ✅ | ✅ 🔒 | ➖ | ❌ | ❌ |
| Validation (3.x) | ✅ | ✅ | ✅ | ❌ | ❌ |
| Clôture (4.x) | ✅ | ✅ | ✅ | ✅³ | ✅⁴ |
| Validation humaine granulaire | ✅ | ✅ | ✅ | ✅ | ➖⁵ |

Aucun scope ne désactive la piste d'audit ni la communication YAML↔Markdown (invariants). Seul `export-cv` n'a pas de gate : il ne présente aucun profil à valider (⁵).

> **Appartenance déclarée sur les stages (modèle en données).** Conformément à la § Déclaration d'un scope, l'appartenance d'un stage à un scope est **déclarée dans le front-matter `scopes:` de la fiche de stage**. Les dix stages du parcours AO ↔ CV déclarent donc explicitement `standard, complex, express` (et `format-cv` pour les trois stages CV seul : `chargement-cv`, `extraction-cv`, `mise-a-jour-cv`). `complex` et `express` partagent l'**appartenance** de `standard` (mêmes stages actifs) ; leur différence est portée par l'**axe Depth** (`comprehensive` / `minimal`) et par les **allègements** notés ➖ dans la matrice ci-dessus (ex. `croisement-profils` allégé sous `express`), **pas** par une liste de stages différente. La matrice reste la **vue lisible** de ces activations/allègements.

> **Granularité `format-cv` (par stage, pas par phase entière).** Ce scope n'active qu'un stage par phase concernée :
> - ¹ Initialisation : `chargement-cv` ✅ ; `reception-ao` ❌.
> - ² Analyse : `extraction-cv` ✅ (produit la fiche d'analyse Markdown versionnée = archivage/formatage) ; `parse-ao` ❌.
> - ³ Clôture : `mise-a-jour-cv` ✅ ; `livraison` ❌ ; `export-cv` ❌.
> - ⁴ `export-cv` : seul stage actif sous le scope `export-cv`.
> - ⁵ `export-cv` : `human_gate: none` ; la demande d'export de l'humain, tracée sur l'issue, autorise l'écriture du livrable et la suppression du livrable remplacé.
>
> Les phases **Matching** (`croisement-profils`, `classement-profils`) et **Validation** (`remplissage-grille`, `presentation-resultats`) sont **entièrement ignorées**. Exactement trois stages déclarent `format-cv` : `chargement-cv`, `extraction-cv`, `mise-a-jour-cv`. Un seul stage déclare `export-cv` : `export-cv`.
