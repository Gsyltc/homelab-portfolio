# Plateforme — Amazon Redshift

## Positionnement

Redshift est l'entrepôt de données colonne MPP d'AWS, en clusters provisionnés ou en version **Serverless**. Il interroge aussi S3 (Redshift Spectrum), consomme directement des flux (Kinesis, MSK) et propose l'intégration « zero-ETL » depuis Aurora, RDS et DynamoDB (vérifier les moteurs et régions pris en charge).

**Cas d'usage typiques** :
- Entrepôt BI et reporting sur des volumes de To à Po.
- Analytique sur données opérationnelles AWS répliquées sans pipeline (zero-ETL).
- Partage de données entre comptes et clusters.

## Modèle de coût natif

- **Provisionné** : nœuds facturés à l'heure (instances à la demande ou réservées), stockage géré séparé selon le type de nœud.
- **Serverless** : unités de calcul (RPU) facturées à la seconde d'activité.
- Spectrum : volume de données S3 analysées.

**Prix** : consulter la grille AWS à la date d'usage. Aucun chiffre repris ici.

**Optimisations de coût** : instances réservées pour la charge stable, serverless pour la charge variable, pause des clusters de test, clés de tri et de distribution adaptées, vues matérialisées.

## Intégration multiplateformes

- **S3, Glue, Athena, Lake Formation** : natif.
- **Aurora, RDS, DynamoDB** : zero-ETL ou DMS.
- **Power BI, Tableau** : JDBC/ODBC.
- **Snowflake, Databricks** : échanges par S3 ; connecteurs Spark.
- **Denodo** : fédération JDBC.

## Pièges

- **Distribution et tri** mal choisis : déplacements de données et requêtes lentes ; maintenance (vacuum, analyze) en partie automatique mais à surveiller.
- **Concurrence élevée** : dimensionner ou activer la mise à l'échelle de concurrence.
- **Zero-ETL** : limites de DDL et de types sur certaines sources ; tester avant de s'y engager.
- **Couplage calcul/stockage** selon le type de nœud.

## Renvois

- Calculateur de coût : non couvert par `scripts/cout_plateformes.py`.
- Patrons associés : Medallion, CDC (cible), CQRS (modèle de lecture analytique), Lambda/Kappa (ingestion de flux).
- Voir aussi : `aws-athena.md`, `aws-rds-aurora.md`, `snowflake.md` (alternative).
