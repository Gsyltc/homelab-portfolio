---
name: architecture-donnees-gabarits
description: "Architecture de données : modélisation (7 familles de bases, formes normales, ACID), plateformes (Snowflake, Microsoft Fabric, Databricks, SAP, IBM Guardium, Denodo ; Azure : ADLS, Synapse, Power BI, Cosmos DB ; AWS : Glue, Athena, Redshift, OpenSearch, DynamoDB, RDS/Aurora ; Talend, Debezium, Microsoft Purview, Spark, Neo4j/graphe, Elasticsearch), patrons d'architecture (Outbox/Inbox, CDC, Event sourcing, CQRS, Medallion, Lambda/Kappa, ETL/ELT, Data virtualization, Reverse ETL, Data sharing, Data mesh, Data Vault et dimensionnel), règlementations protection des données (Québec Loi 25, Canada LPRPDE / PIPEDA, Europe RGPD, USA), aide à la décision (matrice pondérée, TCO), intégrations inter-plateformes. Utiliser pour : conception et choix d'architecture de données, sélection et comparaison de plateformes data, modélisation, analyse de coûts plateformes, conformité réglementation données, traçabilité et sécurisation des données."
metadata:
  agent-created: "true"
---

# Skill — Architecture de données

Connaissances et outils pour concevoir, choisir et guider l'architecture de données : modélisation, plateformes, patrons d'architecture, règlementation, aide à la décision.

## Workflow

- Step 1: Besoin identifié
- Step 2: Fiches nécessaires chargées via la table de routage
- Step 3: Gabarits appliqués (modèle de données, matrice de décision)
- Step 4: Coûts estimés avec `scripts/cout_plateformes.py --plateforme <p>` → code retour 0, estimation TCO et hypothèses affichées (si plateformes comparées)
- Step 5: Conformité règlementaire vérifiée
- Step 6: Recommandation documentée

## Critères de complétion

- [ ] `scripts/cout_plateformes.py` renvoie le code retour 0 pour chaque plateforme en short-list (si plateformes comparées) et sa sortie est citée.
- [ ] Chaque fiche chargée l'a été via la table de routage (liste des fiches citée dans la recommandation).
- [ ] La conformité règlementaire applicable est nommée dans la recommandation (norme citée).

Si un critère échoue, corriger puis relancer la validation avant de continuer.

## Structure (lazy loading)

Charger **à la demande** selon le besoin identifié ; ne pas charger tout le répertoire d'un coup. Le lazy loading est porté par cette table de routage et l'unité « une fiche par sujet » — pas par du front matter YAML par fichier (la spec Agent Skills n'en définit aucun hors `SKILL.md`, où les champs sont fermés).

| Besoin | Fichier(s) à charger |
|--------|----------------------|
| Modélisation d'une base de données | `references/bases-de-donnees.md` (7 familles, formes normales, ACID) + `gabarits/modele-de-donnees.md` |
| Choix d'une plateforme ou comparaison | `references/choix-plateforme.md` (guide de sélection : cas d'usage, simplicité d'intégration, sécurité, pièges, matrice d'intégrations inter-plateformes) puis, seulement pour la plateforme en short-list, `plateformes/<nom>.md` + `scripts/cout_plateformes.py` (calculateur TCO) + `references/aide-a-la-decision.md` + `gabarits/matrice-decision-donnees.md`. |
| Choisir un ou plusieurs patrons à partir d'un besoin | `references/choix-patron.md` (besoin → patron(s), matrice de compatibilité, pièges de combinaison) puis, seulement pour les patrons retenus, `patrons/<nom>.md` |
| Patrons d'architecture de données | `patrons/<nom>.md` (une fiche par patron : Outbox/Inbox, CDC, Event sourcing, CQRS, Medallion, Lambda/Kappa, ETL/ELT, Data virtualization, Reverse ETL, Data sharing, Data mesh, Data Vault et dimensionnel) |
| Implémenter un patron sur une plateforme (complexité, effort, coût) | `references/mapping-patrons-plateformes.md` (tableau patrons × plateformes) puis `patrons/<nom>.md` pour le détail |
| Règlementation protection des données | `references/protection-donnees.md` (Québec, Canada, Europe, USA) |
| Alignement TOGAF, principes de données, livrables et traçabilité ABB → SBB | `references/alignement-togaf.md` |
| Cycle de vie des données | Classification, rétention et étapes du cycle : `references/protection-donnees.md` (§ Cycle de vie des données). Le document de cycle de vie d'un projet relève de la documentation d'architecture de la solution, hors de cette skill |

## Plateformes couvertes

Une fiche par plateforme dans `plateformes/` :

- `snowflake.md`
- `microsoft-fabric.md`
- `databricks.md`
- `sap.md` (HANA / Datasphere / BW)
- `ibm-guardium.md` (+ comparaison des solutions similaires : BigID, Collibra, Immuta, Varonis…)
- `denodo.md` (virtualisation ; alternative : Dremio)
- Azure : `azure-data-lake-storage.md`, `azure-synapse.md`, `power-bi.md`, `azure-cosmos-db.md`
- AWS : `aws-glue.md`, `aws-athena.md`, `aws-redshift.md`, `aws-opensearch.md`, `aws-dynamodb.md`, `aws-rds-aurora.md`
- Intégration et CDC : `talend.md`, `debezium.md`
- Gouvernance : `microsoft-purview.md`
- Moteur de calcul : `apache-spark.md`
- Bases spécialisées : `neo4j-graphe.md` (et autres bases graphe), `elasticsearch.md`

Chaque fiche contient : positionnement, modèle de coût natif, intégration multiplateformes, pièges, renvois vers le calculateur de coût (`scripts/cout_plateformes.py`) et les patrons associés. Aucun prix dans les fiches : la seule source chiffrée est `scripts/cout_plateformes.py`, datée et sourcée (avertissement de péremption au-delà de 12 mois, à vérifier à la date d'usage).

Pour comparer ou choisir entre plateformes, charger d'abord `references/choix-plateforme.md` : une seule lecture remplace les 22 fiches (cas d'usage adaptés, simplicité d'intégration, sécurité native, pièges, matrice d'intégrations inter-plateformes, sélection en trois critères).

## Patrons d'architecture

Une fiche par patron dans `patrons/` :

- `outbox-inbox.md`
- `cdc.md` (Change Data Capture)
- `event-sourcing.md`
- `cqrs.md`
- `medallion.md` (bronze/silver/gold — Databricks, Fabric)
- `lambda-kappa.md`
- `etl-elt.md`
- `data-virtualization.md`
- `reverse-etl.md`
- `data-sharing.md`
- `data-mesh.md`
- `data-vault-dimensionnel.md`

Cette skill ne couvre que les patrons de données. Les patrons applicatifs et d'intégration de services (Saga, Publisher-Subscriber, Materialized View, Compensating Transaction, Sharding, etc.) relèvent d'un catalogue de patrons de la solution, hors de cette skill. Toutes les fiches de `patrons/` suivent un même format (objectif, quand l'envisager ou non, prérequis logiciel et infrastructure, avantages/inconvénients, piliers Well-Architected, source) ; les services par plateforme sont dans « Prérequis > Infrastructure », le détail chiffré dans `references/mapping-patrons-plateformes.md`.

Pour choisir parmi les patrons, charger d'abord `references/choix-patron.md`.

## Références transverses

- `references/choix-patron.md` — guide de choix des patrons : besoin dominant → patron(s), matrice de compatibilité, pièges de combinaison ; entrée unique pour choisir un ou plusieurs patrons (lazy loading).
- `references/mapping-patrons-plateformes.md` — mapping patrons × plateformes : pour chaque patron, mise en œuvre sur Fabric, Snowflake, Databricks, SAP, Denodo, Guardium, avec adéquation, complexité (1-5), effort (jours-personne) et coût ($-$$$$) indicatifs ; les plateformes Azure, AWS, d'intégration, de gouvernance et de bases spécialisées y figurent aussi, uniquement pour les patrons auxquels elles conviennent.
- `references/choix-plateforme.md` — guide de sélection des plateformes : tableau comparatif (cas d'usage, simplicité d'intégration, sécurité, pièges), matrice d'intégrations inter-plateformes, sélection en trois critères ; entrée unique du comparatif (lazy loading).
- `references/bases-de-donnees.md` — les 7 familles de bases de données (relationnelles, colonne, document, clé-valeur, time series, graphe, vectorielle) : modéliser avec chacune, quand utiliser, hybrides ; formes normales (1NF → BCNF) et dénormalisation assumée ; ACID.
- `references/protection-donnees.md` — règlementations : Québec (Loi 25 : secteurs public et privé), Canada (LPRPDE / PIPEDA), Europe (RGPD et dérivés), USA (CCPA/CPRA et lois sectorielles) ; classification, cycle de vie, rétention.
- `references/alignement-togaf.md` — alignement TOGAF : positionnement dans l'ADM (phase C données), principes de données, livrables, briques ABB/SBB, contrôle de conformité, rattachement à l'architecture d'entreprise du client.
- `references/aide-a-la-decision.md` — méthode : identifier les options, critères et poids (somme = 100 %), analyse de coûts / TCO, recommandation traçable vers un ADR (Architecture Decision Record).

## Gabarits

- `gabarits/matrice-decision-donnees.md` — choix de plateformes data : coût, performance, gouvernance, conformité Québec/Europe/USA, écosystème, enfermement.
- `gabarits/modele-de-donnees.md` — conceptuel / logique / physique + contrôle des formes normales + traçabilité.

## Scripts

- `scripts/cout_plateformes.py` — **calculateur de coût unique multi-plateformes** (six plateformes : Snowflake, Fabric, Databricks, SAP, Guardium, Denodo ; les 16 autres ne sont pas couvertes, voir leurs fiches pour le modèle de coût natif) : entrée CLI cohérente (volumétrie, requêtes, rétention, utilisateurs → estimation TCO + hypothèses affichées) ; modèles de prix datés et sourcés par plateforme.

## Déclencheurs

**Français** : architecture de données, modélisation de données, bases de données, Snowflake, Microsoft Fabric, Databricks, SAP HANA, IBM Guardium, Denodo, virtualisation de données, Azure Data Lake, ADLS, Synapse, Power BI, Cosmos DB, AWS Glue, Athena, Redshift, OpenSearch, DynamoDB, Aurora, RDS, Talend, Debezium, Purview, Spark, Neo4j, base graphe, Elasticsearch, choix de plateforme, comparaison de plateformes data, intégration inter-plateformes, sécurité des données, Outbox, Inbox, CDC, Change Data Capture, ETL, ELT, reverse ETL, data sharing, partage de données, data mesh, produit de données, Data Vault, modèle dimensionnel, modèle en étoile, event sourcing, CQRS, medallion, lambda architecture, kappa architecture, choix de patron, combinaison de patrons, formes normales, ACID, RGPD, loi 25, LPRPDE, PIPEDA, CCPA, protection des données personnelles, classification des données, cycle de vie des données, traçabilité des données, TOGAF, alignement TOGAF, ADM, principes de données, TCO, coût plateforme, matrice de décision.

**Anglais** : data architecture, data modeling, database design, Snowflake, Microsoft Fabric, Databricks, SAP HANA, IBM Guardium, Denodo, data virtualization, Azure Data Lake, Synapse, Power BI, Cosmos DB, AWS Glue, Athena, Redshift, OpenSearch, DynamoDB, Aurora, Talend, Debezium, Purview, Apache Spark, Neo4j, graph database, Elasticsearch, platform selection, cross-platform integration, data security, Outbox pattern, Inbox pattern, CDC, ETL, ELT, reverse ETL, data sharing, data mesh, data product, Data Vault, dimensional modeling, star schema, event sourcing, CQRS, medallion architecture, lambda architecture, kappa architecture, pattern selection, pattern combination, normal forms, ACID, GDPR, PIPEDA, CCPA, data classification, data lifecycle, data lineage, TOGAF alignment, ADM, data principles, TCO, cost analysis, decision matrix.
