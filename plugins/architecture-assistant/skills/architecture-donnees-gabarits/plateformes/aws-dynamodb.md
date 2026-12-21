# Plateforme — Amazon DynamoDB

## Positionnement

DynamoDB est la base clé-valeur et document serverless d'AWS : latence à un chiffre en millisecondes, mise à l'échelle sans gestion de serveurs, tables globales multi-régions, transactions limitées, **DynamoDB Streams** (flux de changements) et export vers S3.

**Cas d'usage typiques** :
- Base opérationnelle à forte échelle (sessions, paniers, profils, IoT) avec accès par clé connu.
- Source d'événements pour CQRS, Event sourcing, Outbox.
- Table d'idempotence (Inbox) par écriture conditionnelle.

## Modèle de coût natif

- **À la demande** (par requête de lecture/écriture) ou **provisionné** (capacité en RCU/WCU, avec mise à l'échelle automatique).
- Stockage au Go-mois ; coût additionnel pour les tables globales, les flux, les sauvegardes et les exports.

**Prix** : consulter la grille AWS à la date d'usage. Aucun chiffre repris ici.

**Optimisations de coût** : choix du mode selon la prévisibilité de la charge, classe de table peu fréquente (Standard-IA) pour les données froides, TTL pour purger, index secondaires limités.

## Intégration multiplateformes

- **Streams** : Lambda, Kinesis Data Streams, EventBridge Pipes.
- **Export S3** puis Athena, Glue, Redshift ; **zero-ETL vers Redshift** (vérifier la disponibilité).
- **OpenSearch** : index de recherche alimenté depuis les flux.
- **Databricks, Spark** : lecture des exports.

## Pièges

- **Modèle d'accès à décider d'abord** : une requête non prévue par la clé ou un index implique un scan coûteux. Modélisation par accès, pas par entités (voir `references/bases-de-donnees.md`).
- **Partition chaude** : clé mal répartie, limitation de débit.
- **Taille d'élément limitée** (400 Ko) et rétention du flux de 24 heures : consommer sans retard.
- **Pas d'analytique ad hoc** : exporter vers un moteur analytique.

## Renvois

- Calculateur de coût : non couvert par `scripts/cout_plateformes.py`.
- Patrons associés : CDC (Streams), Outbox/Inbox (écritures conditionnelles, transactions), Event sourcing, CQRS.
- Voir aussi : `azure-cosmos-db.md` (équivalent Azure).
