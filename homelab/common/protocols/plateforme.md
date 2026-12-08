# Protocole — plateforme d'exécution

Le workflow décrit des **primitives neutres**, valables sur toute plateforme d'agents collaboratifs. Ce document est le **seul endroit** qui nomme des mécanismes concrets. Les autres textes restent agnostiques et renvoient ici.

## Primitives neutres

| Primitive | Définition | Usage dans le workflow |
| --- | --- | --- |
| **Agent** | Fonction nommée, dotée d'un identifiant stable | Un agent = un rôle |
| **Déclenchement** | Un agent est réveillé par une **mention active** vers son identifiant — jamais par un simple texte | Délégation et retour A2A |
| **Piste d'audit** | Fil de commentaires de l'issue, jamais écrasé ni remplacé par un fichier | Traçabilité de chaque étape |
| **Gate humaine** | Point où l'humain décide (Keep / Modify / Redo, validation explicite) | Validation granulaire et livraison |
| **Statut** | État de l'issue : à faire, en cours, en revue, bloqué, terminé | Suivi visuel de l'avancement |
| **Pièce jointe** | Fichier attaché au fil, récupéré par un accès authentifié | Livrables et preuves |

**Règle** : aucun texte du workflow ne code en dur un nom d'outil, une syntaxe de lien ou une commande. Si la plateforme ne fournit pas une primitive, l'agent s'arrête et demande (halt-and-ask) au lieu de contourner.

## Multica — uniquement si la plateforme d'exécution est Multica

Cette section ne s'applique **que** sur **Multica**. Sur une autre plateforme, fournir un équivalent des primitives ci-dessus et ignorer ce paragraphe.

- **Mention d'agent** : `[@Label](mention://agent/<uuid>)` — lien actif qui déclenche le run. Ne jamais deviner un UUID : le résoudre via `multica agent list --output json` (champ `id`).
- **Mention d'humain** : `[@Nom](mention://member/<uuid>)`. Ne jamais deviner un UUID : le résoudre via `multica workspace member list --output json`.
- **Commentaires** : `multica issue comment add` (contenu via fichier, jamais inline pour un corps rédigé par l'agent).
- **Statut** : `multica issue status <id> <statut>`.
- **Pièces jointes** : récupérer via `multica attachment --help` ; ne jamais ouvrir directement une URL de ressource Multica.
- **Auto-mention interdite** : un agent ne se mentionne jamais lui-même avec un lien actif.
- **Notifications** : optionnelles, via la compétence `ntfy-notifications` du workspace.
