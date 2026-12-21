---
name: architecture-donnees-gabarits
description: "Architecture de données : modélisation (7 familles de bases, formes normales, ACID), plateformes (Snowflake, Microsoft Fabric, Databricks, SAP, IBM Guardium, Denodo ; Azure : ADLS, Synapse, Power BI, Cosmos DB ; AWS : Glue, Athena, Redshift, OpenSearch, DynamoDB, RDS/Aurora ; Talend, Debezium, Microsoft Purview, Spark, Neo4j/graphe, Elasticsearch), patrons d'architecture (Outbox/Inbox, CDC, Event sourcing, CQRS, Medallion, Lambda/Kappa, ETL/ELT, Data virtualization, Reverse ETL, Data sharing, Data mesh, Data Vault et dimensionnel), règlementations protection des données (Québec, Canada, Europe, USA), aide à la décision (matrice pondérée, TCO), intégrations inter-plateformes. Utiliser pour : conception et choix d'architecture de données, sélection et comparaison de plateformes data, modélisation, analyse de coûts plateformes, conformité réglementation données, traçabilité et sécurisation des données."
metadata:
  agent-created: "true"
---

# Skill — Architecture de données

Connaissances et outils pour concevoir, choisir et guider l'architecture de données : modélisation, plateformes, patrons d'architecture, règlementation, aide à la décision.

## Structure (lazy loading)

Charger **à la demande** selon le besoin identifié ; ne pas charger tout le répertoire d'un coup. Le lazy loading est porté par cette table de routage et l'unité « une fiche par sujet » — pas par du front matter YAML par fichier (la spec Agent Skills n'en définit aucun hors `SKILL.md`, où les champs sont fermés).

| Besoin | Fichier(s) à charger |
|--------|----------------------|
| Modélisation d'une base de données | `references/bases-de-donnees.md` (7 familles, formes normales, ACID) + `gabarits/modele-de-donnees.md` |
| Choix d'une plateforme ou comparaison | `references/choix-plateforme.md` (guide de sélection : cas d'usage, simplicité d'intégration, sécurité, pièges, matrice d'intégrations inter-plateformes) puis, seulement pour la plateforme en short-list, `plateformes/<nom>.md` + `scripts/cout_plateformes.py` (calculateur TCO) + `references/aide-a-la-decision.md` + `gabarits/matrice-decision-donnees.md`. Scoring assisté par Laya : `scripts/scoring_plateformes.py` (contrat `scripts/plateformes/scoring-plateformes.questions.json`, skill `laya` en dépendance) |
| Choisir un ou plusieurs patrons à partir d'un besoin | `references/choix-patron.md` (besoin → patron(s), matrice de compatibilité, pièges de combinaison) puis, seulement pour les patrons retenus, `patrons/<nom>.md` |
| Patrons d'architecture de données | `patrons/<nom>.md` (une fiche par patron : Outbox/Inbox, CDC, Event sourcing, CQRS, Medallion, Lambda/Kappa, ETL/ELT, Data virtualization, Reverse ETL, Data sharing, Data mesh, Data Vault et dimensionnel) |
| Implémenter un patron sur une plateforme (complexité, effort, coût) | `references/mapping-patrons-plateformes.md` (tableau patrons × plateformes) puis `patrons/<nom>.md` pour le détail |
| Règlementation protection des données | `references/protection-donnees.md` (Québec, Canada, Europe, USA) |
| Cycle de vie des données (document projet) | Gabarit existant : skill `architecture-solution-gabarits`, fichier `gabarits/10-cycle_vie_donnees.md` (niveau solution — ne pas dupliquer) |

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

Chaque fiche contient : positionnement, modèle de coût natif, intégration multiplateformes, pièges, renvois vers le calculateur de coût (`scripts/cout_plateformes.py`) et les patrons associés. Modèles de prix **datés et sourcés** (mention « à vérifier à la date d'usage »).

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

Les patrons applicatifs et d'intégration de services (Saga, Publisher-Subscriber, Materialized View, Compensating Transaction, Sharding, etc.) sont dans la skill `architecture-solution-gabarits` (`patron-architecture/`) : ne pas les dupliquer ici. Toutes les fiches de `patrons/` suivent le format de ce catalogue (objectif, quand l'envisager ou non, prérequis logiciel et infrastructure, avantages/inconvénients, piliers Well-Architected, source) ; les services par plateforme sont dans « Prérequis > Infrastructure », le détail chiffré dans `references/mapping-patrons-plateformes.md`.

Pour choisir parmi les patrons, charger d'abord `references/choix-patron.md`.

## Références transverses

- `references/choix-patron.md` — guide de choix des patrons : besoin dominant → patron(s), matrice de compatibilité, pièges de combinaison ; entrée unique pour choisir un ou plusieurs patrons (lazy loading).
- `references/mapping-patrons-plateformes.md` — mapping patrons × plateformes : pour chaque patron, mise en œuvre sur Fabric, Snowflake, Databricks, SAP, Denodo, Guardium, avec adéquation, complexité (1-5), effort (jours-personne) et coût ($-$$$$) indicatifs ; les plateformes Azure, AWS, d'intégration, de gouvernance et de bases spécialisées y figurent aussi, uniquement pour les patrons auxquels elles conviennent.
- `references/choix-plateforme.md` — guide de sélection des plateformes : tableau comparatif (cas d'usage, simplicité d'intégration, sécurité, pièges), matrice d'intégrations inter-plateformes, sélection en trois critères ; entrée unique du comparatif (lazy loading).
- `references/bases-de-donnees.md` — les 7 familles de bases de données (relationnelles, colonne, document, clé-valeur, time series, graphe, vectorielle) : modéliser avec chacune, quand utiliser, hybrides ; formes normales (1NF → BCNF) et dénormalisation assumée ; ACID.
- `references/protection-donnees.md` — règlementations : Québec (loi 25 secteur public, loi 25 / PPL 78 secteur privé), Canada (LPRPDE), Europe (RGPD et dérivés), USA (CCPA/CPRA et lois sectorielles) ; classification, cycle de vie, rétention.
- `references/aide-a-la-decision.md` — méthode : identifier les options, critères et poids (somme = 100 %), analyse de coûts / TCO, recommandation traçable vers l'ADR et le gabarit DAS `07`.

## Gabarits

- `gabarits/matrice-decision-donnees.md` — choix de plateformes data : coût, performance, gouvernance, conformité Québec/Europe/USA, écosystème, enfermement.
- `gabarits/modele-de-donnees.md` — conceptuel / logique / physique + contrôle des formes normales + traçabilité.

## Scripts

- `scripts/cout_plateformes.py` — **calculateur de coût unique multi-plateformes** (six plateformes d'origine ; les plateformes ajoutées par HOM-537 ne sont pas couvertes, voir leurs fiches) : entrée CLI cohérente (volumétrie, requêtes, rétention, utilisateurs → estimation TCO + hypothèses affichées) ; modèles de prix datés et sourcés par plateforme.
- `scripts/scoring_plateformes.py` — **scoring Laya des plateformes** : contexte client + fiches plateformes en document, contrat `scripts/plateformes/scoring-plateformes.questions.json` (une question « noul » par critère × plateforme), appel Laya en une passe via la skill `laya` (`--laya-dir` ou `$LAYA_SCRIPTS_DIR`), agrégation pondérée déterministe (poids par critère, défaut 40/30/30, somme 100), classement + recommandation. Échec fermé : doute ou service indisponible → `non_evalue`, recommandation `humain` ; scores indicatifs (calibration du seuil différée), le TCO et la matrice pondérée restent la source de vérité. Tests : `scripts/tests/test_scoring_plateformes.py` (faux service, aucun réseau).

## Déclencheurs

**Français** : architecture de données, modélisation de données, bases de données, Snowflake, Microsoft Fabric, Databricks, SAP HANA, IBM Guardium, Denodo, virtualisation de données, Azure Data Lake, ADLS, Synapse, Power BI, Cosmos DB, AWS Glue, Athena, Redshift, OpenSearch, DynamoDB, Aurora, RDS, Talend, Debezium, Purview, Spark, Neo4j, base graphe, Elasticsearch, choix de plateforme, comparaison de plateformes data, intégration inter-plateformes, sécurité des données, scoring plateforme, scoring Laya, Outbox, Inbox, CDC, Change Data Capture, ETL, ELT, reverse ETL, data sharing, partage de données, data mesh, produit de données, Data Vault, modèle dimensionnel, modèle en étoile, event sourcing, CQRS, medallion, lambda architecture, kappa architecture, choix de patron, combinaison de patrons, formes normales, ACID, RGPD, loi 25, LPRPDE, CCPA, protection des données personnelles, classification des données, cycle de vie des données, traçabilité des données, TCO, coût plateforme, matrice de décision.

**Anglais** : data architecture, data modeling, database design, Snowflake, Microsoft Fabric, Databricks, SAP HANA, IBM Guardium, Denodo, data virtualization, Azure Data Lake, Synapse, Power BI, Cosmos DB, AWS Glue, Athena, Redshift, OpenSearch, DynamoDB, Aurora, Talend, Debezium, Purview, Apache Spark, Neo4j, graph database, Elasticsearch, platform selection, cross-platform integration, data security, Outbox pattern, Inbox pattern, CDC, ETL, ELT, reverse ETL, data sharing, data mesh, data product, Data Vault, dimensional modeling, star schema, event sourcing, CQRS, medallion architecture, lambda architecture, kappa architecture, pattern selection, pattern combination, normal forms, ACID, GDPR, PIPEDA, CCPA, data classification, data lifecycle, data lineage, TCO, cost analysis, decision matrix.
