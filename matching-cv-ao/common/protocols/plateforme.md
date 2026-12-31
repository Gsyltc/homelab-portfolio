# Protocole — plateforme d'exécution

Le workflow décrit des **primitives neutres**, valables sur toute plateforme d'agents collaboratifs. Ce document est le **seul endroit** qui nomme des mécanismes concrets. Partout ailleurs, les textes restent agnostiques et renvoient ici.

## Primitives neutres

| Primitive | Définition | Usage dans le workflow |
| --- | --- | --- |
| **Agent** | Fonction nommée (ex. `Coordinateur Matching`), dotée d'un identifiant stable | Un agent = un rôle, pas une personne |
| **Déclenchement** | Un agent est réveillé par un **lien de mention actif** vers son identifiant — jamais par un simple texte en clair | Délégation et retour A2A |
| **Artefact joint** | Fichier structuré (YAML) attaché au fil, portant une mission, un livrable ou un rapport | Seul support des échanges agent ↔ agent |
| **Piste d'audit** | Fil de commentaires de l'issue, jamais écrasé ni remplacé par un fichier | Traçabilité de chaque étape |
| **Gate humaine** | Point où l'humain décide (`Accepter` / `Corriger : <alternative>` / `Rejeter`) | Validation granulaire et livraison |
| **Question à choix** | Question à options fermées, avec réponse libre | Toute gate ou décision adressée à l'humain, quand la plateforme la fournit |
| **Statut** | État de l'issue : à faire, en cours, en revue, bloqué, terminé | Suivi visuel de l'avancement |

**Règle d'agnosticité** : aucun texte du workflow ne code en dur un nom d'outil, une syntaxe de lien, un identifiant ou une commande. Il décrit l'intention ; la mise en œuvre est déléguée à ce protocole.

## Mise en œuvre

La plateforme doit fournir les primitives ci-dessus. Si elle n'en fournit pas une, l'agent **s'arrête et demande** (halt-and-ask) au lieu de contourner.

## Multica — uniquement si la plateforme d'exécution est Multica

Cette section ne s'applique **que** si le workflow tourne sur **Multica**. Sur une autre plateforme, fournir un équivalent des primitives ci-dessus et ignorer ce paragraphe.

- **Mention d'agent** : `[@Label](mention://agent/<uuid>)` — lien actif qui déclenche le run. **Ne jamais deviner un UUID** : le résoudre via `multica agent list --output json` (champ `id`).
- **Mention d'humain** : `[@Nom](mention://member/<uuid>)`.
- **Pièces jointes** : téléverser via `multica attachment <fichier>` ; récupérer via `multica attachment --help`. Ne jamais ouvrir directement une URL de ressource Multica.
- **Vérification du déclenchement** : après le post, contrôler `trigger_outcomes` (`blocked`, `coalesced`, `deferred`). Si le run attendu n'est pas déclenché, **halt-and-ask** sur l'issue.
- **Statut** : `multica issue status <id> <statut>`.
- **Question à choix** : toute gate ou décision adressée à l'humain est posée, par le seul Coordinateur, en carte de question (`multica issue question ask <issue-id> --file <carte.json> --content-file <message.md>`).
  - Le message porte la restitution de la gate et la mention de l'humain ; les YAML sont joints par `--attachment`.
  - Une question par décision (ex. par profil), avec les options `Accepter`, `Corriger : <alternative>` (une par alternative) et `Rejeter`. La réponse libre de la carte tient lieu de « Autres » (`allow_other` actif).
  - 6 options au plus par question, donc 4 alternatives : les réduire avant de poser la question. 10 questions au plus par carte : au-delà, poser les cartes l'une après l'autre.
  - La carte termine le tour : poster **avant** elle toute notification. Contrôler la sortie de la commande (pose et déclenchement) avant de rendre la main ; échec ⇒ halt-and-ask.
  - Seule la réponse de l'humain mentionné, sous la carte la plus récente, est lue. Une question sans réponse n'est pas un accord. Une note ou annotation sans choix n'engage aucune action à impact : la traiter, puis reposer la carte.
- **Piste d'audit** : commentaires de l'issue Multica (`multica issue comment add`).
- **Auto-mention interdite** : un agent ne se mentionne jamais lui-même avec un lien actif.
- **Notifications** : optionnelles, via la compétence `ntfy-notifications` du workspace.
- **Instructions d'agent** : le **corps** d'une fiche `<workflow>/agents/<agent>.md` (après le front-matter) **est** le texte d'instructions. Après toute modification, re-déployer l'agent depuis la fiche — `display_name` → `--name`, `description` → `--description` (**255 caractères max**, limite plateforme), corps → `--instructions` :
  ```bash
  multica agent update <id> --name "<display_name>" --description "<description>"
  multica agent update <id> --instructions "$(awk 'BEGIN{d=0} d<2 && /^---$/{d++; next} d>=2' <workflow>/agents/<agent>.md)"
  ```
  Contrôle de non-divergence : comparer le texte déployé (`multica agent get <id> --output json`, champ `instructions`) au corps de la fiche ; l'écart doit être vide. Le dépôt est la source unique : ne jamais éditer une instruction directement dans la plateforme.
