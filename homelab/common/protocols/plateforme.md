# Protocole — plateforme d'exécution

Le workflow décrit des **primitives neutres**, valables sur toute plateforme d'agents collaboratifs. Ce document est le **seul endroit** qui nomme des mécanismes concrets. Les autres textes restent agnostiques et renvoient ici.

## Primitives neutres

| Primitive | Définition | Usage dans le workflow |
| --- | --- | --- |
| **Agent** | Fonction nommée, dotée d'un identifiant stable | Un agent = un rôle |
| **Déclenchement** | Un agent est réveillé par une **mention active** vers son identifiant — jamais par un simple texte. La mention de l'humain suit le même principe | Délégation et retour A2A, gate humaine |
| **Accusé de déclenchement** | Retour de la plateforme après une mention : déclenchement **accepté**, **refusé**, **regroupé** ou **différé**. Seul « accepté » démarre l'agent | Contrôle après chaque mention ([`governance-security.md`](governance-security.md) § Règle A2A) |
| **Piste d'audit** | Fil de commentaires de l'issue, jamais écrasé ni remplacé par un fichier | Traçabilité de chaque étape |
| **Gate humaine** | Point où l'humain décide (Accepter / Corriger / Rejeter, validation explicite) | Validation granulaire et livraison |
| **Statut** | État de l'issue, en cinq termes neutres : **à faire**, **en cours**, **en revue** (travail remis, à relire par un agent ou un humain avant clôture), **bloqué**, **terminé**. Seuls ces termes sont employés dans le workflow | Suivi visuel de l'avancement |
| **Question à choix** | Question à options fermées que l'humain tranche en un choix ; sinon message avec tableau de décisions | Toute question ou décision, quand la plateforme la fournit ([`output-format.md`](output-format.md) § 2) |
| **Notification** | Message court à l'humain, hors fil de l'issue | Alerte à chaque gate humaine ([`output-format.md`](output-format.md) § 5) |
| **Marqueur d'issue** | Paire clé / valeur portée par l'issue, lisible depuis une autre issue | Verrou de concurrence ([`governance-security.md`](governance-security.md) § Concurrence) |
| **Étiquette** | Marque nommée posée sur l'issue et ses sous-issues. Facultative : sans cette primitive, ne rien poser | Domaine, cible déployée |
| **Pièce jointe** | Fichier attaché au fil, récupéré par un accès authentifié | Livrables et preuves |
| **Attestation du serveur d'outils** | Preuve de lecture du guide de bonnes pratiques qu'un serveur d'outils exige avant un appel d'écriture. Publiée par le serveur, renouvelée à intervalle régulier, ce n'est pas un secret | Appels d'écriture Home Assistant ([`home-assistant-produce`](../stages/production/home-assistant-produce.md), [`home-assistant-application`](../stages/deploiement/home-assistant-application.md)) |
| **Jointure d'étape** | Tâches regroupées en étapes ordonnées. Une étape démarre quand les précédentes sont closes. Le coordinateur est réveillé une fois, quand plus personne ne travaille sur une tâche (**réveil à la livraison**) | Production (étape 1), revue unique (étape 2) : [`reviewer.md`](reviewer.md) |

**Règle** : aucun texte du workflow ne code en dur un nom d'outil, une syntaxe de lien ou une commande. Si la plateforme ne fournit pas une primitive, l'agent s'arrête et demande (halt-and-ask) au lieu de contourner.

## Multica — uniquement si la plateforme d'exécution est Multica

Cette section ne s'applique **que** sur **Multica**. Sur une autre plateforme, fournir un équivalent des primitives ci-dessus et ignorer ce paragraphe.

- **Mention d'agent** : `[@Label](mention://agent/<uuid>)` — lien actif qui déclenche le run. Ne jamais deviner un UUID : le résoudre via `multica agent list --output json` (champ `id`).
- **Mention d'humain** : `[@Nom](mention://member/<uuid>)`. Ne jamais deviner un UUID : le résoudre via `multica workspace member list --output json`.
- **Commentaires** : `multica issue comment add` (contenu via fichier, jamais inline pour un corps rédigé par l'agent).
- **Statut** : `multica issue status <id> <statut>`. Correspondance : à faire = `todo`, en cours = `in_progress`, en revue = `in_review`, bloqué = `blocked`, terminé = `done`.
- **Accusé de déclenchement** : champ `trigger_outcomes` de la réponse de `multica issue comment add`. Correspondance : accepté = déclenchement effectif, refusé = `blocked`, regroupé = `coalesced`, différé = `deferred`.
- **Pièces jointes** : déposer via `multica attachment upload`, récupérer via `multica attachment download` (ou `multica attachment --help`) ; ne jamais ouvrir directement une URL de ressource Multica.
- **Jointure d'étape** : sous-issues d'une même issue, option `--stage <N>` de `multica issue create` (ex. `--stage 1` pour les tâches de Production).
  - Production = étape 1, revue = étape 2. Correctifs et re-vérifications rouvrent ces tâches : aucune nouvelle tâche. Créer la tâche d'une étape suivante en `todo` : elle démarre quand les étapes précédentes sont closes.
  - Une tâche assignée et créée en `todo` démarre son titulaire sans mention : joindre le YAML `delegation` dès la création (`multica issue create --attachment`).
  - Tâche close ou bloquée à rouvrir (lot de correctifs, re-revue) : commentaire avec mention active + YAML `delegation`, puis statut `in_progress`. Le changement de statut seul ne démarre aucun run.
  - Pièce jointe d'une tâche : `multica issue comment add <sous-issue-id> --attachment <fichier> --content-file <ligne.md>`, sans lien de mention.
  - Clôture : une tâche de production est close par son titulaire à la remise (`multica issue status <id> done`), sinon l'étape de revue ne démarre pas. Une tâche de revue passe en `in_review` (`blocked` sur écart critique ou majeur) ; le coordinateur la clôt ([`reviewer.md`](reviewer.md) § Fin de revue). `in_review` ne démarre pas l'étape suivante.
  - Réveil du coordinateur : natif, une fois, quand plus personne ne travaille sur une sous-tâche ; `in_review` et clos comptent comme livrés, `blocked` et un run en échec réveillent aussi. Les producteurs le complètent par leur mention ; les reviewers ne le mentionnent pas. Clore une tâche déjà signalée ne réveille pas une seconde fois. Ne pas ajouter de règle `multica issue wakeup create --until-children-done` pour le même réveil.
  - Prérequis du réveil, vérifié avant d'ouvrir des revues : `multica workspace get --output json` donne `settings.system_wakeup_child_done_timing` égal à `delivered` (réglage « Une fois toutes livrées », serveur en 0.18.0 ou plus). Valeur absente ou différente, ou lecture en échec : halt-and-ask, aucune revue ouverte. Le réglage se change dans l'interface, par un owner ou un admin.
  - Aucun réglage de réveil n'est posé sur une tâche parente : il primerait sur celui du workspace.
- **Marqueur d'issue** : metadata de l'issue. Clé conforme à `^[a-zA-Z_][a-zA-Z0-9_.-]{0,63}$` (pas de `:`).
  - Poser : `multica issue metadata set <issue-id> --key active_step --value <stack>` ; effacer : `multica issue metadata delete <issue-id> --key <clé>`.
  - Lire : `multica issue list --fields id,identifier,status,metadata --output json` (page suivante : `--offset`). Retenir les issues ouvertes autres que la sienne dont une clé commence par `active_step` et dont la valeur est la stack.
  - Mise en file : `multica issue wakeup create <issue-id> --until-issue <issue-porteuse> --until-issue-state ended` réveille l'issue en attente à la fin de l'issue porteuse.
- **Annuaire des agents** : `multica agent list --output json`. Lire `description` pour le routage (jamais `instructions`), `id` pour les mentions. Ne jamais figer un identifiant : il est résolu à chaque délégation. Nom absent de l'annuaire : retrouver l'agent par sa fonction (nom ou description), ou demander à l'humain si le rôle est introuvable ou ambigu. Correspondance du workspace :

| Rôle générique (workflow) | Agent Multica |
| --- | --- |
| Tech Lead Homelab | Stuart - Tech Lead Homelab |
| Spécialiste Docker | Bob - Spécialiste Docker |
| Analyste QA | Kevin - Analyste QA |
| Spécialiste Terraform | André - Spécialiste Terraform |
| Spécialiste Déploiement Kestra | Spécialiste Déploiement Kestra |
| Expert n8n | Marilyne - Expert n8n |
| Expert Home Assistant | Hugo - Expert Home Assistant |
| Agent de notifications | Alfred - Agent de notifications |
| Experte d'archivage | Nina - Experte d'archivage |

- **Étiquettes** : `multica issue label add <issue-id> <label-id>` (identifiant de l'étiquette du workspace, jamais deviné). Sur l'issue et ses sous-issues de livrable.
  - `Homelab` : en Initialisation, sans condition.
  - `Home Assistant` : en Idéation, quand un scope `home-assistant-ecriture` ou `home-assistant-lecture` est retenu.
  - `Docker Swarm` ou `Proxmox` : une fois la cible validée, au gate léger ou, s'il n'est pas posté, au premier message du Cadrage. Jamais avant.
- **Auto-mention interdite** : un agent ne se mentionne jamais lui-même avec un lien actif.
- **Question à choix** : **toute question ou décision adressée à l'humain est posée en carte de question** (`multica issue question ask <issue-id> --file <carte.json> --content-file <message.md>`), jamais en tableau à répondre en texte.
  - `gate.py render ... --card <carte.json>` produit le message (résumé, sensors, points bloquants, impact) et la carte. Au-delà de 10 décisions, les fichiers `-2`, `-3` sont posés l'un après l'autre, chacun après la réponse au précédent.
  - Question hors `gate.py` : même commande, 2 à 6 options, proposition par défaut marquée `recommended`.
  - La réponse (`Answered the question:`) est passée telle quelle à `gate.py parse`. Une question sans réponse n'est pas un accord. Avec une note ou une annotation, rien n'est enregistré : la traiter, puis reposer la carte.
  - Seule la réponse de l'humain mentionné, postée sous la carte la plus récente, est lue ; toute autre est ignorée et signalée.
  - La carte termine le tour : poster **avant** elle la consigne de notification, dans un commentaire séparé.
- **Notification** : optionnelle, via la compétence `ntfy-notifications` du workspace.

## Serveur d'outils Home Assistant (MCP officiel)

Mécanismes concrets de la primitive « Attestation du serveur d'outils » et de la sauvegarde. Le mode strict du serveur reste actif.

- **Attestation** : paramètre `BestPracticeKey` des outils d'écriture de configuration (`ha_config_set_automation`, activation comprise).
  - Valeur : phrase publiée en tête du guide lu par `ha_get_skill_guide`. Elle change toutes les heures.
  - Lue juste avant chaque appel qui l'exige. Jamais consignée dans un livrable, une proposition ou une liste autorisée.
- **Refus** : erreur `BPS_ACKNOWLEDGMENT_REQUIRED`, avant toute écriture. C'est un échec de l'appel.
- **Appels sans attestation observés** : `ha_manage_backup` et `ha_set_entity`. Un refus le signale : la liste d'appels indique pour chaque appel s'il l'exige.
- **Sauvegarde** : `ha_manage_backup(scope="edits", ...)` prend l'identifiant de configuration de l'automatisation (champ `id`) ou son entity_id complet, jamais le nom court.
