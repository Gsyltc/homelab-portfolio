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

**Modèles de prix indicatifs (à vérifier à la date d'usage)** :
- DBUs : ~0,15 à 0,80 $/DBU selon le type de workload et la région.
- Exemple : cluster all-purpose (~4 DBUs) ≈ 0,60 $/DBU ; jobs clusters (~2 DBUs) ≈ 0,15-0,30 $/DBU.
- Stockage : facturé séparément (Azure Data Lake Storage, AWS S3, ou Databricks File System).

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
