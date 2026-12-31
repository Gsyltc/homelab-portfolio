# Workflow Matching Appels d'Offres ↔ CV des collaborateurs

> **Pour l'humain** : voir le guide d'utilisation. Ce README est la documentation technique de structure.

## Vue d'ensemble

Workflow A2A qui :
1. **analyse un appel d'offres (AO)** fourni en PDF ;
2. **analyse les CV** des collaborateurs (pièces jointes, supprimés après extraction) ;
3. **croise** profils recherchés ↔ profils CV avec un **score pondéré** ;
4. **remplit une grille d'évaluation client** (fournie par l'humain) après validation ;
5. **met à jour les données des CV** (acquisition) ;
6. **exporte un CV livrable** (stage `export-cv`, scope dédié) — **PDF ou DOCX**, gabarit `cv-entretien` par défaut, contrôle ATS, **Markdown sur demande explicite**.

## Règles obligatoires (mandatory)

Aucune n'est optionnelle ; source unique et détail : [governance-security](common/protocols/governance-security.md).

- **Lazy loading** — charger au démarrage uniquement le léger (métadonnées CV, résumé AO, liste des agents) ; différer les contenus complets (CV, AO, grille) au stage qui en a besoin. Un chargement complet prématuré est une non-conformité.
- **Communication agent ↔ agent** — YAML joint + commentaire minimal (mention active + nom du fichier) ; la mission et le livrable ne transitent **jamais** en prose.
- **Communication agent ↔ humain** — gate Markdown **focalisée sur la décision** (décision en tête, faits-clés bornés, options, renvoi au YAML joint), présentée par le **seul Coordinateur** et close par une **mention humaine active** ; jamais l'enveloppe brute, jamais un simple pointeur, jamais la recopie intégrale du YAML.
- **Validation humaine granulaire**, **piste d'audit** sur l'issue (artefacts joints + commentaire minimal de référence, sans récit d'étape), **ne jamais inventer**. Un doute ⇒ halt-and-ask.

## Structure

```
matching-cv-ao/
├── common/
│   ├── conductor.md                    # Instructions du coordinateur (source unique)
│   ├── protocols/
│   │   ├── plateforme.md               # Primitives neutres + section Multica (fin)
│   │   ├── stage-definition.md         # Schéma d'une fiche de stage
│   │   ├── stage-protocol.md           # Cycle générique d'exécution
│   │   ├── governance-security.md      # Acteurs, communication, garde-fous
│   │   ├── reviewer.md                 # Revue de cohérence
│   │   ├── sensors-execution.md        # Lancement des sensors & gates
│   │   └── scopes-and-axes.md          # Scopes & axes
│   └── stages/{initialisation,analyse,matching,validation,cloture}/
├── scopes/                             # standard · complex · express · format-cv · export-cv
├── sensors/                            # Gates & sensors advisory
├── agents/                             # 4 fiches d'agent
└── README.md
```

## Phases

| Phase | N° | Stages | Gate humain |
| --- | --- | --- | --- |
| **Initialisation** | 0 | [`reception-ao`](common/stages/initialisation/reception-ao.md) · [`chargement-cv`](common/stages/initialisation/chargement-cv.md) | Non (bootstrap) |
| **Analyse** | 1 | [`parse-ao`](common/stages/analyse/parse-ao.md) · [`extraction-cv`](common/stages/analyse/extraction-cv.md) | Léger |
| **Matching** | 2 | [`croisement-profils`](common/stages/matching/croisement-profils.md) · [`classement-profils`](common/stages/matching/classement-profils.md) | Non (rapport de scores en Phase 3) |
| **Validation** | 3 | [`presentation-resultats`](common/stages/validation/presentation-resultats.md) · [`remplissage-grille`](common/stages/validation/remplissage-grille.md) | Granulaire |
| **Clôture** | 4 | [`livraison`](common/stages/cloture/livraison.md) · [`mise-a-jour-cv`](common/stages/cloture/mise-a-jour-cv.md) (données) · [`export-cv`](common/stages/cloture/export-cv.md) (scope `export-cv`) | Explicite (`export-cv` : aucune) |

> `human_gate` (blocage humain) ≠ nature d'une revue/sensor. « Advisory » qualifie une revue ou un sensor.

## Agents

Acteurs et responsabilités : source unique dans [governance-security](common/protocols/governance-security.md) (§ Acteurs et responsabilités). Fiches d'agent :

| Agent | Rôle |
| --- | --- |
| [**Coordinateur Matching**](agents/coordinateur-matching-agent.md) | Orchestre, contrôle les livrables, présente les gates. |
| [**Analyste RFP**](agents/analyste-rfp-agent.md) | Parse l'AO, extrait exigences + profils, évalue l'expertise de firme. |
| [**Gestionnaire CV**](agents/gestionnaire-cv-agent.md) | Extrait les CV, met à jour leurs données, filtre l'éligibilité, maintient les contextes clients, produit les CV livrables. |
| [**Matcher Profils**](agents/matcher-profils-agent.md) | Croise profils ↔ exigences, calcule le score pondéré. |

## Synchronisation des agents déployés

**Le dépôt est la source unique.** Le corps d'une fiche `agents/<agent>.md` (après le front-matter) **est** le texte d'instructions de l'agent déployé ; `display_name` et `description` viennent du front-matter. La `description` déployée est **limitée à 255 caractères** par la plateforme : les front-matters des fiches doivent rester dans cette borne (le détail vit dans le corps et les compétences). Les compétences restent importées et assignées séparément (voir [CONTRIBUTING](../CONTRIBUTING.md)).

| Rôle déployé | Fiche (source) |
| --- | --- |
| Coordinateur Matching | [`agents/coordinateur-matching-agent.md`](agents/coordinateur-matching-agent.md) |
| Analyste RFP | [`agents/analyste-rfp-agent.md`](agents/analyste-rfp-agent.md) |
| Gestionnaire CV | [`agents/gestionnaire-cv-agent.md`](agents/gestionnaire-cv-agent.md) |
| Matcher Profils | [`agents/matcher-profils-agent.md`](agents/matcher-profils-agent.md) |

**Règle de couplage (anti-divergence).** Une évolution d'instruction se fait **en un seul geste** :

1. modifier la fiche dans le dépôt ;
2. re-déployer l'agent depuis la fiche (nom, description, instructions) — avant de clôturer la PR/issue ;
3. vérifier la non-divergence : le texte déployé doit être **identique** au corps de la fiche.

Aucune correction directe dans la plateforme : une correction repasse toujours par la fiche. Une PR qui touche `agents/` déclare l'état du déploiement (déployé, ou non + raison/ticket). Mécanismes concrets (commandes, comparaison) : [plateforme](common/protocols/plateforme.md) § Multica.

## Compétences (skills)

Le détail opératoire vit dans le plugin `rh-assistant` ; les fiches d'agent restent **slim**.

| Compétence | Rôle |
| --- | --- |
| `cv-analyse` | Acquisition : extraction d'un CV → livrables versionnés, archivage, MIFI, localisation, disponibilité, **éligibilité** (Études / Localisation / Certifications strictes), **mise à jour des données** et recalcul des durées et des mois. Producteur des contextes clients. |
| `contexte-client` | Référentiel `${ROOT_DIRECTORY}/clients/<nom-client>.yaml` : schéma, nommage, maintenance. Producteur : Gestionnaire CV ; lecteurs : Analyste RFP, `cv-generation`. |
| `cv-generation` | Production : CV livrable PDF ou DOCX depuis un gabarit fourni (`cv-entretien` par défaut), réutilisation sous 7 jours, contrôle ATS (`scripts/ats_check.py`), règles de rédaction ; Markdown sur demande. Sans gate. |

## Scoring pondéré

| Critère | Poids |
| --- | --- |
| Expérience en projets | 45 % |
| Compétences (compétences + technologies + méthodologies) | 30 % |
| Études | 10 % |
| Certifications | 5 % |
| Langues | 5 % |
| Disponibilité | 5 % |

Pondération **immuable**, définie dans `matching-scoring` (source unique). Toute évolution = validation humaine tracée (ADR), voir [ADR-0032](../decisions/0032-refonte-ponderation-scoring-matching.md).

## Type de collaborateur & rémunération

`type_collaborateur` ∈ `alithya | recrutement | offre_conditionnelle | pigiste | non_disponible` ; il **qualifie la disponibilité**.

| Type | Signification | Disponibilité | Rémunération |
| --- | --- | --- | --- |
| `alithya` | Interne | selon `disponibilite` | salaire annuel |
| `recrutement` | Candidat en recrutement | conditionnelle à l'embauche | non fixée |
| `offre_conditionnelle` | Mobilisable si l'AO est remporté | conditionnelle | salaire annuel |
| `pigiste` | Freelance validé au recrutement | **100 % — `taux_utilisation = 0`** | taux horaire |
| `non_disponible` | Ne peut pas être positionné | — | écarté (`exclu`) |

Transitions **strictes** (seul l'état courant est porté) : `recrutement → offre_conditionnelle | pigiste | alithya`, `offre_conditionnelle → alithya`, tout état `→ non_disponible`. Détail : compétence `cv-analyse`.

## Équivalence MIFI & conformité études

Chaque profil porte un objet `mifi` à **4 états** (`non_requise`, `oui`, `non`, `a_verifier` ; non tranché ⇒ signalement au Coordinateur, repris à la gate). Pour un **AO gouvernemental**, le niveau d'études est un **critère éliminatoire** (filtre amont + double check aval du Matcher). Détail : `cv-analyse` (MIFI, filtre) et `matching-scoring` (double check).

## Localisation & certifications

- **Localisation** : l'AO porte `localisation_travail` (`mode` ∈ `teletravail|sur_site|hybride|non_precise` ; `ville_site` + `rayon_km`, 70 km par défaut). Candidat hors rayon ⇒ `exclu` ; ville manquante ⇒ `a_verifier` ; non applicable en télétravail.
- **Certifications** : `certifications_requises[]` avec `criticite` ∈ `obligatoire|souhaitee|nice-to-have`. `obligatoire` non détenue ⇒ `exclu` ; détention non tranchée ⇒ `a_verifier` ; `souhaitee` n'exclut jamais.
- Détail : `rfp-analyse` (détection) et `cv-analyse` (filtre).

## Contextes clients & expertise de firme

Référentiel partagé : **un fichier par client** dans `${ROOT_DIRECTORY}/clients/<nom-client>.yaml` (contexte de la société + mandats réalisés). `contexte-client` en est la source unique.

- **Producteur — Gestionnaire CV** : lors d'un CV long contenant un contexte client, créer/compléter le fichier, **jamais d'écrasement aveugle**.
- **Consommateur — Analyste RFP** : lire le référentiel et produire `expertise_firme` (`conforme|minimums_non_atteints|indeterminable`).
- **Non bloquant** : si les minimums ne sont pas atteints, **gate humaine légère** (poursuivre ou compléter le référentiel) ; sensor advisory `expertise-firme`.

## Communication

Définie une seule fois dans [governance-security](common/protocols/governance-security.md) :
- **Agent ↔ Agent** : **YAML joint** (message A2A, format compact) + commentaire minimal (mention active + nom du fichier). La mission (objectif, périmètre, critères d'acceptation) et le livrable vivent **dans le YAML**, jamais en prose dans le fil.
- **Retour** : YAML `retour` joint + **mention active de l'assigneur en dernière action** ; c'est ce lien qui déclenche la reprise (une réponse en clair ne déclenche rien).
- **Agent ↔ Humain** : **gate focalisée sur la décision** — décision en tête, faits-clés bornés, options `Accepter` / `Corriger : <alternative>` / `Rejeter`, renvoi au YAML joint pour le détail ; close par une **mention humaine active** obligatoire. Jamais de recopie/reformulation intégrale du YAML, jamais un simple pointeur.

Les mécanismes concrets (syntaxe de mention, pièces jointes, statuts, vérification du déclenchement) sont dans [plateforme](common/protocols/plateforme.md).

## Stockage

| Élément | Emplacement |
| --- | --- |
| CV sources | **Pièces jointes**, supprimés après extraction. |
| Gabarits CV | `${ROOT_DIRECTORY}/gabarits/cv/` — jamais inventés. |
| Analyses CV (dernière à la racine, archives dans `cv/archives/`) | `${ROOT_DIRECTORY}/collaborateurs/<nom-prenom>/cv/` |
| CV livrable | même répertoire, `<YYYY-mm-dd>-<nom>-<type-gabarit>.{docx,pdf}` (ou `-cv.md` sur demande) ; un seul livrable par format et gabarit |
| Résumés AO | `${ROOT_DIRECTORY}/ao/<client>/<titre-ao>` |
| Contextes clients | `${ROOT_DIRECTORY}/clients/<nom-client>.yaml` |
| Grille | Fournie par l'humain — **ne jamais inventer**. |

> **Enracinement `${ROOT_DIRECTORY}`** (chemins persistants, halt-and-ask sur workdir éphémère) et **format du CV livrable** : définis dans le [conductor](common/conductor.md). L'organisation du répertoire `cv/` vit dans `cv-analyse` / `cv-generation`.
>
> **Export de CV** (traçabilité) : séparation acquisition / production [ADR-0118](../decisions/0118-separation-acquisition-et-production-des-cv-stage-export-cv.md) ; réutilisation, renouvellement et gabarit par défaut [ADR-0119](../decisions/0119-reutilisation-et-renouvellement-du-cv-livrable-pdf-docx.md) ; conformité ATS et rédaction [ADR-0120](../decisions/0120-conformite-ats-et-redaction-du-cv-livrable.md).

## Utilisation

1. Créer une issue / demander le workflow au Coordinateur Matching.
2. Fournir le PDF d'AO en pièce jointe.
3. Le workflow se déroule avec des points de validation humaine.
4. Fournir la grille quand elle est demandée.
5. Valider les profils un par un (`Accepter` / `Corriger : <alternative>` / `Rejeter`).
6. Valider la livraison finale.

## Plateforme d'exécution

Le workflow décrit des **primitives neutres** — mention active, artefact joint, piste d'audit, gate humaine, statut — valables sur toute plateforme d'agents collaboratifs. Les mécanismes concrets (syntaxe des liens de mention, pièces jointes, statuts, vérification du déclenchement) sont définis **une seule fois** dans [plateforme](common/protocols/plateforme.md), dont la section finale ne s'applique que si la plateforme d'exécution est Multica. Sur toute autre plateforme, fournir un équivalent des primitives neutres. Aucune commande ni syntaxe de lien n'est codée en dur dans ce README.
