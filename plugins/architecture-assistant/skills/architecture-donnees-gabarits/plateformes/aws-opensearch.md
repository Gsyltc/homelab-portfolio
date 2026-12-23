# Plateforme — Amazon OpenSearch Service

## Positionnement

OpenSearch Service est le moteur de recherche et d'analytique de journaux géré d'AWS (fork Apache 2.0 d'Elasticsearch 7.10, avec OpenSearch Dashboards). Recherche plein texte, agrégations, recherche vectorielle (k-NN) et observabilité. Disponible en domaines provisionnés ou en **Serverless**.

**Cas d'usage typiques** :
- Recherche plein texte applicative.
- Journaux, métriques et traces (observabilité, SIEM).
- Recherche vectorielle et hybride (RAG).

## Modèle de coût natif

- **Domaines** : instances à l'heure (données, maîtres dédiés, UltraWarm/stockage froid), stockage EBS.
- **Serverless** : OCU (calcul) et stockage.

**Prix** : consulter la grille AWS à la date d'usage. Aucun chiffre repris ici.

**Optimisations de coût** : niveaux chaud/UltraWarm/froid, politiques de cycle de vie des index (ISM), nombre de fragments raisonnable, instances réservées.

## Intégration multiplateformes

- **Kinesis Firehose, MSK, CloudWatch, Logstash/Fluent Bit** : ingestion.
- **DynamoDB, Aurora** : intégrations d'ingestion pour la recherche.
- **Glue** : chargement par jobs ETL.
- **Spark, Databricks** : connecteurs OpenSearch.

## Pièges

- **Pas une base de référence** : index dérivé, à reconstruire depuis une source de vérité (voir `elasticsearch.md`).
- **Fragments** trop nombreux ou trop gros : performance et coût.
- **Dérive de compatibilité** avec Elasticsearch récent : clients et fonctions divergent ; vérifier la version.
- **Domaine sous-dimensionné** : risque de perte de disponibilité sur pic d'ingestion.

## Renvois

- Calculateur de coût : non couvert par `scripts/cout_plateformes.py`.
- Patrons associés : CQRS (modèle de lecture de recherche), CDC (alimentation de l'index).
- Voir aussi : `elasticsearch.md`, `references/bases-de-donnees.md`.
