# Plateforme — Talend

## Positionnement

Talend est une plateforme d'intégration et de qualité de données (ETL/ELT, API, qualité, catalogue), aujourd'hui éditée par Qlik. Conception graphique de jobs qui génèrent du code Java ou Spark, avec des connecteurs vers la plupart des bases, applications SaaS et plateformes cloud. L'offre open source Talend Open Studio a été retirée par l'éditeur ; vérifier l'offre commerciale en vigueur (Talend Cloud, Qlik Talend) à la date d'usage.

**Cas d'usage typiques** :
- Intégration batch entre systèmes hétérogènes (ERP, bases, fichiers, SaaS).
- Qualité de données (profilage, dédoublonnage, standardisation).
- Chargement de Snowflake, Redshift, Synapse, Databricks.

## Modèle de coût natif

Abonnement par édition et par nombre d'utilisateurs ou de capacité (variable selon le contrat). Le calcul d'exécution s'ajoute (moteurs distants, cloud ou sur site).

**Prix** : sur devis ; aucun chiffre repris ici.

**Optimisations de coût** : réutiliser les composants, exécuter en pushdown (ELT) vers l'entrepôt cible plutôt que sur un moteur Talend, mutualiser les moteurs d'exécution.

## Intégration multiplateformes

- **Snowflake, Redshift, Synapse, BigQuery, Databricks** : composants de chargement et pushdown.
- **SAP, Oracle, SQL Server, Salesforce** : connecteurs.
- **Kafka** : ingestion et publication.
- **Spark** : jobs Big Data générés.

## Pièges

- **Verrouillage éditeur** : jobs au format propriétaire, migration coûteuse.
- **Évolution de l'offre** (rachat par Qlik, retrait de l'édition gratuite) : vérifier le contrat et la feuille de route.
- **Gouvernance du code généré** : versionner le projet Talend, pas seulement le code produit.
- **Alternatives** : services natifs (Glue, Data Factory), dbt pour l'ELT en SQL, Airbyte/Fivetran pour l'ingestion.

## Renvois

- Calculateur de coût : non couvert par `scripts/cout_plateformes.py`.
- Patrons associés : Medallion (transformations entre couches), CDC (composants CDC selon l'édition).
- Voir aussi : `aws-glue.md`, `apache-spark.md`.
