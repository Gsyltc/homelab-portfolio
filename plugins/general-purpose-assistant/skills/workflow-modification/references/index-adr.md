# Index local des ADR

## Modèle

- Un fichier par ADR : `decisions/index/NNNN.json` (`NNNN-<slug>.json` quand un numéro est porté par plusieurs ADR). Ignoré par git.
- Champs rédigés : `portee`, `composants` (chemins ou globs), `mots_cles` (3 à 6), `resume` (une phrase), `empreinte`.
- Titre, statut, `supersedes` / `superseded_by` et date sont lus dans l'ADR à chaque requête, jamais stockés.
- `empreinte` : hachage de `Contexte`, `Décision`, `Notes d'implémentation`, `Historique des amendements`. Le statut est exclu.
- Une ADR est un `decisions/NNNN-*.md` qui porte une section `## Status`. Les autres fichiers sont ignorés.

## Contrôle (`check`)

Échoue si : ADR sans entrée, entrée orpheline, `A_COMPLETER` restant, empreinte périmée, `portee` invalide, `composants` et `mots_cles` vides, référence `supersedes` inexistante, ADR `Superseded` sans `superseded_by` ni remplaçante, `superseded_by` dont la cible ne cite pas l'ADR dans `supersedes`.

Échoue aussi quand une ADR créée à partir du 2026-12-20 cite, dans `Références`, une ADR active sans type de relation après le lien (`remplace`, `complète`, `dépend de`). Une ADR remplacée en partie (restée `Accepted`, citée par `supersedes` d'une autre) n'est pas une erreur.

## Ajout d'une ADR (`add`)

Crée l'entrée, puis liste les ADR actives à qualifier : citées par la nouvelle ADR (ou déclarées dans `supersedes`) et celles qui partagent un composant (10 au plus). Suggestion seulement : le verdict (remplace, amende, complète, dépend de) est validé par l'humain avec la fiche.

## Reconstituer un index (clone neuf)

`python3 plugins/architecture-assistant/skills/create-architecture-decision-record/scripts/adr_index.py reconstituer` crée toutes les entrées sans saisie (`resume` = titre) ; `workflow_check.py` le lance quand l'index est absent. Pour une présélection précise, rédiger ensuite les entrées :

1. Créer les entrées amorcées (portée et composants déduits des chemins cités) :
   `for f in decisions/[0-9]*.md; do python3 plugins/architecture-assistant/skills/create-architecture-decision-record/scripts/adr_index.py add "$f"; done`
   Un fichier sans `## Status` est refusé : l'ignorer. Un numéro partagé par deux ADR se désigne par le nom de fichier.
2. Pour chaque entrée, lire seulement le début de l'ADR (`show <N> --sections contexte,decision`), puis renseigner `resume` et `mots_cles`. Vérifier `portee` (`hors-workflow` quand aucun chemin de workflow n'est cité) et `composants`.
3. `python3 plugins/architecture-assistant/skills/create-architecture-decision-record/scripts/adr_index.py check` doit passer.

Coût indicatif : ~40 k tokens pour l'ensemble de l'index. Pour une seule ADR : ~150 à 250 tokens.

## Qualité des entrées

- Mots-clés : termes que l'humain emploiera pour la demande (ex. `hook`, `gate`, `scoring`), pas des paraphrases du titre.
- `composants` : chemins touchés par la décision. Une entrée trop vague fait manquer l'ADR ; vérifier le compteur de rejets d'une présélection.
