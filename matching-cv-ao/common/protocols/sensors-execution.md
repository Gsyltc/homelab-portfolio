# Protocole — exécution des sensors et des verification gates

**Source unique** de la manière dont se lancent les sensors et les verification gates du workflow. Les clauses SG-1..6 ont leur source unique dans [`governance-security.md`](governance-security.md) ; ce protocole n'en recopie aucune.

## Nature

Les manifestes de [`sensors/`](../../sensors/) **décrivent le contrat** (périmètre de déclenchement, règles de contrôle, sortie attendue) de façon lisible et déterministe. Ce **ne sont pas des scripts exécutables**. Deux mécanismes : les **verification gates** (traçabilité aux frontières de phases, [`gates.md`](../../sensors/gates.md)) et les **sensors** (un manifeste par fichier).

## Lancer un sensor — procédure unique

Un sensor n'est **pas un script** : « le lancer » = **appliquer à la main les contrôles de son manifeste** sur les artefacts du stage. Même procédure pour tous :

1. **Qui** — l'**agent qui vient d'écrire** les artefacts lance les sensors déclarés dans le front-matter `sensors:` de sa fiche (temps 4 du [stage-protocol](stage-protocol.md)) ; le **Coordinateur** lance les *verification gates* à la frontière de phase (temps 5).
2. **Quand** — **après** la production du livrable et **avant** toute gate humaine ; jamais avant que l'artefact contrôlé existe.
3. **Lire le manifeste** — `frontiere` / `portee` (déclenchement), `artefact_controle`, puis chaque `regles[]` (champ et contrôle attendu).
4. **Charger le strict nécessaire** — uniquement l'artefact contrôlé (**lazy loading**). Artefact absent ⇒ `⛔ indisponible` ; champ manquant ⇒ verdict prévu par la règle (`⚠️` le plus souvent). **Jamais de donnée inventée.**
5. **Évaluer chaque règle** — un verdict par règle : `✅ ok` · `⚠️ ecart` · `⛔ indisponible`, avec un `detail` factuel et sa source `<manifeste> @ <commit>` (`git log -1 --format=%h -- <manifeste>`) ; commit introuvable ⇒ `⛔ indisponible`.
6. **Consigner** — verdicts dans le rapport du manifeste (`## Rapport de sensor`), agrégés dans le **`rapport-verification` YAML joint** avant la gate humaine ([gates.md](../../sensors/gates.md)). Le sensor **ne réécrit jamais** les données de lui-même.
7. **Suite** — `⚠️` / `⛔` ⇒ signaler et proposer la correction ; si l'humain doit trancher ⇒ **le Coordinateur** ouvre la gate (**mention humaine active + action** en Markdown **focalisé sur la décision** — forme exacte : [governance-security](governance-security.md) § Communication). Un `✅` **ne vaut pas validation** et ne raccourcit aucune gate.

> Aucun sensor n'est bloquant : ils **préparent** la décision humaine, ils ne la remplacent pas. « Lancer » ne suppose donc ni outil ni commande dédiés — seulement l'application fidèle du manifeste.

## Garde-fou : advisory par décision

- Les gates **ne bloquent jamais** la validation humaine granulaire et **ne la remplacent pas**.
- Un signal **au vert ne vaut pas validation** ; un signal **en échec n'autorise aucun raccourci**.
