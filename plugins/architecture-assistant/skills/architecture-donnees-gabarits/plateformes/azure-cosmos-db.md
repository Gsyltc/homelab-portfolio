# Plateforme — Azure Cosmos DB

## Positionnement

Cosmos DB est la base NoSQL distribuée mondialement d'Azure, avec plusieurs API : NoSQL (documents, API native), MongoDB, Cassandra, Gremlin (graphe), Table. Latence faible, cohérence réglable (de forte à à terme) et réplication multi-régions.

**Cas d'usage typiques** :
- Base opérationnelle d'applications à forte échelle et faible latence (profils, catalogues, sessions, IoT).
- Application multi-régions avec écritures locales.
- Source d'un flux de changements (change feed) pour CQRS, Event sourcing, Outbox.

## Modèle de coût natif

- **Débit provisionné** en unités de requête (RU/s), fixe ou à mise à l'échelle automatique, ou **serverless** (facturation par RU consommée, pour charges faibles ou intermittentes).
- Stockage au Go-mois, plus chaque région de réplication.

**Prix** : consulter la grille Azure à la date d'usage. Aucun chiffre repris ici.

**Optimisations de coût** : choisir une clé de partition qui répartit les RU, indexation limitée aux chemins interrogés, TTL pour purger, serverless pour le développement.

## Intégration multiplateformes

- **Change feed** : consommé par Azure Functions, Spark, Event Hubs, Synapse Link.
- **Synapse Link / Fabric Mirroring** : copie analytique sans consommer les RU transactionnelles (vérifier les API et régions prises en charge).
- **Databricks, Spark** : connecteur Cosmos DB.
- **Purview** : catalogage.

## Pièges

- **Clé de partition** mal choisie : partitions chaudes, limite de débit (erreurs 429), coût gonflé. Difficile à changer après coup.
- **RU imprévisibles** : requêtes inter-partitions et index par défaut sur tous les chemins.
- **Jointures et agrégations** limitées : modéliser pour les lectures (dénormalisation assumée). Voir `references/bases-de-donnees.md`.
- **Cohérence forte multi-régions** : latence d'écriture plus élevée.

## Renvois

- Calculateur de coût : non couvert par `scripts/cout_plateformes.py`.
- Patrons associés : CDC (change feed), CQRS (côté écriture), Event sourcing (journal), Outbox/Inbox.
- Voir aussi : `aws-dynamodb.md` (équivalent AWS), `references/bases-de-donnees.md`.
