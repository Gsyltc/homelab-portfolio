# Plateforme — AWS Glue

## Positionnement

AWS Glue est le service d'intégration de données serverless d'AWS : jobs ETL Apache Spark (ou Python), crawlers, **Glue Data Catalog** (catalogue de métadonnées Hive-compatible partagé avec Athena, Redshift Spectrum, EMR et Lake Formation) et Glue Data Quality.

**Cas d'usage typiques** :
- ETL/ELT sur S3 (Parquet, Iceberg, Delta, Hudi).
- Catalogue central d'un lac de données AWS.
- Chargement vers Redshift, RDS/Aurora, OpenSearch.

## Modèle de coût natif

- **Jobs** : facturés à la seconde en DPU (unités de traitement de données), avec un minimum de facturation par exécution (à vérifier).
- **Crawlers** : facturés à la durée en DPU.
- **Data Catalog** : gratuit jusqu'à un seuil d'objets et de requêtes, payant au-delà.

**Prix** : consulter la grille AWS à la date d'usage. Aucun chiffre repris ici.

**Optimisations de coût** : version Flex pour les jobs non urgents, mise à l'échelle automatique, formats colonnes partitionnés, planification des crawlers (ou mise à jour du catalogue par le job).

## Intégration multiplateformes

- **S3, Athena, Redshift, EMR, Lake Formation** : Data Catalog partagé.
- **RDS/Aurora, DynamoDB, OpenSearch, Kafka (MSK)** : connecteurs JDBC et natifs.
- **Snowflake, Databricks** : connecteurs Glue ; Databricks peut utiliser le Data Catalog comme métastore.
- **Debezium/DMS** : alimentent S3, que Glue transforme.

## Pièges

- **Crawlers** : schémas inférés instables, coûts récurrents ; préférer des schémas déclarés.
- **Démarrage à froid** des jobs Spark : peu adapté à la faible latence.
- **Sur-dimensionnement** des DPU sans mesure.
- **Verrouillage AWS** par le catalogue et les scripts spécifiques (DynamicFrame).

## Renvois

- Calculateur de coût : non couvert par `scripts/cout_plateformes.py`.
- Patrons associés : Medallion (transformations bronze → gold), CDC (application des changements sur tables Iceberg/Hudi), Lambda/Kappa (Glue Streaming).
- Voir aussi : `aws-athena.md`, `apache-spark.md`, `talend.md` (alternative d'intégration).
