# Patron — Outbox / Inbox Pattern

## Définition

Le patron **Outbox** (et son complément **Inbox**) garantit la livraison fiable de messages entre services dans une architecture orientée événements. Il résout le problème de la double écriture : écrire dans la base de données ET publier un message de manière atomique.

**Principe Outbox** : au lieu de publier directement un message après une transaction base de données, on écrit le message dans une table « outbox » **dans la même transaction**. Un processus asynchrone (poller ou CDC) lit cette table et publie les messages vers le bus d'événements.

**Principe Inbox** : côté consommateur, on écrit le message reçu dans une table « inbox » **dans la même transaction** que la mise à jour métier. Cela garantit l'idempotence : si le message est reçu deux fois, la contrainte d'unicité sur la table inbox empêche le double traitement.

## Quand utiliser

- **Outbox** : quand un service doit écrire dans sa base de données ET publier un événement de manière atomique (pas de perte ni de doublon).
- **Inbox** : quand un consommateur doit traiter des événements de manière idempotente (pas de double traitement en cas de relecture).

## Quand ne pas utiliser

- Si la cohérence eventual est acceptable et que les doublons sont gérés par ailleurs (ex. idempotence métier native).
- Si le volume de messages est très faible et que la perte occasionnelle est tolérée.

## Implémentation par plateforme

### Azure
- **Outbox** : table SQL Azure ou Cosmos DB + poller (Azure Functions ou Logic Apps) qui publie vers Event Hubs ou Service Bus.
- **Inbox** : table SQL Azure avec contrainte d'unicité sur l'ID du message ; Service Bus avec sessions pour garantir l'ordre.

### AWS
- **Outbox** : table DynamoDB ou RDS + poller (AWS Lambda déclenché par SQS ou EventBridge) qui publie vers SNS ou Kinesis.
- **Inbox** : table DynamoDB avec clé primaire composite (message_id + consumer_id) ; SQS FIFO pour garantir l'ordre.

### Databricks
- **Outbox** : table Delta Lake + streaming structuré (Databricks Auto Loader ou Spark structured streaming) qui publie vers Kafka ou Event Hubs.
- **Inbox** : table Delta Lake avec contrainte d'unicité ; Databricks Workflows pour orchestrer le traitement idempotent.

### Snowflake
- **Outbox** : table Snowflake + tasks (Snowflake Tasks) qui publie vers Snowpipe ou external destination.
- **Inbox** : table Snowflake avec contrainte d'unicité ; Streams pour capturer les modifications de manière incrémentale.

## Pièges

- **Polling coûteux** : un poller trop fréquent peut générer une charge inutile sur la base de données ; utiliser CDC si disponible (log-based capture).
- **Ordre des messages** : Outbox/Inbox garantit la livraison mais pas nécessairement l'ordre ; utiliser des clés de partitionnement ou des queues FIFO si l'ordre est critique.
- **Croissance des tables** : les tables outbox/inbox doivent être purgées régulièrement (TTL, archivage) pour éviter une croissance illimitée.

## Renvois

- Plateformes associées : toutes (Azure, AWS, Databricks, Snowflake).
- Patrons liés : CDC (pour capturer les modifications de la table outbox), Event sourcing (alternative complète à Outbox/Inbox).
