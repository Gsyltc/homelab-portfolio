# Plateforme — Elasticsearch

## Positionnement

Elasticsearch (Elastic) est un moteur de recherche et d'analytique distribué basé sur Lucene : recherche plein texte, agrégations, journaux et observabilité (pile Elastic : Kibana, Beats, Logstash), sécurité (SIEM) et recherche vectorielle. Déploiement auto-géré ou service Elastic Cloud (Azure, AWS, GCP).

**Licence** : depuis 2021, la licence a changé (SSPL/Elastic License) puis Elastic a ajouté AGPL en 2024 ; **OpenSearch** (voir `aws-opensearch.md`) est le fork Apache 2.0. Vérifier la licence applicable avant adoption.

**Cas d'usage typiques** :
- Recherche applicative (catalogues, documents, sites).
- Journaux, métriques, traces et SIEM.
- Recherche vectorielle et hybride.

## Modèle de coût natif

- **Auto-géré** : fonctions de base gratuites ; fonctions avancées (sécurité fine, ML, niveaux de stockage) sous abonnement Elastic.
- **Elastic Cloud** : abonnement selon la capacité (calcul, stockage, niveaux chaud/tiède/froid/gelé) et la région, ou offre serverless.

**Prix** : consulter Elastic à la date d'usage. Aucun chiffre repris ici.

**Optimisations de coût** : gestion du cycle de vie des index (ILM), niveaux de stockage, instantanés consultables, nombre de fragments raisonnable.

## Intégration multiplateformes

- **Ingestion** : Logstash, Beats/Elastic Agent, Kafka Connect, Debezium → Kafka → Elasticsearch.
- **Spark, Databricks** : connecteur Elasticsearch-Hadoop.
- **Bases sources** : alimentation depuis RDS/Aurora, Cosmos DB, DynamoDB par CDC ou flux.
- **Visualisation** : Kibana, Grafana.

## Pièges

- **Pas une source de vérité** : l'index est dérivé et doit pouvoir être reconstruit (cohérence à terme, pas de transactions multi-documents).
- **Mapping** : champs mal typés non modifiables sans réindexation ; éviter l'explosion de champs dynamiques.
- **Fragments** trop nombreux ou trop gros ; surcharge mémoire (tas JVM).
- **Sécurité** : instances exposées sans authentification ; activer le chiffrement et les droits par index.
- **Changement de licence et de version** : planifier les montées de version majeure.

## Renvois

- Calculateur de coût : non couvert par `scripts/cout_plateformes.py`.
- Patrons associés : CQRS (modèle de lecture de recherche), CDC (alimentation).
- Voir aussi : `aws-opensearch.md`, `debezium.md`, `references/bases-de-donnees.md`.
