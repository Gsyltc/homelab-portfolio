# Référence — Alignement TOGAF de l'architecture de données

Objectif : situer cette skill dans la méthode TOGAF (ADM, Content Framework, Architecture Repository) et dire quoi produire, où le ranger et comment le contrôler. Il s'agit d'un **alignement**, pas d'une conformité : TOGAF est un cadre, il ne certifie pas un document. Version de référence : TOGAF 10 (The Open Group). L'architecture d'entreprise du client (vision, principes, standards, catalogue, gouvernance) n'est pas couverte ici : elle est une entrée et une destination de ce travail.

## Positionnement dans l'ADM

| Phase ADM | Rôle de la skill | Fichier de la skill |
|-----------|------------------|---------------------|
| A, vision | Hors périmètre. Reprendre les objectifs d'entreprise du client. | — |
| B, métier | Entrée : besoins, entités métier, capacités. Ne pas les redéfinir. | `gabarits/modele-de-donnees.md` (§ 1) |
| **C, systèmes d'information (données)** | Cœur de la skill : modèle de données, classification, cycle de vie, sécurité des données, patrons de données. | `references/bases-de-donnees.md`, `gabarits/modele-de-donnees.md`, `patrons/`, `references/protection-donnees.md` |
| D, technologie | Choix de plateformes data et estimation des coûts. | `references/choix-plateforme.md`, `plateformes/`, `scripts/cout_plateformes.py` |
| E, opportunités et solutions | Comparer les options et leurs combinaisons ; évaluer l'enfermement. | `references/choix-patron.md`, `references/mapping-patrons-plateformes.md`, `references/aide-a-la-decision.md` |
| F, migration | Séquencer les transitions ; patrons de migration progressive (Strangler Fig, CDC). | `references/choix-patron.md` |
| G, gouvernance de mise en œuvre | Contrôle de conformité, dérogations. | § Contrôle de conformité ci-dessous |
| H, gestion du changement | Revue périodique ; plateformes, prix et réglementation à revérifier. | — |

## Principes de données (format TOGAF : énoncé, justification, implications)

Quatre principes de départ à **proposer à l'humain** et à enregistrer parmi les principes d'architecture de l'entreprise du client (jamais décidés par un agent). Chaque principe se rattache à un objectif ou à une exigence de conformité de l'entreprise.

| Principe | Énoncé | Justification | Implications |
|----------|--------|---------------|--------------|
| Donnée comme actif | Chaque donnée a un propriétaire, un responsable et une classification. | Sans responsable, ni qualité ni conformité. | Classification (`references/protection-donnees.md`), responsable par entité dans le modèle. |
| Source de vérité unique | Chaque entité a un système de référence ; les copies sont dérivées et identifiées. | Évite les écarts et les doubles écritures. | Patrons de propagation (Outbox, CDC, Reverse ETL) avec règle de priorité explicite. |
| Données accessibles et sécurisées | L'accès suit le moindre privilège ; la sécurité et la conformité sont prévues dès la conception. | La correction après coup coûte plus cher. | Exigences de sécurité de l'entreprise appliquées aux données ; validation finale par l'architecte cybersécurité. |
| Standards ouverts et sortie possible | Privilégier des formats et interfaces ouverts ; évaluer l'enfermement. | Préserve la continuité et la négociation. | Évaluation de l'enfermement ; stratégie de sortie pour un niveau moyen ou élevé. |

## Livrables de la phase C (données)

Sélection des livrables du Content Metamodel de TOGAF utiles à la donnée ; la liste est partielle, compléter selon le projet.

| Livrable TOGAF | Couverture dans la skill |
|----------------|--------------------------|
| Catalogue des entités de données | Section « Entités métier » du modèle conceptuel ; à compléter avec propriétaire, classification et système de référence. |
| Matrice entité × application | À produire : une ligne par entité, une colonne par composant applicatif (créer, lire, modifier, supprimer). |
| Diagramme conceptuel, logique, physique | `gabarits/modele-de-donnees.md` |
| Cycle de vie et classification des données | `references/protection-donnees.md` (classification et cycle de vie). Le document de cycle de vie du projet relève de la documentation d'architecture de la solution. |
| Sécurité des données | Classification et réglementation : `references/protection-donnees.md`. |
| Diagramme de diffusion des données | Flux entre plateformes : matrice d'intégrations de `references/choix-plateforme.md`. |
| Diagramme de migration des données | Séquence de migration entre l'état actuel et l'état cible : patrons de migration progressive (`references/choix-patron.md`), à produire par projet. |
| Matrice entité × fonction métier | À produire : une ligne par entité, une colonne par fonction ou processus métier (créer, lire, modifier, supprimer). |
| Matrice de décision et ADR | `gabarits/matrice-decision-donnees.md`, tracée dans un ADR. |

## Briques d'architecture (ABB et SBB)

- **ABB (briques abstraites, ce que fait la capacité)** : les patrons de `patrons/` (Outbox/Inbox, CDC, Medallion, CQRS, etc.).
- **SBB (briques concrètes, avec quoi)** : les plateformes de `plateformes/` (Snowflake, Fabric, Debezium, etc.).
- **Traçabilité ABB → SBB** : `references/mapping-patrons-plateformes.md` (adéquation, complexité, effort, coût). Une SBB retenue est inscrite au catalogue des composants de l'entreprise (couche données), avec son enfermement et sa stratégie de sortie.

## Contrôle de conformité (phase G)

Pour chaque projet, verdict **conforme**, **non conforme** ou **dérogation** (décision humaine tracée, jamais décidée par un agent) sur :

1. les principes d'architecture ci-dessus et les standards imposables, dont la protection des données ;
2. les exigences de sécurité de l'entreprise (classification, chiffrement, accès) ;
3. la cohérence des patrons retenus (matrice de compatibilité de `references/choix-patron.md`) ;
4. la présence d'un ADR par choix de plateforme ou de patron structurant ;
5. la date des hypothèses de prix et de réglementation (revérifier si plus de 12 mois).

La revue de sécurité reste exécutée. Toute exigence de sécurité dérogée requiert un risque résiduel documenté et une acceptation humaine nominative et tracée. Une dérogation ne dispense jamais du contrôle de sécurité.

## Rattachement à l'architecture d'entreprise

Les données se rattachent à l'architecture d'entreprise du client par : la couche données de l'architecture cible et du catalogue des composants, les exigences de sécurité (identité, données, classification) et les standards de conformité. Aucune rubrique dédiée n'est requise.
