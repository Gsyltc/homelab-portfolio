# Patron — Event Sourcing

## Définition

Le patron **Event Sourcing** stocke l'état d'une entité sous forme d'une séquence d'événements immuables (append-only log), plutôt que sous forme de lignes modifiées in-place. L'état courant est reconstruit en rejouant les événements (replay). Chaque événement représente un fait métier (« commande créée », « paiement effectué », « adresse changée »).

**Principe** : au lieu de `UPDATE orders SET status = 'shipped'`, on ajoute un événement `OrderShipped { order_id, timestamp }`. L'état courant est une projection des événements ; les événements sont la source de vérité.

## Quand utiliser

- When you need a complete audit trail of all changes (compliance, finance).
- When you need to replay history for debugging or business intelligence.
- When building event-driven architectures with complex domain logic.
- When you need temporal queries (« what was the state on date X ? »).

## Quand ne pas utiliser

- If you only need current state and do not care about history.
- If storage costs are critical (event logs grow indefinitely).
- If the team is not familiar with event-driven design (steep learning curve).

## Implémentation par plateforme

### Azure
- **Event sourcing** : Event Hubs ou Service Bus comme log d'événements ; Azure Synapse ou Cosmos DB pour les projections.
- **Outils** : Axon Framework, EventStoreDB, ou implementation custom avec Azure Functions.

### AWS
- **Event sourcing** : Kinesis Data Streams ou SQS FIFO comme log ; DynamoDB ou Redshift pour les projections.
- **Outils** : Amazon EventBridge, Kinesis Data Analytics, ou implementation custom avec AWS Lambda.

### Databricks
- **Event sourcing** : Delta Lake tables avec append-only mode ; Spark structured streaming pour rejouer les événements.
- **Outils** : Delta Lake time travel (versioning), Databricks Workflows pour orchestrer le replay.

### Snowflake
- **Event sourcing** : table Snowflake append-only + Streams pour capturer les nouveaux événements ; Tasks pour reconstruire les projections.
- **Outils** : Snowflake Time Travel (conserve les versions des données pendant la période configurée).

## Pièges

- **Croissance du log** : les événements s'accumulent indéfiniment ; mettre en place une stratégie d'archivage ou de compression.
- **Replay coûteux** : rejouer des millions d'événements peut être lent ; utiliser des snapshots périodiques pour accélérer le replay.
- **Cohérence eventual** : les projections sont eventually consistent ; si la cohérence forte est requise, utiliser des transactions distribuées (saga pattern).

## Renvois

- Plateformes associées : toutes (Azure, AWS, Databricks, Snowflake).
- Patrons liés : CDC (alternative plus légère à Event sourcing), Outbox/Inbox (Event sourcing comme source d'événements).
