# Outbox / Inbox

> Patron d'intégration documenté par SoftwareMill dans « Microservices 101: Transactional Outbox and Inbox » (https://softwaremill.com/microservices-101/). Patron **complémentaire au catalogue des patrons de l'Azure Architecture Center, hors Well-Architected Framework**. Agnostique à la technologie : applicable sur Azure, AWS, sur site et en hybride.

## Objectif du patron

Le patron **Outbox** (et son complément **Inbox**) garantit la livraison fiable de messages entre services dans une architecture orientée événements. Il résout le problème de la double écriture : écrire dans la base de données ET publier un message de manière atomique.

**Principe Outbox** : au lieu de publier directement un message après une transaction base de données, on écrit le message dans une table « outbox » **dans la même transaction**. Un processus asynchrone (poller ou CDC) lit cette table et publie les messages vers le bus d'événements.

**Principe Inbox** : côté consommateur, on écrit le message reçu dans une table « inbox » **dans la même transaction** que la mise à jour métier. Cela garantit l'idempotence : si le message est reçu deux fois, la contrainte d'unicité sur la table inbox empêche le double traitement.

## Quand l'envisager

- **Outbox** : quand un service doit écrire dans sa base de données ET publier un événement de manière atomique (pas de perte ni de doublon).
- **Inbox** : quand un consommateur doit traiter des événements de manière idempotente (pas de double traitement en cas de relecture).
- Quand le traitement déclenché est long, coûteux ou de durée imprévisible (timeouts de redélivrance) : éviter les traitements concurrents.
- Pour restaurer l'ordre des messages avec des identifiants monotones.
- Pour supprimer le couplage temporel : l'émetteur n'a pas besoin que le broker soit disponible au moment de la transaction.
- **Outbox + CDC** : le CDC lit la table outbox dans le journal de transactions et remplace le poller (moins de charge, latence plus faible).
- **Outbox/Inbox + CQRS** : l'événement publié par l'outbox alimente la projection du modèle de lecture ; l'inbox rend la projection idempotente.
- **Outbox + Event sourcing** : le journal d'événements tient lieu d'outbox ; garder une table outbox seulement si l'état courant reste la source de vérité.
- **Outbox + Medallion** : les événements publiés atterrissent en bronze (append-only), puis suivent les couches silver et gold.

## Quand ne PAS l'envisager

- Si la cohérence à terme est acceptable et que les doublons sont gérés par ailleurs (ex. idempotence métier native).
- Si le volume de messages est très faible et que la perte occasionnelle est tolérée.
- Inbox : si le traitement est court et de durée prévisible (acquitter après traitement suffit), ou naturellement idempotent.
- Si la charge supplémentaire sur la base ou la latence ajoutée est inacceptable.

## Prérequis

### Logiciel

- Table « outbox » (et « inbox ») dans la même base que les données métier, écrite dans la même transaction.
- Processus de publication (poller ou CDC) et contrainte d'unicité sur l'identifiant de message côté consommateur.
- Purge ou archivage des tables (TTL).
- Abstraction d'enregistrement des messages (masquer le stockage en outbox au reste du code) et gestion des retries (message marqué envoyé après accusé de réception).
- Option avancée : lecture du journal de la base (CDC, par exemple Debezium) au lieu du polling.
- Inbox : persister le message et envoyer l'ACK **avant** le traitement ; un worker traite, puis marque le traitement terminé ; rejet des doublons et gestion des redélivrances.

### Infrastructure

- **Azure** (Outbox) : table SQL Azure ou Cosmos DB + poller (Azure Functions ou Logic Apps) qui publie vers Event Hubs ou Service Bus.
- **Azure** (Inbox) : table SQL Azure avec contrainte d'unicité sur l'ID du message ; Service Bus avec sessions pour garantir l'ordre.
- **AWS** (Outbox) : table DynamoDB ou RDS + poller (AWS Lambda déclenché par SQS ou EventBridge) qui publie vers SNS ou Kinesis.
- **AWS** (Inbox) : table DynamoDB avec clé primaire composite (message_id + consumer_id) ; SQS FIFO pour garantir l'ordre.
- **Databricks** (Outbox) : table Delta Lake + streaming structuré (Databricks Auto Loader ou Spark structured streaming) qui publie vers Kafka ou Event Hubs.
- **Databricks** (Inbox) : table Delta Lake avec contrainte d'unicité ; Databricks Workflows pour orchestrer le traitement idempotent.
- **Snowflake** (Outbox) : table Snowflake + tasks (Snowflake Tasks) qui publie vers Snowpipe ou external destination.
- **Snowflake** (Inbox) : table Snowflake avec contrainte d'unicité ; Streams pour capturer les modifications de manière incrémentale.
- **Amazon RDS / Aurora** (Outbox/Inbox) : Table outbox et table inbox écrites dans la même transaction que l'écriture métier ; publication par Debezium ou DMS, Inbox par clé d'idempotence.
- **Amazon DynamoDB** (Outbox/Inbox) : Écritures conditionnelles et transactions pour l'outbox ; Streams pour publier ; Inbox par clé d'idempotence.
- **Azure Cosmos DB** (Outbox/Inbox) : Document outbox écrit dans la même partition que l'entité ; change feed pour publier ; transactions limitées à une partition.
- **Debezium** (Outbox/Inbox) : Routeur d'outbox : lit la table outbox et publie vers Kafka ; Kafka Connect et supervision à exploiter.
- **Apache Spark** (Outbox/Inbox) : Inbox : `MERGE` idempotent sur l'identifiant du message dans un job Structured Streaming.
- Plateformes : source transactionnelle hors plateforme analytique (voir `references/mapping-patrons-plateformes.md`) ; Fabric, Snowflake et Databricks sont les cibles ou consommateurs. Fédération Denodo possible en lecture seule.
- Verrouillage des lignes pour le parallélisme (par exemple `SELECT ... FOR UPDATE SKIP LOCKED`) afin d'éviter qu'un message soit publié ou traité deux fois par des workers concurrents.
- Capacité de polling à haute fréquence (souvent < 1 s) et nettoyage de la table.
- Détail par plateforme (complexité, effort, coût) : `references/mapping-patrons-plateformes.md`.

## Avantages et inconvénients

| Avantages | Inconvénients |
|-----------|---------------|
| Aucune perte de message en cas de panne (au moins une fois). | Charge de polling sur la base (ou CDC à exploiter). |
| Idempotence côté consommateur par la table inbox. | Ordre des messages non garanti sans clé de partitionnement ou file FIFO. |
| Publication atomique avec la transaction métier. | Croissance des tables à gérer (nettoyage nécessaire). |
| Débit élevé par le parallélisme (workers, lots). | Ne supprime pas les doublons : la déduplication reste côté récepteur. |
| Traitement à rythme maîtrisé (Inbox). | Code standard (table, worker, verrouillage) et latence entre réception et traitement. |

## Piliers couverts et objectifs réalisés

| Pilier (Well-Architected Framework) | Objectifs réalisés du pilier |
|-------------------------------------|-------------------------------|
| Fiabilité | Livraison garantie des messages (au moins une fois), déduplication, reprise après panne, élimination du couplage temporel, ordre restauré. |
| Efficacité des performances | Parallélisation de la publication et du traitement sans traitement multiple d'un même message. |

## Source

[Microservices 101: Transactional Outbox and Inbox – SoftwareMill](https://softwaremill.com/microservices-101/)

Ouvrage de référence : *Microservices Patterns* de Chris Richardson (transactional outbox).
