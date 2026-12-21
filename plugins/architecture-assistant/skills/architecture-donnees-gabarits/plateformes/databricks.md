# Plateforme — Databricks

## Positionnement

Databricks est une plateforme unifiée de données et d'IA basée sur Apache Spark, créée par les créateurs de Spark. Elle est particulièrement adaptée aux workloads de big data, au machine learning à grande échelle, et aux architectures lakehouse.

**Cas d'usage typiques** :
- Data engineering avec Spark (ETL/ELT massif).
- Machine learning et IA (MLflow, Delta Lake, Feature Store).
- Architecture lakehouse (Delta Lake + Unity Catalog).
- Analytics interactifs (Databricks SQL, notebooks collaboratifs).

## Modèle de coût natif

Databricks facture via **DBUs (Databricks Units)** : une unité de calcul qui dépend du type de workload (jobs, notebooks, SQL warehouses, etc.) et de la taille du cluster.

**Prix** : aucun chiffre repris dans cette fiche (les tarifs évoluent). Consulter la grille de l'éditeur à la date d'usage ; les hypothèses datées (décembre 2024) du calculateur `scripts/cout_plateformes.py` servent d'ordre de grandeur uniquement.

**Optimisations de coût** :
- Cluster pools et auto-termination des clusters.
- Jobs clusters (moins cher que all-purpose clusters).
- Photon engine (accélérateur Spark natif) pour réduire le temps d'exécution.
- Reserved instances (AWS/Azure) pour réduire le coût des VMs sous-jacentes.

## Intégration multiplateformes

Databricks s'intègre nativement avec :
- **Azure** : synchrone avec Azure Data Lake Storage Gen2, Azure Synapse, Microsoft Fabric (via Delta Lake sharing).
- **Snowflake** : exchange de données via Delta Lake sharing ou connectors tiers (Fivetran, Airbyte).
- **SAP** : extraction via SAP Data Services ou connectors JDBC/ODBC.
- **Denodo** : virtualisation au-dessus de Databricks (fédération de sources).

## Pièges

- **Coûts de clusters** : un cluster all-purpose mal configuré peut générer des coûts élevés ; utiliser des jobs clusters et auto-termination.
- **Photon engine** : accélère Spark mais peut augmenter le coût par DBU ; à évaluer selon les workloads.
- **Unity Catalog** : gouvernance unifiée des données (Azure, AWS, Databricks) mais nécessite une configuration soignée pour éviter les accès non maîtrisés.

## Renvois

- Calculateur de coût : `scripts/cout_plateformes.py --plateforme databricks`
- Patrons associés : Medallion (architecture lakehouse native avec Delta Lake), CDC (via Delta Lake streaming ou Spark structured streaming).
