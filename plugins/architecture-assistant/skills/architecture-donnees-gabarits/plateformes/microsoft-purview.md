# Plateforme — Microsoft Purview

## Positionnement

Microsoft Purview est la suite de gouvernance, de protection et de conformité des données de Microsoft. Pour l'architecture de données : **Data Map et catalogue** (inventaire, glossaire, lignage), **classification et étiquettes de sensibilité**, **politiques d'accès**, et fonctions de conformité (prévention des pertes de données, gestion du cycle de vie). C'est la couche de gouvernance native de l'écosystème Microsoft ; elle analyse aussi des sources hors Microsoft.

**Cas d'usage typiques** :
- Cataloguer les sources (ADLS, Synapse, Fabric, SQL, Power BI, Snowflake, S3, SAP, etc.) et suivre le lignage.
- Classifier les données personnelles et étiqueter par sensibilité (appui aux obligations de `references/protection-donnees.md`).
- Gouvernance native de Fabric et Power BI.

## Modèle de coût natif

Facturation à la consommation : unités de capacité de la carte de données (Data Map), analyses de sources, fonctions de gouvernance selon le portail ; certaines fonctions de conformité dépendent des licences Microsoft 365.

**Prix** : consulter la grille Microsoft à la date d'usage ; l'offre a été remaniée plusieurs fois. Aucun chiffre repris ici.

**Optimisations de coût** : planifier les analyses (pas d'analyse complète quotidienne), limiter le périmètre des sources, analyses incrémentales.

## Intégration multiplateformes

- **Fabric, Power BI, Synapse, ADLS, Azure SQL, Cosmos DB** : natif.
- **Snowflake, Databricks, AWS (S3, RDS, Redshift), SAP, Oracle** : connecteurs d'analyse (couverture de classification et de lignage inégale selon la source ; vérifier la liste à jour).
- **Guardium** : complémentaire (contrôle d'activité sur les bases) ; Purview catalogue et classe, Guardium surveille les accès.

## Pièges

- **Lignage incomplet** hors Microsoft ou pour du code personnalisé : prévoir des lacunes.
- **Classification automatique** : faux positifs et négatifs ; revue humaine nécessaire.
- **Analyses coûteuses** sur de grands volumes si mal planifiées.
- **Périmètre produit large** : préciser quelle fonction est visée (catalogue, protection, conformité).

## Renvois

- Calculateur de coût : non couvert par `scripts/cout_plateformes.py`.
- Patrons associés : Medallion (classification par couche), CDC (lignage des flux).
- Voir aussi : `ibm-guardium.md`, `microsoft-fabric.md`, `references/protection-donnees.md`.
