# Plateforme — Azure Data Lake Storage (ADLS Gen2)

## Positionnement

ADLS Gen2 est le stockage de lac de données d'Azure : un compte Azure Storage avec espace de noms hiérarchique, accessible par le protocole ABFS (compatible Hadoop). C'est la couche de stockage commune de Synapse, Databricks sur Azure, Fabric (via shortcuts) et Spark.

**Cas d'usage typiques** :
- Zone de dépôt et couches bronze/silver/gold d'un lac (Delta, Parquet, fichiers bruts).
- Stockage partagé entre moteurs de calcul (Synapse, Databricks, Spark, Power BI).
- Archivage à coût réduit (niveaux chaud, froid, archive).

## Modèle de coût natif

Facturation au Go-mois selon le niveau d'accès (chaud, froid, archive) et la redondance (LRS, ZRS, GRS), plus les opérations de lecture/écriture et la sortie de données entre régions. Le calcul est facturé séparément par le moteur qui lit les données.

**Prix** : consulter la grille Azure Storage à la date d'usage (varie par région et redondance). Aucun chiffre repris ici.

**Optimisations de coût** : règles de cycle de vie (chaud → froid → archive), fichiers Parquet/Delta de taille adaptée (éviter les millions de petits fichiers, facturés à l'opération), redondance alignée sur la criticité.

## Intégration multiplateformes

- **Synapse, Fabric, Databricks, Spark** : accès natif ABFS ; Fabric lit ADLS par shortcuts sans copie.
- **Snowflake** : tables externes et stages sur ADLS.
- **Microsoft Purview** : analyse et catalogage des conteneurs.
- **Denodo** : lecture de fichiers Parquet/Delta.

## Pièges

- **Petits fichiers** : coût en opérations et performance dégradée ; compacter.
- **Droits** : combinaison RBAC Azure et ACL POSIX ; une ACL oubliée bloque ou expose un dossier. Préférer les groupes Entra ID.
- **Pas de moteur de requête** : ADLS stocke ; il ne remplace ni un entrepôt ni un catalogue.
- **Sortie de données** inter-régions facturée.

## Renvois

- Calculateur de coût : non couvert par `scripts/cout_plateformes.py` (stockage seul ; utiliser la grille Azure Storage).
- Patrons associés : Medallion (couches), CDC (cible de fichiers), Lambda/Kappa (couche batch).
- Voir aussi : `azure-synapse.md`, `microsoft-purview.md`, `microsoft-fabric.md`.
