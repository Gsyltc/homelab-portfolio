# Plateforme — Power BI

## Positionnement

Power BI est la couche de visualisation et de modèle sémantique de Microsoft. Il ne stocke pas les données du lac : il importe ou interroge des sources et publie des modèles sémantiques, rapports et tableaux de bord. Dans Microsoft Fabric, il en est l'expérience de restitution (mode Direct Lake sur OneLake).

**Cas d'usage typiques** :
- BI self-service et rapports d'entreprise sur modèle sémantique gouverné.
- Restitution de la couche gold d'un Medallion.
- Intégration dans Teams et Microsoft 365.

## Modèle de coût natif

- **Licences par utilisateur** (Pro, Premium par utilisateur) ou **capacité** (Fabric/Premium) qui lève l'obligation de licence pour les lecteurs, selon le niveau de capacité.
- Le mode de stockage détermine la charge : Import (copie en mémoire), DirectQuery (requête la source à chaque interaction), Direct Lake (lecture des tables Delta du lac, Fabric).

**Prix** : consulter la grille Microsoft à la date d'usage. Aucun chiffre repris ici.

**Optimisations de coût** : modèle en étoile, agrégations, rafraîchissement incrémental, capacité partagée dimensionnée sur le pic réel.

## Intégration multiplateformes

- **Fabric, Synapse, ADLS** : natif.
- **Snowflake, Databricks, Redshift, Athena** : connecteurs natifs ou ODBC/JDBC (passerelle de données pour les sources non exposées sur Internet).
- **SAP** : connecteurs HANA/BW.
- **Microsoft Purview** : étiquettes de sensibilité propagées aux rapports.
- **Denodo** : source JDBC/ODBC.

## Pièges

- **DirectQuery** sur une source lente ou facturée à la requête : latence et coûts.
- **Modèles dupliqués** par équipe : plusieurs définitions d'un même indicateur ; centraliser les modèles sémantiques certifiés.
- **Sécurité au niveau des lignes (RLS)** à tester par rôle ; un export peut contourner l'intention si les droits de la source sont plus larges.
- **Passerelle** : point de défaillance et d'exploitation.

## Renvois

- Calculateur de coût : non couvert par `scripts/cout_plateformes.py` (voir capacité Fabric).
- Patrons associés : Medallion (gold), CQRS (modèle de lecture).
- Voir aussi : `microsoft-fabric.md`, `microsoft-purview.md`.
