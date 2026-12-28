# Contrôle final d'un workflow

Après l'implémentation d'une modification, et avant le résumé pour l'accord de livraison. Un workflow à la fois. Périmètre : `core`, `homelab` et `matching-cv-ao`.

## Couche 1 : script

`python3 scripts/workflow_check.py <workflow> [--base REF] [--format json] [--reference RAPPORT]`. Bibliothèque standard, aucun réseau. Seule écriture : sans `decisions/index/`, l'index est reconstitué avant les contrôles. `--base` : référence git des fichiers modifiés (défaut `origin/main`).

| Contrôle | Nature | Verdict si écart |
| --- | --- | --- |
| `stage-lint` | `stage_lint.py` du workflow | ⛔ si le workflow est strict, sinon ⚠️ |
| `agents` | `validate_agents.py` (agents du workflow et communs) | ⛔ |
| `adr-index` | `adr_index.py check --portee <workflow>` : ADR du workflow et communes | ⛔ ; `indisponible` sans index local |
| `adr-liens` | `adr_links.py` : liens relatifs des ADR du workflow et communes, exemptions motivées dans `decisions/liens-exemptes.tsv` | ⛔ ; `indisponible` sans index ou si un fichier n'est pas analysable |
| `liens` | liens relatifs des `.md` du workflow | ⛔ |
| `fichiers-non-references` | agent, scope, protocole, sensor sans renvoi | ⚠️ |
| `cloisonnement` | chemin ou lien vers un autre workflow (hors `README` et mention du nom) | ⛔ |
| `securite` | clauses SG-1..6 et validation humaine présentes : ⛔. Secret possible, UUID figé, commande destructrice sans garde : ⚠️ | voir colonne nature |
| `redaction` | 500 lignes, mention de génération, lien d'ADR, vocabulaire de plateforme hors protocole de plateforme | ⚠️ |
| `adr-actives-concernees` | ADR actives qui touchent les fichiers modifiés (information pour les reviewers) | `indisponible` sans index ou sans base git |

Skills et plugins sont hors périmètre : le hook et la CI les valident à la modification.

**Indice de conformité** (indicatif) : graphe 35 % (`stage-lint`, `liens`, `fichiers-non-references`, `cloisonnement`), ADR 25 % (`adr-index`, `adr-liens`), agents 20 % (`agents`), rédaction 10 % (`redaction`), sécurité heuristique 10 % (`securite`). Un contrôle vaut 1 (✅), 0,5 (⚠️) ou 0 (⛔, `indisponible`). L'indice ne change ni le verdict ni le code retour ; aucun seuil. `--reference` : rapport `--format json` précédent du même workflow, pour l'évolution.

Code retour : 0 sans ⛔ ni indisponible ; 1 si ⛔ ; 2 si indisponible sans ⛔ ; 3 workflow inconnu. Un contrôle `indisponible` n'est jamais compté conforme : il bloque la livraison comme un ⛔, jusqu'à ce qu'il soit rétabli ou accepté explicitement par l'humain. Un fichier illisible rend le contrôle concerné `indisponible`.

Limites : les contrôles SG vérifient la présence de « SG-n » et de « validation humaine », pas leur sens (seule la revue de sécurité voit un affaiblissement). Les répertoires `tests` et les fichiers hors `.md`, `.json`, `.py` ne sont pas lus : à rouvrir à l'extension à `homelab` et `matching-cv-ao`. Sur un index reconstitué, les empreintes ne signalent aucun amendement non relu. Il ne lance aucune suite de tests : les tests d'un script modifié sont mis à jour et exécutés pendant la modification du workflow. Avant toute exécution en CI ou en hook : ne jamais le lancer avec des secrets sur du code de fork non revu (il lance les scripts de contrôle de l'arbre contrôlé).

Un écart connu et justifié se tolère par `tolerated` dans `stage-lint.json` (contrôles de stage) ; pour les autres contrôles, corriger ou présenter l'écart à l'humain.

## Couche 2 : revues indépendantes

Reviewer de cohérence (QA) et Reviewer de sécurité du workflow, en parallèle, une seule jointure. Aucun n'est l'auteur de la modification. Chaque reviewer reçoit : le rapport du script, la fiche de changement, l'ADR (`IMP-NNN`), les ADR actives concernées (`adr_index.py show <N> --sections decision,impl`) et la demande humaine brute.

- Cohérence : chaque `ACT-NNN` et `IMP-NNN` est implémenté ; aucune décision active n'est contredite ; la demande humaine est respectée ; structure, conflits, orphelins, conventions.
- Sécurité : garde-fous (validation humaine, aucune action à impact sans accord), secrets, exposition, plancher de sécurité intact, aucun affaiblissement d'un contrôle.

Bornes de revue :

- Le contrôle ne teste pas les tests : les reviewers lancent les seuls scripts de contrôle, aucune suite de tests.
- Chaque commande est limitée à **30 s** (`timeout 30 …`) ; un dépassement est un constat.
- Chaque écart est classé **bloquant** ou **mineur**. Bloquant : garde-fou affaibli, décision active ou demande humaine contredite, action prévue non réalisée. En cas de doute, bloquant.

Gabarit de verdict, un par reviewer :

```md
## Contrôle final : <cohérence | sécurité>
- Point : <ACT-NNN | IMP-NNN | ADR-NNNN | demande> — conforme | écart bloquant | écart mineur | non vérifiable — <motif en une phrase>
Verdict : conforme | écarts (bloquants : n, mineurs : m)
```

## Suite

- **Deux tours** de revue au plus sur les écarts mineurs : ensuite, les restants sont listés à l'humain, qui tranche, et ceux qu'il accepte figurent dans la demande de fusion.
- Un écart bloquant empêche la livraison, quel que soit le nombre de tours.
- Un ⛔, un `indisponible` non accepté ou un écart des revues à corriger : corriger, relancer le script, relancer les revues. Revue de cohérence : éléments listés et effets directs. Revue de sécurité : au minimum le diff entier des correctifs.
- Sans écart bloquant, les mineurs corrigés ou tranchés par l'humain : joindre le rapport du script et les verdicts au résumé des changements, puis demander l'accord de livraison.
- `non vérifiable` : le dire à l'humain avec le motif ; ne pas le présenter comme conforme.
