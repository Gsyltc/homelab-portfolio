# Contrôle final d'un workflow

Après l'implémentation d'une modification, et avant le résumé pour l'accord de livraison. Un workflow à la fois. Périmètre actuel : `core`. Extension à `homelab` (après correction des renvois vers `core/`) puis à `matching-cv-ao`.

## Couche 1 : script

`python3 scripts/workflow_check.py <workflow> [--base REF] [--format json] [--skip-tests]`. Lecture seule, bibliothèque standard, aucun réseau. `--base` : référence git des fichiers modifiés (défaut `origin/main`).

| Contrôle | Nature | Verdict si écart |
| --- | --- | --- |
| `stage-lint` | `stage_lint.py` du workflow | ⛔ si le workflow est strict, sinon ⚠️ |
| `agents` | `validate_agents.py` (agents du workflow et communs) | ⛔ |
| `adr-index` | `adr_index.py check` | ⛔ ; `indisponible` sans index local |
| `tests` | tests du workflow (`<workflow>/scripts/tests`, `scripts/tests/test_*<workflow>*.py`) et tests du script (`scripts/tests/test_workflow_check.py`) | ⛔ ; ⚠️ si aucun test |
| `liens` | liens relatifs des `.md` du workflow | ⛔ |
| `fichiers-non-references` | agent, scope, protocole, sensor sans renvoi | ⚠️ |
| `cloisonnement` | chemin ou lien vers un autre workflow (hors `README` et mention du nom) | ⛔ |
| `securite` | clauses SG-1..6 et validation humaine présentes : ⛔. Secret possible, UUID figé, commande destructrice sans garde : ⚠️ | voir colonne nature |
| `redaction` | 500 lignes, mention de génération, lien d'ADR, vocabulaire de plateforme hors protocole de plateforme | ⚠️ |
| `adr-actives-concernees` | ADR actives qui touchent les fichiers modifiés (information pour les reviewers) | `indisponible` sans index ou sans base git |

Code retour : 0 sans ⛔ ni indisponible ; 1 si ⛔ ; 2 si indisponible sans ⛔ ; 3 workflow inconnu. Un contrôle `indisponible` n'est jamais compté conforme : il bloque la livraison comme un ⛔, jusqu'à ce qu'il soit rétabli ou accepté explicitement par l'humain. Un fichier illisible rend le contrôle concerné `indisponible`.

Limites : les contrôles SG vérifient la présence de « SG-n » et de « validation humaine », pas leur sens (seule la revue de sécurité voit un affaiblissement). Les répertoires `tests` et les fichiers hors `.md`, `.json`, `.py` ne sont pas lus : à rouvrir à l'extension à `homelab` et `matching-cv-ao`. Le script n'écrit rien, hors cache d'exécution de Python. Avant toute exécution en CI ou en hook : ne jamais le lancer avec des secrets sur du code de fork non revu (il exécute les tests du workflow).

Un écart connu et justifié se tolère par `tolerated` dans `stage-lint.json` (contrôles de stage) ; pour les autres contrôles, corriger ou présenter l'écart à l'humain.

## Couche 2 : revues indépendantes

Reviewer de cohérence (QA) et Reviewer de sécurité du workflow, en parallèle, une seule jointure. Aucun n'est l'auteur de la modification. Chaque reviewer reçoit : le rapport du script, la fiche de changement, l'ADR (`IMP-NNN`), les ADR actives concernées (`adr_index.py show <N> --sections decision,impl`) et la demande humaine brute.

- Cohérence : chaque `ACT-NNN` et `IMP-NNN` est implémenté ; aucune décision active n'est contredite ; la demande humaine est respectée ; structure, conflits, orphelins, conventions.
- Sécurité : garde-fous (validation humaine, aucune action à impact sans accord), secrets, exposition, plancher de sécurité intact, aucun affaiblissement d'un contrôle.

Gabarit de verdict, un par reviewer :

```md
## Contrôle final : <cohérence | sécurité>
- Point : <ACT-NNN | IMP-NNN | ADR-NNNN | demande> — conforme | écart | non vérifiable — <motif en une phrase>
Verdict : conforme | écarts (n)
```

## Suite

- Un ⛔, un `indisponible` non accepté ou un écart des revues : corriger, relancer le script, relancer les revues. Revue de cohérence : éléments listés et effets directs. Revue de sécurité : au minimum le diff entier des correctifs.
- Sans écart bloquant : joindre le rapport du script et les verdicts au résumé des changements, puis demander l'accord de livraison.
- `non vérifiable` : le dire à l'humain avec le motif ; ne pas le présenter comme conforme.
