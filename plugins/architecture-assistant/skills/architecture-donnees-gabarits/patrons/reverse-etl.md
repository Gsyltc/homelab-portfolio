# Reverse ETL

> Patron d'intégration de données issu de la pratique de l'industrie (pas de source normative unique). Patron **hors catalogue des patrons cloud et hors Well-Architected Framework**. Agnostique à la technologie : applicable sur Azure, AWS, sur site et en hybride.

## Objectif du patron

Renvoyer des données préparées dans l'entrepôt ou le lakehouse (scores, segments, indicateurs) vers les systèmes opérationnels (CRM, ERP, outils marketing, application métier) afin que les équipes les utilisent là où elles travaillent. C'est le sens inverse de l'ETL/ELT.

## Quand l'envisager

- Pour activer des résultats analytiques (score client, segment, prévision) dans un outil opérationnel.
- Lorsque l'entrepôt est la source de vérité des données consolidées et que les applications doivent les consommer.
- Pour remplacer des exports de fichiers manuels ou des intégrations point à point fragiles.

## Quand ne PAS l'envisager

- Lorsque l'application peut interroger directement la source de vérité opérationnelle.
- Pour des écritures à faible latence ou transactionnelles (préférer des événements : Outbox/Inbox, publication-abonnement).
- Lorsque le système cible n'offre pas d'API d'écriture adaptée ni de gestion des limites de débit.

## Prérequis

### Logiciel

- Modèle de données de sortie (tables ou vues « prêtes à synchroniser ») avec une clé d'identification stable.
- Synchronisation incrémentale idempotente (insertion/mise à jour par clé) et gestion des erreurs et des reprises.
- Respect des limites de débit et des schémas de l'API cible.

### Infrastructure

- Accès réseau et identité de service vers les systèmes cibles.
- Orchestrateur ou outil de synchronisation.
- Plateformes pouvant porter le patron : Fabric, Snowflake, Databricks, Amazon Redshift, AWS Glue, Apache Spark, Talend. Détail (complexité, effort, coût) : `references/mapping-patrons-plateformes.md`.

## Avantages et inconvénients

| Avantages | Inconvénients |
|-----------|---------------|
| Les résultats analytiques deviennent utilisables dans les outils métier. | Latence de lot, rarement temps réel. |
| Une seule source de vérité alimente plusieurs applications. | Risque d'écraser des données saisies dans l'application cible. |
| Remplace des exports manuels. | Données personnelles qui sortent de l'entrepôt : droits et conformité à revalider. |
| | Dépendance aux limites et aux changements des API cibles. |

## Piliers couverts et objectifs réalisés

| Pilier (Well-Architected Framework) | Objectifs réalisés du pilier |
|-------------------------------------|-------------------------------|
| Excellence opérationnelle | Remplacement des transferts manuels par une synchronisation supervisée. |

## Source

Pratique de l'industrie ; pas de référence normative. À documenter par l'outil retenu.
