# Plateforme — Debezium

## Positionnement

Debezium est une plateforme open source (Apache 2.0) de **capture de changements (CDC)** basée sur la lecture du journal de transactions des bases (PostgreSQL, MySQL, SQL Server, Oracle, MongoDB, Db2, etc.). Elle publie chaque insertion, modification et suppression sous forme d'événement. Elle s'exécute le plus souvent comme connecteurs Kafka Connect, ou en mode serveur autonome (Debezium Server) vers Kinesis, Pub/Sub, Event Hubs, etc.

**Cas d'usage typiques** :
- Répliquer une base transactionnelle vers un lac ou un entrepôt quasi en temps réel.
- Implémenter le patron Outbox (lecture de la table outbox et publication).
- Alimenter des index de recherche, caches et modèles de lecture CQRS.

## Modèle de coût natif

Logiciel gratuit ; le coût est celui de l'infrastructure (Kafka ou autre bus, Kafka Connect, supervision) et de l'exploitation. Des offres gérées ou sous contrat de support existent (Red Hat, Confluent, services cloud).

**Prix** : sans licence ; coût d'infrastructure à chiffrer selon le déploiement.

**Optimisations de coût** : Debezium Server sans Kafka si un seul consommateur suffit, filtres de tables et de colonnes, instantané (snapshot) limité aux tables nécessaires.

## Intégration multiplateformes

- **Sources** : RDS/Aurora, Azure SQL, Cosmos DB (API MongoDB), bases sur site.
- **Cibles** (via Kafka) : Snowflake (Snowpipe Streaming/connecteur), Databricks (Auto Loader, Structured Streaming), Fabric (Eventstream), Redshift, OpenSearch/Elasticsearch, Neo4j.
- **Bus** : Kafka, Event Hubs (API Kafka), Kinesis (Debezium Server).

## Pièges

- **Journal de transactions** : un connecteur arrêté ou lent retient les journaux et peut saturer le disque de la source (slot de réplication PostgreSQL).
- **Instantané initial** volumineux sur les grosses tables ; verrous selon le moteur.
- **Évolution de schéma** : propager les changements au registre de schémas et aux consommateurs.
- **Ordre et doublons** : livraison au moins une fois ; les consommateurs doivent être idempotents (voir `patrons/outbox-inbox.md`).
- **Suppressions** : événements de suppression et tombstones à traiter côté cible.

## Renvois

- Calculateur de coût : non couvert par `scripts/cout_plateformes.py` (pas de licence).
- Patrons associés : CDC (cœur), Outbox/Inbox (publication de l'outbox), CQRS (propagation vers le modèle de lecture), Event sourcing (journal dérivé).
- Voir aussi : `patrons/cdc.md`, `aws-rds-aurora.md`.
