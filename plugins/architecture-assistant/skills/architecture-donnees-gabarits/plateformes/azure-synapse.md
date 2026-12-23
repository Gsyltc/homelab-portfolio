# Plateforme — Azure Synapse Analytics

## Positionnement

Synapse Analytics regroupe un entrepôt MPP (pools SQL dédiés), un moteur SQL à la demande sur le lac (pool serverless), des pools Apache Spark et des pipelines d'intégration. Microsoft positionne Microsoft Fabric comme évolution de cette offre : pour un nouveau projet Azure, comparer d'abord avec `microsoft-fabric.md` ; Synapse reste pertinent pour un existant ou une contrainte de déploiement.

**Cas d'usage typiques** :
- Entrepôt MPP sur Azure (pool SQL dédié).
- Requêtes SQL ad hoc sur fichiers du lac sans charger (pool serverless).
- Transformations Spark et pipelines dans un même espace de travail.

## Modèle de coût natif

- **Pool SQL dédié** : capacité facturée à l'heure (DWU), suspendable.
- **Pool serverless** : facturé au volume de données lues par requête.
- **Pools Spark** : facturés à la durée d'utilisation des nœuds.
- **Pipelines** : activités et heures d'intégration.
- Stockage ADLS facturé à part.

**Prix** : consulter la grille Azure à la date d'usage. Aucun chiffre repris ici.

**Optimisations de coût** : suspendre les pools dédiés hors usage, partitionner et utiliser Parquet pour réduire les lectures serverless, arrêt automatique des pools Spark.

## Intégration multiplateformes

- **ADLS Gen2** : stockage natif.
- **Power BI** : connecteur natif, DirectQuery ou import.
- **Microsoft Purview** : catalogage et lignage.
- **Fabric** : chemin de migration documenté par Microsoft ; à valider selon la version.
- **Snowflake, Databricks** : échanges par fichiers Parquet/Delta sur ADLS ou JDBC/ODBC.

## Pièges

- **Cycle de vie du produit** : vérifier l'état de support et la feuille de route avant un nouveau projet.
- **Pool dédié oublié en marche** : facturation continue.
- **Serverless** : un `SELECT *` sur de gros fichiers non partitionnés coûte cher.
- **Distribution des tables** (hash, round-robin, répliquée) mal choisie : déplacements de données et lenteur.

## Renvois

- Calculateur de coût : non couvert par `scripts/cout_plateformes.py` ; comparer avec Fabric via le calculateur existant.
- Patrons associés : Medallion, CDC (cible), Lambda/Kappa (via Spark).
- Voir aussi : `azure-data-lake-storage.md`, `power-bi.md`, `apache-spark.md`.
