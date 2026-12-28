# Verification gates & Sensors — fiabilisation déterministe

Ce répertoire contient les **manifestes déclaratifs** des mécanismes de fiabilisation déterministe du workflow Matching AO ↔ CV.

## Nature déclarative (non exécutable à ce stade)

Ces fichiers **décrivent le contrat** (périmètre de déclenchement, règles de contrôle, sortie attendue) de façon lisible et déterministe. Ce **ne sont pas des scripts exécutables**.

## Lancer un sensor — procédure unique

Un sensor n'est **pas un script** : « le lancer » = **appliquer à la main les contrôles de son manifeste** sur les artefacts du stage. Même procédure pour tous :

1. **Qui** — l'**agent qui vient d'écrire** les artefacts lance les sensors déclarés dans le front-matter `sensors:` de sa fiche (temps 4 du [stage-protocol](../common/protocols/stage-protocol.md)) ; le **Coordinateur** lance les *verification gates* à la frontière de phase (temps 5).
2. **Quand** — **après** la production du livrable et **avant** toute gate humaine ; jamais avant que l'artefact contrôlé existe.
3. **Lire le manifeste** — `frontiere` / `portee` (déclenchement), `artefact_controle`, puis chaque `regles[]` (champ et contrôle attendu).
4. **Charger le strict nécessaire** — uniquement l'artefact contrôlé (**lazy loading**). Artefact absent ⇒ `⛔ indisponible` ; champ manquant ⇒ verdict prévu par la règle (`⚠️` le plus souvent). **Jamais de donnée inventée.**
5. **Évaluer chaque règle** — un verdict par règle : `✅ ok` · `⚠️ ecart` · `⛔ indisponible`, avec un `detail` factuel et sa source `<manifeste> @ <commit>` (`git log -1 --format=%h -- <manifeste>`) ; commit introuvable ⇒ `⛔ indisponible`.
6. **Consigner** — verdicts dans le rapport du manifeste (`## Rapport de sensor`), agrégés dans le **`rapport-verification` YAML joint** avant la gate humaine ([gates.md](gates.md)). Le sensor **ne réécrit jamais** les données de lui-même.
7. **Suite** — `⚠️` / `⛔` ⇒ signaler et proposer la correction ; si l'humain doit trancher ⇒ **le Coordinateur** ouvre la gate (**mention humaine active + action** en Markdown **focalisé sur la décision** — forme exacte : [governance-security](../common/protocols/governance-security.md) § Communication). Un `✅` **ne vaut pas validation** et ne raccourcit aucune gate.

> Aucun sensor n'est bloquant : ils **préparent** la décision humaine, ils ne la remplacent pas. « Lancer » ne suppose donc ni outil ni commande dédiés — seulement l'application fidèle du manifeste.

## Garde-fou : advisory par décision

- Les gates **ne bloquent jamais** la validation humaine granulaire et **ne la remplacent pas**.
- Un signal **au vert ne vaut pas validation** ; un signal **en échec n'autorise aucun raccourci**.

## Gates définis

| Gate | Fichier | Objet |
| --- | --- | --- |
| Verification gates | [`gates.md`](gates.md) | Contrôle de traçabilité aux frontières de phases |
| Sensor `disponibilite-complete` | [`disponibilite.md`](disponibilite.md) | Présence obligatoire de la disponibilité (date de disponibilité + taux d'utilisation en %) **et du type de collaborateur** (`alithya` \| `recrutement` \| `offre_conditionnelle` \| `pigiste` \| `non_disponible`) dans chaque profil CV ; **contrôle les transitions STRICTES** de la machine à états du `type_collaborateur` (transition hors graphe signalée, non appliquée) et vérifie qu'un **`pigiste`** porte `taux_utilisation = 0` (disponible à 100 %) ; signale les collaborateurs `non_disponible` (écartés du matching), contrôlé à la frontière Analyse → Matching |
| Sensor `equivalence-mifi` | [`equivalence-mifi.md`](equivalence-mifi.md) | Présence et cohérence de l'objet `mifi` (équivalence MIFI, 4 états d'`equivalence_requise`) dans chaque profil CV ; signale les collaborateurs en `a_verifier`, contrôlé à la frontière Analyse → Matching |
| Sensor `localisation-complete` | [`localisation.md`](localisation.md) | Présence obligatoire de la ville du candidat (`localisation.ville`) dans chaque profil CV ; signale les villes manquantes (mention humaine attendue), base du critère de proximité ≤ 70 km, contrôlé à la frontière Analyse → Matching |
| Sensor `expertise-firme` | [`expertise-firme.md`](expertise-firme.md) | Lorsque l'AO exige une expertise de firme, contrôle l'objet `expertise_firme` et sa couverture appuyée sur le référentiel `${ROOT_DIRECTORY}/clients/*.yaml` ; un `verdict` ≠ `conforme` déclenche une **gate humaine légère non bloquante**, contrôlé à la frontière Analyse → Matching |
