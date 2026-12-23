# Event Sourcing

> Patron d'architecture cloud documenté dans le [catalogue des patrons de l'Azure Architecture Center](https://learn.microsoft.com/en-us/azure/architecture/patterns/event-sourcing), vu sous l'angle des données et des plateformes. Les patrons sont agnostiques à la technologie : applicables sur Azure, AWS, sur site et en hybride.

## Objectif du patron

Le patron **Event Sourcing** stocke l'état d'une entité sous forme d'une séquence d'événements immuables (append-only log), plutôt que sous forme de lignes modifiées in-place. L'état courant est reconstruit en rejouant les événements (replay). Chaque événement représente un fait métier (« commande créée », « paiement effectué », « adresse changée »).

**Principe** : au lieu de `UPDATE orders SET status = 'shipped'`, on ajoute un événement `OrderShipped { order_id, timestamp }`. L'état courant est une projection des événements ; les événements sont la source de vérité.

## Quand l'envisager

- Quand il faut une piste d'audit complète de tous les changements (conformité, finance).
- Quand il faut rejouer l'historique (débogage, analytique).
- Quand on construit une architecture événementielle à logique métier complexe.
- Quand il faut des requêtes temporelles (« quel était l'état à la date X ? »).
- **Event sourcing + CQRS** : combinaison la plus courante. Le journal d'événements est le modèle d'écriture ; les projections sont les modèles de lecture.
- **Event sourcing + Outbox** : seulement si un état courant doit aussi être publié de façon atomique.
- **Event sourcing + Medallion** : le journal d'événements tient lieu de bronze ; les projections se matérialisent en silver et gold.
- **Event sourcing + CDC** : le CDC peut exporter le journal vers la plateforme analytique sans alourdir le service producteur.

## Quand ne PAS l'envisager

- Si seul l'état courant compte et que l'historique n'a pas d'intérêt.
- Si le coût de stockage est critique (le journal d'événements croît sans limite).
- Si l'équipe ne connaît pas la conception événementielle (courbe d'apprentissage raide).

## Prérequis

### Logiciel

- Journal d'événements immuable (append-only) et mécanisme de rejeu.
- Projections pour reconstruire l'état courant, snapshots périodiques et compaction.
- Gestion des versions de schéma des événements.

### Infrastructure

- **Azure** (Event sourcing) : Event Hubs ou Service Bus comme log d'événements ; Azure Synapse ou Cosmos DB pour les projections.
- **Azure** (Outils) : Axon Framework, EventStoreDB, ou implementation custom avec Azure Functions.
- **AWS** (Event sourcing) : Kinesis Data Streams ou SQS FIFO comme log ; DynamoDB ou Redshift pour les projections.
- **AWS** (Outils) : Amazon EventBridge, Kinesis Data Analytics, ou implementation custom avec AWS Lambda.
- **Databricks** (Event sourcing) : Delta Lake tables avec append-only mode ; Spark structured streaming pour rejouer les événements.
- **Databricks** (Outils) : Delta Lake time travel (versioning), Databricks Workflows pour orchestrer le replay.
- **Snowflake** (Event sourcing) : table Snowflake append-only + Streams pour capturer les nouveaux événements ; Tasks pour reconstruire les projections.
- **Snowflake** (Outils) : Snowflake Time Travel (conserve les versions des données pendant la période configurée).
- **Amazon RDS / Aurora** (Event sourcing) : Journal en table append-only ; convient à une échelle modeste, pas un event store dédié.
- **Amazon DynamoDB** (Event sourcing) : Journal par clé (partition = agrégat) ; Streams pour projeter ; rétention du flux 24 h.
- **Azure Cosmos DB** (Event sourcing) : Journal par agrégat ; change feed pour les projections.
- **Apache Spark** (Event sourcing) : Rejeu des événements et reconstruction des projections.
- **Azure Data Lake Storage Gen2** (Event sourcing) : Archive durable du journal (Parquet/Delta) pour le rejeu à long terme.
- **Neo4j / bases graphe** (Event sourcing) : Projection des événements en graphe (modèle de lecture).
- Plateformes : le journal vit dans un bus ou une base applicative (Event Hubs, Kafka, Kinesis) ; Fabric, Snowflake et Databricks hébergent les projections analytiques.
- Détail par plateforme (complexité, effort, coût) : `references/mapping-patrons-plateformes.md`.

## Avantages et inconvénients

| Avantages | Inconvénients |
|-----------|---------------|
| Piste d'audit complète et requêtes temporelles. | Croissance continue du journal : archivage nécessaire. |
| Rejeu de l'historique (débogage, analytique). | Rejeu coûteux sans snapshots. |
| Projections multiples à partir d'un même journal ; source de vérité unique et rejouable. | Cohérence à terme des projections ; évolution des schémas d'événements (versioning). |

## Piliers couverts et objectifs réalisés

| Pilier (Well-Architected Framework) | Objectifs réalisés du pilier |
|-------------------------------------|-------------------------------|
| Fiabilité | Historique complet et reconstruction de l'état après incident. |
| Sécurité | Piste d'audit immuable. |
| Efficacité des performances | Écritures append-only efficaces et projections de lecture optimisées (avec CQRS). |

## Source

[Event Sourcing pattern – Azure Architecture Center](https://learn.microsoft.com/en-us/azure/architecture/patterns/event-sourcing)
