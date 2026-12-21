# Data Vault et modélisation dimensionnelle

> Patrons de modélisation d'entrepôt de données : Data Vault (Dan Linstedt) et modélisation dimensionnelle en étoile (Ralph Kimball, *The Data Warehouse Toolkit*). Patrons **hors catalogue des patrons cloud et hors Well-Architected Framework**. Agnostiques à la technologie. Le choix de la famille de base est traité dans `references/bases-de-donnees.md` ; cette fiche traite de l'organisation logique de l'entrepôt.

## Objectif du patron

Organiser les données d'un entrepôt en deux étages complémentaires. **Data Vault** : un modèle historisé et traçable, composé de hubs (clés métier), de liens (relations) et de satellites (attributs avec historique), conçu pour intégrer plusieurs sources et absorber les changements. **Modélisation dimensionnelle** : un modèle en étoile (faits et dimensions) optimisé pour la lecture, la BI et les requêtes analytiques.

## Quand l'envisager

- Data Vault : pour intégrer de nombreuses sources évolutives avec historique complet et traçabilité (audit, conformité).
- Dimensionnel : pour des modèles de lecture simples et rapides destinés à la BI (couche gold d'un Medallion).
- Combinaison courante : Data Vault en couche d'intégration (silver), étoiles en couche de consommation (gold).

## Quand ne PAS l'envisager

- Data Vault : pour un petit entrepôt à source unique, où il ajoute des jointures et du travail sans gain.
- Dimensionnel : comme unique couche d'intégration de sources très changeantes (les changements de grain coûtent cher).
- Lorsque le besoin est opérationnel (OLTP) : voir les formes normales dans `references/bases-de-donnees.md`.

## Prérequis

### Logiciel

- Méthode de conception partagée (identification des clés métier, grain des faits, dimensions conformes).
- Outil de transformation versionné (SQL, dbt, Spark) et automatisation de la génération des hubs, liens et satellites.
- Gestion de l'historique (dimensions à variation lente).

### Infrastructure

- Entrepôt ou lakehouse avec calcul adapté aux jointures (Data Vault) et au balayage de faits (étoile).
- Plateformes pouvant porter le patron : Snowflake, Fabric, Databricks, SAP, Azure Synapse, Amazon Redshift, Power BI (modèle en étoile). Détail (complexité, effort, coût) : `references/mapping-patrons-plateformes.md`.

## Avantages et inconvénients

| Avantages | Inconvénients |
|-----------|---------------|
| Data Vault : historique et traçabilité complets, ajout de sources sans refonte. | Data Vault : nombreuses tables et jointures, courbe d'apprentissage. |
| Étoile : requêtes simples et rapides, bien comprise des outils de BI. | Étoile : changement de grain ou de source coûteux. |
| Séparation intégration / consommation. | Deux modèles à maintenir si combinés. |

## Piliers couverts et objectifs réalisés

| Pilier (Well-Architected Framework) | Objectifs réalisés du pilier |
|-------------------------------------|-------------------------------|
| Fiabilité | Historique reproductible et sources intégrées sans perte. |
| Efficacité des performances | Requêtes analytiques optimisées par le modèle en étoile. |

## Source

*The Data Warehouse Toolkit* de Ralph Kimball et Margy Ross (Wiley) ; *Building a Scalable Data Warehouse with Data Vault 2.0* de Dan Linstedt et Michael Olschimke (Morgan Kaufmann).
