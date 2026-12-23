# Plateforme — Amazon Athena

## Positionnement

Athena est un moteur SQL interactif serverless (basé sur Trino/Presto) qui interroge directement les données de S3 déclarées dans le Glue Data Catalog. Prend en charge Parquet, ORC, JSON, CSV et les formats de tables Apache Iceberg (lecture, écriture, MERGE).

**Cas d'usage typiques** :
- Requêtes ad hoc et exploration sur un lac S3, sans cluster à gérer.
- Analyse de journaux (CloudTrail, ELB, VPC Flow Logs).
- Requêtes fédérées sur d'autres sources par connecteurs (RDS, DynamoDB, etc.).
- Couche SQL d'un Medallion sur S3.

## Modèle de coût natif

- **Par requête** : facturation au volume de données analysées, ou
- **Capacité provisionnée** (DPU) pour des charges prévisibles.
- Stockage S3 et catalogue Glue facturés à part.

**Prix** : consulter la grille AWS à la date d'usage. Aucun chiffre repris ici.

**Optimisations de coût** : Parquet/ORC, partitionnement, compression, `LIMIT` et colonnes ciblées (jamais `SELECT *`), groupes de travail avec limite de données par requête.

## Intégration multiplateformes

- **Glue Data Catalog, S3, Lake Formation** : natif.
- **Power BI, Tableau, QuickSight** : JDBC/ODBC.
- **Redshift Spectrum** : lit les mêmes tables du catalogue.
- **Databricks, Snowflake** : échanges par S3 et Iceberg.

## Pièges

- **Coût imprévisible** sans limite de scan par groupe de travail.
- **Petits fichiers et absence de partitionnement** : lenteur et coût.
- **Pas de latence de base de données** : adapté à l'analytique, pas aux requêtes applicatives à la milliseconde ni aux fortes concurrences.
- **Gouvernance fine** (ligne/colonne) : passe par Lake Formation, à configurer.

## Renvois

- Calculateur de coût : non couvert par `scripts/cout_plateformes.py`.
- Patrons associés : Medallion (lecture des couches), CQRS (modèle de lecture).
- Voir aussi : `aws-glue.md`, `aws-redshift.md`.
