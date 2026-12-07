# Protocole — format de retour vers l'humain (Homelab)

**Source unique** du format des commentaires **destinés à l'humain** du workflow `homelab` : proposition initiale, demande de paramètres, présentation de gate, arbitrage, clôture. Il est l'équivalent Homelab du protocole [`core/common/protocols/output-format.md`](../../../core/common/protocols/output-format.md), adapté au Homelab : pré-sélections, FQDN, Vault, NFS, Traefik, sensors et gates de phase.

Ce protocole fixe la **forme** (structure, concision, proposition par défaut). Il ne change **ni** la boucle Keep / Modify / Redo ([`conductor.md`](../conductor.md)), **ni** la mention humaine et la gate ([`governance-security.md`](governance-security.md) § « Règle A2A »), **ni** la clôture de la boucle A2A ([`stage-protocol.md`](stage-protocol.md)).

> **Le destinataire fixe la forme.**
> - **Destinataire = l'humain** : ce protocole (prose réduite, sections fixes, une proposition par défaut par question).
> - **Destinataire = un agent** : YAML joint (message A2A) et commentaire réduit à la mention active et au nom du fichier. Voir [`producer-report.md`](producer-report.md) et [`report-format.md`](report-format.md). Aucune des sections ci-dessous n'y figure.
>
> Seul le Tech Lead Homelab s'adresse à l'humain. Un spécialiste ou un reviewer ne rédige jamais ce format.

## 1. Prose réduite

- Phrases courtes, une idée par puce. Aucune reformulation de ce que l'issue ou le livrable contient déjà.
- Rien d'implicite : chaque question, risque ou action reste compréhensible seul. La concision ne justifie jamais d'omettre un écart, une source ou une condition de levée d'un blocage.
- Les valeurs sont écrites en clair (FQDN complet, chemin, nom de clé Vault), jamais sous forme de gabarit (`<stack>.<domaine>`).
- Tableaux pour une comparaison réelle ou pour le tableau de décisions du gate léger (§3). Cellules télégraphiques.
- Ni secret ni valeur Vault ([`governance-security.md`](governance-security.md) § « Aucun secret »), jamais `${SNI}`.

## 2. Structure : quatre sections, dans cet ordre

### `## Résumé`

Toujours présente. Une puce par résultat : quoi + où (artefact, chemin en code inline, décision tracée). Aucun récit du déroulé. Elle rappelle en une ligne le **service** (stack), la **phase** courante et le **gate** attendu.

### `## Sensors`

Présente seulement si le stage ou le gate déclare au moins un sensor. Une puce par sensor, sans phrase :

```markdown
- `<sensor-id>` (`fire_on: write|gate`) — <artefact> : ✅ conforme | ⚠️ écart — <une ligne> | ⛔ indisponible — <motif du script>
```

Aucun sensor déclaré n'est omis (SG-2). `⛔ indisponible` n'est jamais lu comme conforme. La section est advisory : elle ne vaut pas validation.

### `## Points bloquants`

Présente seulement s'il en existe. Une puce par point, avec son renvoi vers la décision correspondante. Sinon, la section est omise (ne pas écrire « aucun »).

### `## Décisions à prendre`

Présente si et seulement si l'**humain** doit intervenir. Deux formes selon le gate : **tableau** pour le gate **léger** d'Idéation (§3) ; **fiches D<n>** pour les gates **granulaires** et **explicites**. La forme fiche contient **une fiche par question**, numérotée, avec ces champs dans cet ordre :

```markdown
### D<n>. <intitulé court de la question>
- **Contexte** : <pourquoi la question se pose, source : doc officielle, règle, rapport QA>
- **Proposition par défaut** : ✅ <valeur ou choix concret> — <justification en une ligne>
- **Alternatives** : <option B> ; <option C> (<compromis en une ligne chacune>)
- **Impact** : <ce qui change selon le choix : fichiers, clés Vault, actions humaines>
- **Réponse attendue** : Keep | Modify (<valeur>) | Redo
```

Règles :
- **Chaque question porte une proposition par défaut**, formulée comme une valeur concrète et prête à être retenue. Répondre « Keep » suffit à la valider.
- **Pas de proposition possible** (information que seul l'humain détient, ex. nom d'un groupe, choix de goût) : écrire `**Proposition par défaut** : aucune — <motif>` et lister les options. Ne jamais inventer une valeur.
- **Une valeur manquante bloque la question qui en dépend** : la question est posée avec cette valeur (`**À fournir** : <valeur attendue>` dans la fiche), jamais validée sans elle (ex. un scope `groups` ne se valide pas sans le nom du mapping). Voir [`conductor.md`](../conductor.md), « Élément dépendant d'une valeur manquante ».
- Les questions sont regroupées en **un seul message par gate**. Toute valeur manquante connue au moment du gate y figure. Pas de questions posées au fil de l'eau.
- Les décisions sont indépendantes les unes des autres. L'humain répond par élément (`D1 Keep, D2 Modify : …`).
- **Livrables à relire** : si le gate porte sur des fichiers, ajouter avant les décisions `### Livrables à relire`, une puce par fichier (chemin en code inline, sous `.a-valider/<id-tâche>/<stack>/` avant dépôt).
- **Mention humaine** : le message se clôt par `[@Nom](mention://member/<user_id>)` suivi de l'action attendue. L'UUID vient de `multica workspace member list --output json`, jamais deviné. Aucune mention humaine hors d'une action réellement attendue.
- Gate `light`, `granular` ou `explicit` : indiquer laquelle et ce qui avance après la réponse. Sur blocage : mention humaine et issue `blocked`.

## 3. Gabarit de la proposition initiale (phase Idéation, gate léger)

Le message de [`intent-scope-approval`](../stages/ideation/intent-scope-approval.md) Step 1 suit cet ordre ; chaque bloc est omis s'il est vide :

1. **Tableau des décisions** — `| # | Contexte | Proposition par défaut | Alternatives | Impact | Réponse attendue |`
   - Une ligne par décision, `#` = `D<n>`, `Réponse attendue` = `Keep | Modify | Redo`.
   - La proposition par défaut est le résultat de la pré-sélection. Deux options : la recommandée est la proposition, l'autre l'alternative. Une seule option ou une source unique : ce n'est pas une décision, la valeur va dans le bloc suivant et n'apparaît pas ici.
   - `Impact` : ce que le choix change (fichiers, clés Vault, actions humaines).
2. **Paramètres déduits sans question** — `| Paramètre | Valeur | Source |` ; valeurs en clair, jamais un gabarit.
3. **Valeurs Vault** — `| Montage | Clé | Catégorie | Proposition | État | Besoin |` ; noms, catégories et états seulement ([ADR-0057](../../../decisions/0057-ecriture-cles-vault-nouvelle-stack.md)), aucune valeur secrète.
4. **Actions humaines à réaliser** — une puce par action qui bloque le déploiement : nom de clé ou prérequis, aucune valeur.

Un `|` littéral dans une cellule s'écrit `\|`.

## 4. Gabarit de la demande de paramètres (phase Cadrage, gate granulaire)

Les blocs de [`required-parameters-collection`](../stages/cadrage/required-parameters-collection.md) (OIDC, stockage, Valkey, clés Vault, mode d'exécution) sont des questions `D<n>` avec la valeur déduite comme proposition par défaut et sa source ; les clés Vault reprennent le bloc du §3 (nom, catégorie, état, besoin). Les actions humaines hors workflow (création des clés, secrets, dossiers NFS) sont rappelées en fin de message.

## 5. Notification courte à chaque gate humain

**Source unique** de la notification qui accompagne toute sollicitation de l'humain dans le workflow `homelab`. Elle complète la mention humaine (elle ne la remplace pas) et précise, pour le Homelab, le message générique de l'invariant 7 de [`governance-security.md`](governance-security.md).

- **Quand** : à chaque message du Tech Lead qui attend une réponse de l'humain (gate `light`, `granular` ou `explicit`, arbitrage, blocage `blocked`). **Une notification par message de gate**, pas une par décision, aucune sur un simple compte rendu.
- **Qui** : le Tech Lead uniquement. Il délègue l'envoi à l'**Agent de notifications** par un handoff A2A pur (mention + fichier YAML `delegation-notification-<stack>.yaml`). Les autres agents n'appellent jamais l'Agent de notifications.
- **Quand exactement** : après la publication du commentaire de gate, pour que la notification renvoie vers un message déjà lisible.
- **Message** : une phrase, rédigée par le Tech Lead et transmise telle quelle dans le YAML (champ `message`). Forme : `<Prénom>, merci de <action> de la phase de <phase> pour la stack <stack>`.
- **Titre** : `<stack> : phase de <phase>`. **Priorité** : `high`. Lien vers l'issue si l'outil le permet.
- **Contenu interdit** : aucune valeur, aucune décision, aucun secret, aucun détail du livrable. Le message dit quoi faire et où, rien de plus.
- `<Prénom>` : celui de l'humain mentionné dans le gate (membre résolu par `multica workspace member list --output json`). Sans prénom connu, omettre `<Prénom>, ` plutôt que de l'inventer.

| Gate | `<phase>` | `<action>` |
| --- | --- | --- |
| Proposition initiale (`intent-scope-approval`) | idéation | valider l'intention et le périmètre |
| Paramètres (`required-parameters-collection`) | cadrage | valider les informations |
| Synthèse QA + sécurité (`security-delegation`) | production | arbitrer les écarts relevés |
| Validation finale (`human-granular-validation` : livrables, dépôt, déploiement Kestra) | validation | valider les livrables, le dépôt et le déploiement |
| Règles proposées (`closure` Step 2) | clôture | statuer sur les règles proposées |
| Blocage (`blocked`) | phase courante | débloquer la situation |

Exemple : `Sylvain, merci de valider les informations de la phase de cadrage pour la stack sync-in`.

Le YAML porte `objet` (« notification gate humain »), `perimetre` (`prenom`, `phase`, `stack`, `issue`), `criteres_acceptation` (envoi HTTP 2xx, aucun secret) et le `message` exact. L'Agent de notifications envoie, vérifie le code HTTP, confirme sur l'issue sans doublon (une seule notification par gate) puis rend la main au Tech Lead (retour A2A, aucune section humaine).

## 6. Ce que ce protocole ne change pas

- Validation humaine granulaire, Keep / Modify / Redo, gates de phase, contrôle sécurité, mention humaine sur blocage.
- Clôture A2A : un commentaire destiné à l'humain se termine par la mention de l'humain ; un handoff agent se termine par la mention de l'agent.
- Langue : français.
