# Patron — Event Sourcing

## Définition

Le patron **Event Sourcing** stocke l'état d'une entité sous forme d'une séquence d'événements immuables (append-only log), plutôt que sous forme de lignes modifiées in-place. L'état courant est reconstruit en rejouant les événements (replay). Chaque événement représente un fait métier (« commande créée », « paiement effectué », « adresse changée »).

**Principe** : au lieu de `UPDATE orders SET status = 'shipped'`, on ajoute un événement `OrderShipped { order_id, timestamp }`. L'état courant est une projection des événements ; les événements sont la source de vérité.

## Quand utiliser

- Quand il faut une piste d'audit complète de tous les changements (conformité, finance).
- Quand il faut rejouer l'historique (débogage, analytique).
- Quand on construit une architecture événementielle à logique métier complexe.
- Quand il faut des requêtes temporelles (« quel était l'état à la date X ? »).

## Quand ne pas utiliser

- Si seul l'état courant compte et que l'historique n'a pas d'intérêt.
- Si le coût de stockage est critique (le journal d'événements croît sans limite).
- Si l'équipe ne connaît pas la conception événementielle (courbe d'apprentissage raide).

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
- **Cohérence à terme** : les projections sont cohérentes à terme ; si la cohérence forte est requise, utiliser des transactions distribuées (saga pattern).

## Intégrations possibles

- **Event sourcing + CQRS** : combinaison la plus courante. Le journal d'événements est le modèle d'écriture ; les projections sont les modèles de lecture.
- **Event sourcing + Outbox** : seulement si un état courant doit aussi être publié de façon atomique.
- **Event sourcing + Medallion** : le journal d'événements tient lieu de bronze ; les projections se matérialisent en silver et gold.
- **Event sourcing + CDC** : le CDC peut exporter le journal vers la plateforme analytique sans alourdir le service producteur.
- **Plateformes** : le journal vit dans un bus ou une base applicative (Event Hubs, Kafka, Kinesis) ; Fabric, Snowflake et Databricks hébergent les projections analytiques.

## Renvois

- Plateformes associées : toutes (Azure, AWS, Databricks, Snowflake).
- Patrons liés : CDC (alternative plus légère à Event sourcing), Outbox/Inbox (Event sourcing comme source d'événements).
