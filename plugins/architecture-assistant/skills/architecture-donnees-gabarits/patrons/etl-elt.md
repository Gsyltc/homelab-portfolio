# ETL / ELT

> Patron d'intégration de données documenté dans le [guide des données de l'Azure Architecture Center](https://learn.microsoft.com/en-us/azure/architecture/data-guide/relational-data/etl). Patron **hors catalogue des patrons cloud et hors Well-Architected Framework**. Agnostique à la technologie : applicable sur Azure, AWS, sur site et en hybride.

## Objectif du patron

Déplacer et transformer des données de sources hétérogènes vers une cible analytique, par lots planifiés ou déclenchés. **ETL** (extraire, transformer, charger) transforme les données dans un moteur intermédiaire avant le chargement. **ELT** (extraire, charger, transformer) charge d'abord les données brutes dans la cible, puis les transforme avec la puissance de calcul de celle-ci.

## Quand l'envisager

- Pour alimenter un entrepôt ou un lac à partir de plusieurs sources, avec une latence de l'ordre de l'heure ou du jour.
- En ELT, lorsque la cible (entrepôt, lakehouse) offre un calcul élastique et que l'on veut conserver les données brutes pour rejouer les transformations.
- En ETL, lorsque les données doivent être nettoyées, masquées ou réduites avant d'entrer dans la cible (conformité, volume).
- Lorsque la source n'expose pas de journal de modifications (sinon voir CDC).

## Quand ne PAS l'envisager

- Lorsque la latence attendue est de quelques secondes (préférer CDC ou le traitement de flux).
- Lorsque les données peuvent rester à la source et être lues à la demande (voir Data virtualization).
- Pour un seul petit jeu de données stable, sans transformation : une copie simple suffit.

## Prérequis

### Logiciel

- Outil d'orchestration et de transformation (pipelines gérés, Spark, SQL versionné, outil ETL commercial).
- Gestion de l'incrémental (filtre par date, marque de progression) pour éviter les rechargements complets.
- Contrôles de qualité et journalisation des exécutions.

### Infrastructure

- Zone d'atterrissage (stockage objet ou schéma brut) et cible analytique.
- Connectivité vers les sources (réseau privé, passerelle).
- Plateformes pouvant porter le patron : Fabric, Snowflake, Databricks, SAP, Azure Synapse, AWS Glue, Amazon Redshift, Amazon Athena, Apache Spark, Talend, Power BI (dataflows). Détail (complexité, effort, coût) : `references/mapping-patrons-plateformes.md`.

## Avantages et inconvénients

| Avantages | Inconvénients |
|-----------|---------------|
| Patron éprouvé, outillage mature, large choix de connecteurs. | Latence liée à la fréquence des lots. |
| ELT : transformations rejouables depuis les données brutes, calcul élastique de la cible. | ELT : coût de calcul dans la cible et données brutes sensibles stockées. |
| ETL : données nettoyées ou masquées avant chargement. | ETL : moteur intermédiaire à dimensionner et à exploiter. |
| Orchestration et reprise sur erreur centralisées. | Chargements complets coûteux sans gestion de l'incrémental. |

## Piliers couverts et objectifs réalisés

| Pilier (Well-Architected Framework) | Objectifs réalisés du pilier |
|-------------------------------------|-------------------------------|
| Excellence opérationnelle | Pipelines automatisés, rejouables et supervisés. |
| Efficacité des performances | Transformations massives exécutées par le moteur le plus adapté (ELT : dans la cible). |

## Source

[Extract, transform, load (ETL) – Azure Architecture Center](https://learn.microsoft.com/en-us/azure/architecture/data-guide/relational-data/etl)
