# Protocole : primitives de plateforme

Primitives dont le workflow dépend et leur mise en œuvre. Seules les primitives listées ici sont décrites ; les autres comportements de plateforme restent dans les fiches qui les citent.

## Jointure d'étape

| Primitive | Définition | Usage |
| --- | --- | --- |
| **Jointure d'étape** | Tâches regroupées en étapes ordonnées. Une étape démarre quand les précédentes sont closes. Le demandeur est réveillé **une seule fois**, quand la dernière tâche de l'étape est close. Une clôture qui ne ferme pas l'étape ne réveille personne | Contrôle final : deux tâches de revue ([`security-consistency-check`](../stages/construction/security-consistency-check.md), [`reviewer.md`](reviewer.md)) |

Règles :

- Les tâches de revue ont le même parent que les sous-issues de livrable : l'issue ADR sur impact structurant, sinon l'issue d'origine.
- Le titulaire clôt lui-même sa tâche à la remise. Sa clôture est le seul signal : aucune mention, aucun commentaire.
- Re-revue après correctifs : nouvelle étape, mêmes deux tâches.
- Plateforme sans cette primitive : halt-and-ask, jamais de contournement par mentions successives.

## Étiquette

| Primitive | Définition | Usage |
| --- | --- | --- |
| **Étiquette** | Marque nommée posée sur une issue, visible dans les listes. Facultative : sans cette primitive, ne rien poser | Étiquette `OpenSpec` : toute issue confiée à l'OpenSpec Expert |

Règles :

- Posée par le premier qui agit, le coordinateur à la délégation ou l'OpenSpec Expert en première action. Idempotente : une étiquette déjà posée n'est pas reposée.
- Plateforme sans cette primitive : ne rien poser, sans halt-and-ask.

## Multica : uniquement si la plateforme d'exécution est Multica

- **Étape** : option `--stage <N>` de `multica issue create`. Production = étape 1, revues = étape suivante, re-revue = étape d'après.
- **Démarrage** : une tâche assignée et créée en `todo` démarre son titulaire sans mention. Joindre le message `delegation` dès la création (`multica issue create --attachment`).
- **Clôture** : le titulaire passe sa tâche à `done` (`multica issue status <id> done`). `in_review` ne clôt pas et ne réveille personne.
- **Réveil** : natif, à la clôture de la dernière tâche de l'étape. Ne pas ajouter de règle `multica issue wakeup create --until-children-done` pour le même réveil.
- **Pièce jointe du rapport** : `multica issue comment add <sous-issue-id> --attachment <fichier> --content-file <ligne.md>`, sans lien de mention.
- **Étiquette** : `multica issue label add <issue-id> <label-id>`. Identifiant résolu par `multica label list --output json`, jamais deviné ; étiquette absente : `multica label create`.
