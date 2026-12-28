# Verification gates & Sensors — fiabilisation déterministe

> Explication pour les humains. Le contrat (nature des manifestes, procédure de lancement, caractère advisory) est porté par le protocole [sensors-execution](../common/protocols/sensors-execution.md).

Ce répertoire contient les **manifestes déclaratifs** des mécanismes de fiabilisation déterministe du workflow Matching AO ↔ CV. L'agent applique à la main les contrôles d'un manifeste ; aucun manifeste n'est un script. Les sensors préparent la décision humaine, ils ne la remplacent pas.

## Gates définis

| Gate | Fichier | Objet |
| --- | --- | --- |
| Verification gates | [`gates.md`](gates.md) | Contrôle de traçabilité aux frontières de phases |
| Sensor `disponibilite-complete` | [`disponibilite.md`](disponibilite.md) | Présence obligatoire de la disponibilité (date de disponibilité + taux d'utilisation en %) **et du type de collaborateur** (`alithya` \| `recrutement` \| `offre_conditionnelle` \| `pigiste` \| `non_disponible`) dans chaque profil CV ; **contrôle les transitions STRICTES** de la machine à états du `type_collaborateur` (transition hors graphe signalée, non appliquée) et vérifie qu'un **`pigiste`** porte `taux_utilisation = 0` (disponible à 100 %) ; signale les collaborateurs `non_disponible` (écartés du matching), contrôlé à la frontière Analyse → Matching |
| Sensor `equivalence-mifi` | [`equivalence-mifi.md`](equivalence-mifi.md) | Présence et cohérence de l'objet `mifi` (équivalence MIFI, 4 états d'`equivalence_requise`) dans chaque profil CV ; signale les collaborateurs en `a_verifier`, contrôlé à la frontière Analyse → Matching |
| Sensor `localisation-complete` | [`localisation.md`](localisation.md) | Présence obligatoire de la ville du candidat (`localisation.ville`) dans chaque profil CV ; signale les villes manquantes (mention humaine attendue), base du critère de proximité ≤ 70 km, contrôlé à la frontière Analyse → Matching |
| Sensor `expertise-firme` | [`expertise-firme.md`](expertise-firme.md) | Lorsque l'AO exige une expertise de firme, contrôle l'objet `expertise_firme` et sa couverture appuyée sur le référentiel `${ROOT_DIRECTORY}/clients/*.yaml` ; un `verdict` ≠ `conforme` déclenche une **gate humaine légère non bloquante**, contrôlé à la frontière Analyse → Matching |
