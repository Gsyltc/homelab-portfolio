# Patron — Medallion (bronze / silver / gold)

## Définition

Le patron **Medallion** (ou **Lakehouse architecture**) organise les données en trois couches : **bronze** (raw, append-only), **silver** (nettoyé, dédupliqué, enrichi), **gold** (agrégé, métier, prêt pour BI). Chaque couche ajoute de la qualité et de la structure ; les transformations sont traçables et rejouables.

**Principe bronze** : données brutes telles que reçues de la source (append-only, pas de transformation). **Principe silver** : données nettoyées, dédupliquées, enrichies (jointures, normalisation). **Principe gold** : données agrégées, métier, optimisées pour les requêtes BI (schéma en étoile, flocon).

## Quand utiliser

- Quand on construit un lakehouse avec une séparation claire des responsabilités.
- Quand il faut une traçabilité de la donnée brute à la donnée prête pour le métier.
- Quand il faut rejouer les transformations (débogage, conformité).

## Quand ne pas utiliser

- Si un simple pipeline ETL sans couches suffit.
- Si le coût de stockage est critique (trois couches multiplient le stockage).

## Implémentation par plateforme

### Azure
- **Medallion** : Azure Data Lake Storage Gen2 (bronze/silver/gold folders) + Azure Synapse ou Databricks pour les transformations.
- **Outils** : Azure Data Factory pipelines, Synapse notebooks.

### AWS
- **Medallion** : S3 buckets (bronze/silver/gold prefixes) + Amazon Redshift ou EMR pour les transformations.
- **Outils** : AWS Glue ETL, Amazon Athena pour les requêtes ad-hoc.

### Databricks
- **Medallion** : Delta Lake tables (bronze/silver/gold schemas) + Spark structured streaming pour les transformations incrémentales.
- **Outils** : Databricks Workflows, Delta Lake time travel (versioning par couche).

### Snowflake
- **Medallion** : schemas Snowflake (bronze/silver/gold) + Streams et Tasks pour les transformations incrémentales.
- **Outils** : Snowflake Tasks, vues matérialisées pour le gold layer.

## Pièges

- **Croissance du stockage** : trois couches multiplient le stockage ; mettre en place une stratégie de rétention par couche (ex. bronze conservé 90 jours, silver 1 an, gold illimité).
- **Latence des transformations** : chaque couche ajoute une latence ; si la latence bout-en-bout est critique, réduire le nombre de couches ou utiliser du streaming temps réel.
- **Cohérence entre couches** : si une transformation échoue, les couches en aval peuvent devenir incohérentes ; mettre en place des contrôles de qualité à chaque couche.

## Intégrations possibles

- **Medallion + CDC** : le CDC alimente bronze en continu ; silver applique les changements.
- **Medallion + Lambda/Kappa** : bronze reçoit le flux streaming ; silver et gold sont rafraîchis en incrémental, ce qui évite deux chemins de code.
- **Medallion + Guardium** : classification et audit d'accès par couche (les données sensibles masquées dès silver).
- **Medallion + Denodo** : gold exposé en vues virtuelles aux consommateurs, sans copie supplémentaire.
- **Plateformes** : natif sur Databricks (Delta, Lakeflow), Fabric (OneLake, lakehouse) et Snowflake (schémas, Dynamic Tables). Partiel sur SAP (couches Datasphere ou BW).

## Renvois

- Plateformes associées : toutes (Azure, AWS, Databricks, Snowflake).
- Patrons liés : CDC (pour alimenter le bronze layer), Outbox/Inbox (pour propager les transformations entre couches).
