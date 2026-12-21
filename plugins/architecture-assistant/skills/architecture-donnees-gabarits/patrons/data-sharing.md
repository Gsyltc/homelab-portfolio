# Data Sharing

> Patron d'intégration de données (partage sans copie) mis en œuvre par [Delta Sharing](https://delta.io/sharing/) et par les fonctions de partage natives des plateformes. Patron **hors catalogue des patrons cloud et hors Well-Architected Framework**. Agnostique à la technologie.

## Objectif du patron

Donner à un autre domaine, une autre entité ou un partenaire un accès **en lecture** à un jeu de données sans en créer de copie à maintenir. Le fournisseur garde le contrôle (droits, révocation, journalisation) et le consommateur voit des données à jour.

## Quand l'envisager

- Pour partager des données entre unités d'une organisation ou avec des partenaires externes.
- Pour éviter les exports de fichiers et la duplication de jeux de données.
- Pour distribuer des produits de données avec droits révocables et traçables.

## Quand ne PAS l'envisager

- Lorsque le consommateur doit modifier les données (le partage est en lecture).
- Lorsque la plateforme du consommateur ne supporte aucun protocole de partage compatible, sans copie dérivée.
- Pour des données dont le contrat de partage et la classification ne sont pas définis.

## Prérequis

### Logiciel

- Catalogue ou mécanisme de partage de la plateforme (partages, destinataires, droits).
- Contrat de données : schéma, fraîcheur, responsabilités, durée.
- Journalisation des accès.

### Infrastructure

- Plateforme du fournisseur compatible avec le partage ; plateforme du consommateur capable de lire (protocole ouvert ou même plateforme).
- Facturation des lectures et des sorties de données réseau à anticiper.
- Plateformes pouvant porter le patron : Snowflake, Databricks (Delta Sharing), Fabric, Amazon Redshift. Détail (complexité, effort, coût) : `references/mapping-patrons-plateformes.md`.

## Avantages et inconvénients

| Avantages | Inconvénients |
|-----------|---------------|
| Pas de copie ni de pipeline de transfert. | Couplage au fournisseur : schéma modifié = consommateurs touchés. |
| Droits révocables et accès traçables. | Lecture seule ; coûts de lecture et de sortie réseau possibles. |
| Données toujours à jour. | Partage inter-plateformes limité aux protocoles pris en charge. |
| | Gouvernance du partage à cadrer (qui accède à quoi). |

## Piliers couverts et objectifs réalisés

| Pilier (Well-Architected Framework) | Objectifs réalisés du pilier |
|-------------------------------------|-------------------------------|
| Sécurité | Accès contrôlé, révocable et journalisé sans diffusion de copies. |
| Optimisation des coûts | Pas de stockage ni de pipeline dupliqués. |

## Source

[Delta Sharing](https://delta.io/sharing/)
