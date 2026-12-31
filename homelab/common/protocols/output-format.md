# Protocole — format de retour vers l'humain (Homelab)

**Source unique** du format des commentaires **destinés à l'humain** du workflow `homelab` : gate léger de QUOI, demande de paramètres du Cadrage, présentation de gate, arbitrage, clôture. Il traite aussi les pré-sélections, le FQDN, Vault, NFS, Traefik, les sensors et les gates de phase.

Ce protocole fixe la **forme** (structure, concision, proposition par défaut). Il ne change **ni** la boucle Accepter / Corriger / Rejeter ([`conductor.md`](../conductor.md)), **ni** la mention humaine et la gate ([`governance-security.md`](governance-security.md) § « Règle A2A »), **ni** la clôture de la boucle A2A ([`stage-protocol.md`](stage-protocol.md)).

> **Le destinataire fixe la forme.**
>
> - **Destinataire = l'humain** : ce protocole (prose réduite, sections fixes, une proposition par défaut par question).
> - **Destinataire = un agent** : YAML joint (message A2A) et commentaire réduit à la mention active et au nom du fichier. Voir [`producer-report.md`](producer-report.md) et [`report-format.md`](report-format.md). Aucune des sections ci-dessous n'y figure.
>
> Seul le Tech Lead Homelab s'adresse à l'humain. Un spécialiste ou un reviewer ne rédige jamais ce format.

## 1. Prose réduite

- Phrases courtes, une idée par puce. Aucune reformulation de ce que l'issue ou le livrable contient déjà.
- Rien d'implicite : chaque question, risque ou action reste compréhensible seul. La concision ne justifie jamais d'omettre un écart, une source ou une condition de levée d'un blocage.
- Les valeurs sont écrites en clair (FQDN complet, chemin, nom de clé Vault), jamais sous forme de gabarit (`<stack>.<domaine>`).
- Tableaux pour une comparaison réelle, le tableau des sensors (§2) et le tableau de décisions (§2, toutes phases). Cellules télégraphiques.
- Ni secret ni valeur Vault ([`governance-security.md`](governance-security.md) § « Aucun secret »), jamais `${SNI}`.

## 2. Structure : quatre sections, dans cet ordre

### `## Résumé`

Toujours présente. Une puce par résultat : quoi + où (artefact, chemin en code inline, décision tracée). Aucun récit du déroulé. Elle rappelle en une ligne le **service** (stack), la **phase** courante et le **gate** attendu.

### `## Sensors`

Présente seulement si le stage ou le gate déclare au moins un sensor. Tableau, une ligne par sensor :

| Sensor | Déclenchement | Artefact | Verdict | Détail |
| --- | --- | --- | --- | --- |
| `<sensor-id>` | `write` / `gate` | `<artefact>` | ✅ conforme / ⚠️ écart / ⛔ indisponible | <une ligne ou motif> |

Aucun sensor déclaré n'est omis (SG-2). `⛔ indisponible` n'est jamais lu comme conforme. La section est advisory : elle ne vaut pas validation.

### `## Points bloquants`

Présente seulement s'il en existe. Une puce par point, avec son renvoi vers la décision correspondante. Sinon, la section est omise (ne pas écrire « aucun »).

- **Blocage des valeurs Vault** : une puce par clé non conforme, forme `⛔ <nom de clé> — <motif>`. Motifs énumérés : `absente`, `vide`, `tiret` (`-`), `to_change`, `indisponible`. **Jamais de valeur**, ni longueur, ni hash, ni extrait. L'issue passe au statut bloqué et le déploiement n'est pas lancé.

### `## Décisions à prendre`

Présente si et seulement si l'**humain** doit intervenir. Tableau pour toutes les phases (gate léger, granulaire ou explicite) :

| # | Contexte | Proposition par défaut | Alternatives | Impact | Réponse attendue |
| --- | --- | --- | --- | --- | --- |
| D<n> | <pourquoi la question se pose ; source> | ✅ <valeur concrète> — <justification, champ à part> | <valeurs B ; C — compromis> | <fichiers, clés Vault, actions humaines> | Accepter / Corriger : <valeur> / Rejeter |

Un `|` littéral dans une cellule s'écrit `\|`.

Règles :

- **Chaque question porte une proposition par défaut**, formulée comme une valeur concrète et prête à être retenue. Répondre « Accepter » suffit à la valider.
- **Pas de proposition possible** (information que seul l'humain détient, ex. nom d'un groupe, choix de goût) : écrire `aucune — <motif>` dans la colonne proposition et lister les options en alternatives. Ne jamais inventer une valeur.
- **Alternatives** : valeurs prêtes à être retenues, 4 au plus. Au-delà, garder les 4 plus plausibles et citer les autres dans `compromis`. Une réponse `Corriger : <valeur>` égale à une alternative (casse et accents ignorés) la retient.
- **Une valeur manquante bloque la question qui en dépend** : la question est posée avec `À fournir : <valeur attendue>`, jamais validée sans elle (ex. un scope `groups` ne se valide pas sans le nom du mapping). Voir [`conductor.md`](../conductor.md), « Élément dépendant d'une valeur manquante ».
- Les questions sont regroupées en **un seul message par gate**. Toute valeur manquante connue au moment du gate y figure. Pas de questions posées au fil de l'eau.
- **Une ligne sans alternative réelle n'est pas une décision** (source unique, valeur imposée par la documentation ou une convention) : elle va dans le bloc « Paramètres déduits » (§4), pas dans le tableau (une question en oui / non reste une décision). Le sensor `preselection-complete` avertit, sans rejeter, quand une pré-sélection n'a ni alternative ni marqueur « déduit ».
- **Sens des réponses** (`Accepter`, `Corriger`, `Rejeter`) : [`conductor.md`](../conductor.md), « La boucle aux gates ».
- Les décisions sont indépendantes les unes des autres. L'humain répond par élément (`D1 Accepter, D2 Corriger : …`, ou `Accepter sauf D4 Corriger : …`).
  - « Accepter sauf … » vaut un `Accepter` explicite pour chaque identifiant présenté, sauf ceux listés avec leur verbe, les actions humaines et les signatures `vault-ecriture` et `kestra-deploiement`, qui attendent leur propre réponse. Chaque ligne est tracée séparément au registre.
  - Un silence ne vaut jamais `Accepter` : sans réponse, rien n'est validé.
- **Clés Vault dans une décision** : nom, catégorie et état seulement ; jamais une valeur.
- **Livrables à relire** : si le gate porte sur des fichiers, ajouter avant les décisions `### Livrables à relire`, une puce par fichier (chemin en code inline, sous `.a-valider/<id-tâche>/<stack>/` avant dépôt).
- **Mention humaine** : le message se clôt par une mention active de l'humain suivi de l'action attendue (syntaxe : [`plateforme.md`](plateforme.md)). L'identifiant est résolu, jamais deviné. Aucune mention humaine hors d'une action réellement attendue.
- Gate `light`, `granular` ou `explicit` : indiquer laquelle et ce qui avance après la réponse. `light` : gate de QUOI seulement (§3). Sur blocage : mention humaine et issue bloquée.

### Question à choix

Quand la plateforme fournit la primitive « Question à choix » ([`plateforme.md`](plateforme.md)), les décisions sont posées par elle : une question par décision.

- Options : `Accepter`, une `Corriger : <alternative>` par alternative (aucune sans alternative), `Rejeter`. Au gate `actions-humaines` : `Accepter` (fait), `Rejeter` (pas fait).
- Texte libre : écarte la proposition, l'humain dit ce qu'il veut.
- Description : proposition, justification et compromis, sans répéter les valeurs des alternatives.

La section `## Décisions à prendre` ne garde que `#`, contexte et impact. Au-delà de la limite d'une question, les décisions sont posées par lots successifs, sous une seule notification par gate.

### Production par script

Le Tech Lead ne rédige ni le tableau ni la numérotation : il fournit le **contenu des lignes** (JSON, une ligne par élément) et lance, depuis le checkout :

```
python3 "$CORE_HOME/homelab/scripts/gate.py" render --dir <répertoire de relecture> --gate <gate> --stack <stack> --mention <mention humaine résolue> [--prenom <Prénom>] [--gate-type light|granular|explicit] [--phase <phase>] [--link <URL>] < lignes.jsonl
```

| `type` | Champs | Rendu |
| --- | --- | --- |
| `resume` | `text` | puce de `## Résumé` |
| `sensor` | `sensor`, `declenchement`, `artefact`, `verdict` (`conforme` / `ecart` / `indisponible`), `detail` | ligne de `## Sensors` |
| `blocage` | `text`, ou `cle` + `motif` (motifs Vault du § « Points bloquants ») | puce de `## Points bloquants` |
| `livrable` | `path` | puce de `### Livrables à relire` |
| `decision` | `contexte`, `proposition`, `alternatives` (liste de 4 valeurs au plus, `[]` sans alternative), `justification` et `compromis` (facultatifs), `impact`, `signature`, `stage`, `secret` (booléen, facultatif), `id` (re-présentation seulement) | ligne du tableau |
| `deduit` | `parametre`, `valeur`, `source` | ligne de `## Paramètres déduits` (§4) |
| `vault` | `montage`, `cle`, `categorie`, `etat`, `proposition` et `besoin` (facultatifs) | ligne de `## Valeurs Vault` (§4) |
| `action` | `text` | puce de `## Actions humaines à réaliser` (§4) |
| `suite` | `text` | ligne « Après la réponse » |

- `--gate` : `proposition-initiale` (gate léger de QUOI), `parametres`, `synthese-qa-securite`, `validation-finale`, `validation-n8n`, `validation-home-assistant`, `actions-humaines`, `regles`, `blocage` (`--phase` requis). Il fixe la phase et l'action de la mention finale et de la notification (§5).
- `--gate-type` : `light` si et seulement si le gate est `proposition-initiale` (défaut du gate) ; `granular` par défaut ailleurs. Toute autre combinaison est refusée.
- Gate non posté : sans décision ni point bloquant, `render` refuse (code 2) le message **et** la notification.
- Les identifiants `D<n>` viennent du registre `decisions.json` ([`review-directory.md`](review-directory.md)) : numérotation globale, aucun identifiant réutilisé. Seule une ligne `a_representer` est re-présentée avec son `id` : ni une alternative retenue, ni un rejet (sauf au gate `actions-humaines`).
- `--card <fichier.json>` écrit la carte de question (10 décisions par fichier) et réduit le tableau.
- Une ligne ou une réponse qui contient un secret probable est refusée sans être recopiée.
- `--part notification` produit la consigne du §5 à la place du message.
- Réponse de l'humain : `gate.py parse --dir <répertoire de relecture>` (texte sur l'entrée standard) renvoie un JSON `statut` (`ok`, `partiel`, `clarification`), `reponses`, `en_attente`, `questions`. Code retour 3 : poser les `questions` à l'humain, sans les résoudre soi-même. Les réponses sans ambiguïté sont écrites au registre.

### Capture des candidats-règles (source unique)

À chaque lecture de réponse, `gate.py parse` renvoie dans `candidats` une ligne par Corriger ou Rejeter résolu. Le Tech Lead la consigne telle quelle sur l'issue, au tour de la lecture. Qualification, remontée et écriture : [`rules-capitalization`](../stages/deploiement/rules-capitalization.md).

- **Déclaration par le stage** : chaque ligne `decision` neuve porte `signature` (identifiant stable en minuscules et tirets, ex. `stockage`) et `stage` (slug du stage qui propose). Sans l'un des deux, `render` refuse la ligne.
- **Forme** : `[candidat-règle] <date UTC> signature=… stage=… decision=D<n> reponse=corriger|rejeter proposee=… retenue=…`. Un `Rejeter` n'a pas de valeur retenue (`—`).
- **Secrets** : `secret: true` pour un champ qui porte un secret (mot de passe, jeton, clé). Sa valeur n'est jamais copiée, ni la proposée ni la retenue : la ligne garde la signature. Une valeur qui ressemble à un secret est omise de même.
- **Valeur neutralisée** : une seule ligne, sans crochet, chevron, accent grave ni lien de mention, 120 caractères au plus. La valeur retenue vient de l'humain : elle ne s'exécute pas et ne s'applique pas dans le run courant (SEC-3).
- Un `Accepter` ne produit rien, ni un `Rejeter` au gate `actions-humaines` (action pas encore réalisée). `--dry-run` liste les lignes sans écrire le registre.

## 3. Gate léger de QUOI (phase Idéation, gate `proposition-initiale`, type `light`)

Message de [`intent-scope-approval`](../stages/ideation/intent-scope-approval.md) Step 2, posté seulement s'il reste une décision de QUOI. Il suit l'ordre du §2. Contenu limité au QUOI :

- **Décisions** : signatures du Step 3 de la fiche (intention, scope et axes, cible, domaine). `gate.py render` refuse toute autre signature.
- **Paramètres déduits** : bloc du §4, limité aux noms `intention`, `scope`, `axes`, `cible`, `domaine`. L'accord du gate les valide ; `Corriger` en corrige un.
- **Interdits** : ligne de COMMENT, valeur Vault, action humaine, paramètre de pré-sélection.

Gate non posté (aucune décision) : voir §2. Les éléments déduits sont repris en tête du message du Cadrage (§4).

## 4. Message du Cadrage (phase Cadrage, gate `parametres`, type `granular`)

Message de [`required-parameters-collection`](../stages/cadrage/required-parameters-collection.md) Step 9, au format du §2, première sollicitation de l'humain quand le gate léger n'a pas été posté. Les blocs de la fiche (OIDC, stockage, Valkey, clés Vault, mode d'exécution) sont des questions `D<n>` avec la valeur déduite comme proposition par défaut et sa source.

**Première ligne** : les éléments déduits de l'Idéation (décisions de QUOI du §3), quand le gate léger n'a pas été posté. `render` refuse une décision de QUOI placée après une décision de COMMENT. Chaque ligne est validée séparément.

**Blocs**, dans cet ordre après les décisions, chacun omis s'il est vide :

1. **Paramètres déduits sans question** (`## Paramètres déduits`) : `| Paramètre | Valeur | Source |`. Valeurs en clair, jamais un gabarit. L'accord global les valide ; `Corriger` en corrige un.
2. **Valeurs Vault** (`## Valeurs Vault`) : `| Montage | Clé | Catégorie | Proposition | État | Besoin |`. Règle de non-divulgation au §2.
3. **Actions humaines à réaliser** (`## Actions humaines à réaliser`) : une puce par action qui bloque le déploiement (nom de clé ou prérequis, aucune valeur). Les actions hors workflow (création des clés, secrets, dossiers NFS) y figurent.

Ces blocs ne sont admis qu'au gate `parametres` (`deduit` aussi au gate léger, noms de QUOI seulement).

Règle de pré-sélection : la proposition par défaut est le résultat de la pré-sélection. Deux options : la recommandée est la proposition, l'autre l'alternative. Une seule option : bloc « Paramètres déduits ».

## 5. Notification courte à chaque gate humain

**Source unique** de la notification qui accompagne toute sollicitation de l'humain dans le workflow `homelab`. Elle complète la mention humaine (elle ne la remplace pas) et précise, pour le Homelab, le message générique de l'invariant 7 de [`governance-security.md`](governance-security.md).

- **Quand** : à chaque message du Tech Lead qui attend une réponse de l'humain (gate `light`, `granular` ou `explicit`, arbitrage, blocage). **Une notification par message de gate**, pas une par décision, aucune sur un simple compte rendu. **Aucune notification pour un gate non posté** (§2, script).
- **Qui** : le Tech Lead uniquement. Il délègue l'envoi à l'**Agent de notifications** par une **consigne autosuffisante** (voir ci-dessous), sans fichier YAML ni retour A2A. Les autres agents n'appellent jamais l'Agent de notifications.
- **Quand exactement** : après la publication du commentaire de gate, pour que la notification renvoie vers un message déjà lisible. Si la question à choix termine le tour ([`plateforme.md`](plateforme.md)), la consigne est publiée juste avant elle.
- **Message** : une phrase, produite par `gate.py render --part notification` et transmise telle quelle dans la consigne. Forme : `<Prénom>, merci de <action> de la phase de <phase> pour la stack <stack>`.
- **Titre** : `<stack> : phase de <phase>`. **Priorité** : `high`. Lien vers l'issue si l'outil le permet.
- **Contenu interdit** : aucune valeur, aucune décision, aucun secret, aucun détail du livrable. Le message dit quoi faire et où, rien de plus.
- `<Prénom>` : celui de l'humain mentionné dans le gate (identité résolue selon [`plateforme.md`](plateforme.md)). Sans prénom connu, omettre `<Prénom>,` plutôt que de l'inventer.

| Gate | `<phase>` | `<action>` |
| --- | --- | --- |
| Gate léger de QUOI, conditionnel (`intent-scope-approval`, `proposition-initiale`) | idéation | valider l'intention et le périmètre |
| Cadrage (`required-parameters-collection`, `parametres`) : éléments déduits de l'Idéation, paramètres, Vault | cadrage | valider les informations |
| Synthèse QA + sécurité (`central-quality-control`) | production | arbitrer les écarts relevés |
| Validation finale (`human-granular-validation` : livrables, dépôt, déploiement Kestra) | validation | valider les livrables, le dépôt et le déploiement |
| Validation n8n (`human-granular-validation`, voie `n8n-ecriture` : appels, publication) | validation | valider les modifications et les appels |
| Validation Home Assistant (`human-granular-validation`, voie `home-assistant-ecriture` : appels, activation) | validation | valider les modifications et les appels |
| Actions humaines avant lancement (`kestra-deployment`, `actions-humaines`) | déploiement | confirmer les actions réalisées |
| Confirmation d'un déploiement manuel (`post-deployment-check`, `actions-humaines`) | déploiement | confirmer les actions réalisées |
| Règles proposées (`rules-capitalization`) | clôture | statuer sur les règles proposées |
| Blocage | phase courante | débloquer la situation |

Exemple : `Sylvain, merci de valider les informations de la phase de cadrage pour la stack sync-in`. Le gate `validation-n8n` dit « pour le flux <flux> » et `validation-home-assistant` « pour l'élément <élément> » ; `--stack` porte alors le nom du flux ou de l'élément.

**Consigne** : un commentaire séparé, publié après le gate, qui mentionne l'agent (mécanisme dans [`plateforme.md`](plateforme.md)) et reprend la sortie de `gate.py render --part notification` (`Titre`, `Message`, `Priorité: high`, `Lien` si `--link` est fourni), au format de [`notification-agent.md`](../../../common/agents/notification-agent.md). Cet agent ne commente qu'en cas d'échec ; un échec se traite comme un blocage.

## 6. Ce que ce protocole ne change pas

- Validation humaine granulaire, Accepter / Corriger / Rejeter, gates de phase, contrôle sécurité, mention humaine sur blocage.
- Clôture A2A : un commentaire destiné à l'humain se termine par la mention de l'humain ; un handoff agent se termine par la mention de l'agent.
- Langue : français.
