---
auteurs: Sylvain Goubaud
parties_prenantes: ""
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-19"
supersedes: ""
superseded_by: ""
---

# Contrôle final de workflow : script de contrôle et revues indépendantes de cohérence et de sécurité

## Status

Accepted

## Date de création

2026-12-19

## Contexte

- **Problème** : après la modification d'un workflow, rien ne contrôle l'ensemble du workflow. Les contrôles existants portent sur les fichiers indexés pour un commit ; aucun ne vérifie la sécurité des instructions, ni le respect des décisions passées et de la demande initiale.
- **Technique** : `stage_lint`, `validate_agents`, `validate_skills` et `adr_index.py check` existent, avec un hook `pre-commit` limité aux fichiers touchés. `core` est déjà en mode strict dans `stage_lint`. Aucune commande unique n'enchaîne ces contrôles sur un workflow entier.
- **Technique** : les renvois entre workflows ne sont contrôlés nulle part en dehors des fiches de stage. Le workflow `homelab` renvoie vers 12 fichiers de `core/` ; `core` ne renvoie vers aucun autre workflow.
- **Sécurité** : le plancher de sécurité exige qu'aucun script ne remplace une revue de sécurité indépendante. Un contrôle de sécurité par script est heuristique.
- **Métier** : l'humain veut un contrôle final utilisable, qui respecte les demandes passées, avec des écarts qui bloquent la livraison.
- **Tension** : contrôle exhaustif et reproductible ⇄ jugement indépendant, plus coûteux, nécessaire pour la sécurité et les décisions passées.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Revue de sécurité indépendante, jamais remplacée par un script | must |
| CRI-002 | Contrôle reproductible sur l'ensemble du workflow | must |
| CRI-003 | Respect des décisions passées et de la demande initiale vérifié | should |
| CRI-004 | Contrôles existants réutilisés, sans duplication | should |
| CRI-005 | Nombre de réveils d'agents limité | could |
| CRI-006 | Faux positifs mesurés avant un blocage étendu | should |

## Décision

Le contrôle final d'un workflow se fait en deux couches, après l'implémentation et avant la livraison. Un workflow à la fois, `core` en premier.

1. **Couche 1, script** `scripts/workflow_check.py <workflow>` :
   - Lecture seule, bibliothèque standard, aucune écriture ni réseau.
   - Enchaîne `stage_lint`, `validate_agents`, `adr_index.py check` et les tests du workflow.
   - Ajoute : liens relatifs cassés ; agent, scope, protocole ou sensor non référencé ; conducteur à jour ; cloisonnement (chemin ou lien vers un autre workflow, hors simple mention du nom) ; sécurité heuristique (secrets, UUID figé, commande destructrice sans garde, clauses de sécurité et garde-fou de validation humaine présents) ; règles de rédaction mécanisables (longueur, lien d'ADR, mention de génération, vocabulaire de plateforme) ; liste des ADR actives qui touchent les fichiers modifiés.
   - Verdicts ✅, ⚠️, ⛔ ou `indisponible`. Un contrôle qui ne peut pas s'exécuter n'est jamais compté ✅. Code retour non nul sur ⛔.
2. **Couche 2, deux revues indépendantes**, par le Reviewer de cohérence (QA) et le Reviewer de sécurité du workflow :
   - Aucun des deux n'est l'auteur de la modification ; ils travaillent en parallèle, avec une seule jointure.
   - Ils relisent le rapport du script, les actions prévues, l'ADR, les ADR actives concernées et la demande humaine brute.
   - Verdict par point et par reviewer : conforme, écart, non vérifiable.
3. **Écart bloquant** : un ⛔ du script ou un écart des revues bloque la livraison jusqu'à correction. Un ⚠️ est signalé sans bloquer. Les contrôles heuristiques de sécurité démarrent en ⚠️ tant que leurs faux positifs ne sont pas mesurés.
4. **Plancher** : aucun script ne remplace ni ne conditionne la revue de sécurité.
5. **Périmètre** : `core` d'abord. `homelab` et `matching-cv-ao` ensuite. Au passage à `homelab`, les 12 renvois vers `core/` sont des écarts à corriger.
6. **Différé** : exécution en CI et dans le hook `pre-commit`.

## Conséquences

### Positives

- **POS-001** : un point d'entrée unique, reproductible, sur l'ensemble d'un workflow.
- **POS-002** : les contrôles existants sont réutilisés, sans duplication ni modification.
- **POS-003** : le déterministe (script) et le jugement (revues) sont séparés ; la revue de sécurité reste indépendante.
- **POS-004** : les ADR actives et la demande brute sont relues à chaque modification.
- **POS-005** : les renvois entre workflows deviennent détectables.

### Négatives

- **NEG-001** : les contrôles heuristiques de sécurité produisent des faux positifs.
  - Mitigation : motifs ciblés ; démarrage en ⚠️ ; écart toléré avec motif écrit.
- **NEG-002** : deux revues allongent la fin de la modification.
  - Mitigation : exécution en parallèle ; revue centrée sur les fichiers modifiés et leurs voisins directs.
- **NEG-003** : au passage à `homelab`, retirer les renvois vers `core/` fait perdre la mention de fichier miroir.
  - Mitigation : le contenu reste porté par chaque fichier `homelab` ; relu par le Reviewer de cohérence.
- **NEG-004** : le respect des décisions passées dépend du jugement du reviewer.
  - Mitigation : le script fournit la liste des ADR actives concernées ; le verdict « non vérifiable » est admis.
- **NEG-005** : sans CI ni hook, le contrôle repose sur la discipline de la procédure de modification.

## Alternatives étudiées

### ALT-001 - Statu quo

Conserver les contrôles dispersés, sans point d'entrée ni revue de fin.

**Raison du rejet** : aucun contrôle de l'ensemble du workflow, de sa sécurité, ni du respect des décisions passées.

### ALT-002 - Script seul

Un script de contrôle, sans revue indépendante.

**Raison du rejet** : un script ne remplace pas la revue de sécurité et ne juge ni la cohérence de fond ni les décisions passées.

### ALT-003 - Revues seules

Deux revues indépendantes, sans script.

**Raison du rejet** : un reviewer relit le workflow sans contrôle reproductible et refait à la main des vérifications mécaniques déjà outillées.

### ALT-004 - Script et revues, avec exécution immédiate en CI et en hook

Même décision, branchée d'emblée en CI et dans le hook `pre-commit`.

**Raison du rejet** : les faux positifs ne sont pas encore mesurés. Reporté après une période d'usage sur `core`.

Comparaison (référence : la décision retenue, notes −1 / 0 / +1 multipliées par le poids) :

| Critère | Poids | Référence | ALT-001 | ALT-002 | ALT-003 | ALT-004 |
| --- | --- | --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | −3 | −3 | 0 | 0 |
| CRI-002 | 3 | 0 | −3 | 0 | −3 | 0 |
| CRI-003 | 2 | 0 | −2 | −2 | 0 | 0 |
| CRI-004 | 1 | 0 | 0 | 0 | −1 | 0 |
| CRI-005 | 1 | 0 | +1 | +1 | −1 | 0 |
| CRI-006 | 2 | 0 | 0 | 0 | 0 | −2 |
| **Total** | | **0** | **−7** | **−4** | **−5** | **−2** |

## Notes d'implémentation

- **IMP-001** : créer `scripts/workflow_check.py` : paramètre `<workflow>`, lecture seule, bibliothèque standard, verdicts ✅ ⚠️ ⛔ `indisponible`, code retour non nul sur ⛔. Appeler `stage_lint`, `validate_agents` et `adr_index.py check` plutôt que les réimplémenter.
- **IMP-002** : contrôles de structure et de complétude : liens relatifs de tous les `.md` du workflow ; fichiers non référencés ; conducteur à jour ; tests du workflow.
- **IMP-003** : contrôle de cloisonnement : signaler les chemins et liens vers un autre workflow, pas la simple mention de son nom. Sur `core`, aucun renvoi à corriger à ce jour.
- **IMP-004** : contrôles de sécurité heuristiques (secrets, UUID figé, commande destructrice sans garde, clauses de sécurité, garde-fou de validation humaine) et règles de rédaction mécanisables, d'abord en ⚠️.
- **IMP-005** : liste des ADR actives qui touchent les fichiers modifiés, par la présélection de `adr_index.py` (composants).
- **IMP-006** : tests dans `scripts/tests/test_workflow_check.py` : un cas par contrôle, un workflow sain, un workflow dégradé.
- **IMP-007** : ajouter à la procédure de modification d'un workflow l'étape de contrôle final après l'implémentation et avant le résumé pour l'accord de livraison : rapport du script, puis deux revues indépendantes en parallèle avec une seule jointure ; rapport joint au résumé. Détail des contrôles et gabarit de rapport de revue dans un fichier de référence.
- **IMP-008** : documenter la commande dans `CONTRIBUTING.md` ; ajouter une entrée `CHANGELOG` ; valider les skills modifiées avec `scripts/validate_skills.sh`.
- **IMP-009** : extension à `homelab` : corriger les 12 renvois vers `core/`, puis étendre le script. Extension à `matching-cv-ao` ensuite. Un reviewer propre à `homelab` est à définir.
- **IMP-010** : critère de réussite : `python3 scripts/workflow_check.py core` sans ⛔ sur l'état actuel, tests verts, et un cas dégradé détecté par chaque contrôle.

## Historique des amendements

- 2026-12-20 — Un contrôle `indisponible` bloque la livraison comme un ⛔ (code retour 2), jusqu'à ce qu'il soit rétabli ou accepté explicitement par l'humain. Un fichier illisible rend le contrôle concerné `indisponible`. La re-revue de sécurité couvre au minimum le diff entier des correctifs.
- 2026-12-27 — Remplacé en partie par [ADR-0149](0149-revues-de-controle-final-bornees.md) : un écart de revue mineur ne bloque plus la livraison au-delà de deux tours ; l'humain tranche.
- 2026-12-27 — Remplacé en partie par [ADR-0147](0147-controle-unique-des-workflows-et-indice-de-conformite.md) : le contrôle final n'exécute plus les tests du workflow, et le script reconstitue l'index local des ADR quand il est absent.

## Références

- **REF-001** : [ADR-0117 - Contrôle final unique et revues d'ADR sans gate, porteuses de notes d'implémentation](0117-controle-final-unique-et-revue-securite-adaptee-des-adr.md) — complète
- **REF-002** : [ADR-0132 - Qualification obligatoire des relations entre ADR : remplacement, amendement, complément](0132-qualification-des-relations-entre-adr-remplacement-amendement-complement.md) — dépend de
- **REF-003** : [ADR-0098 - Voies exclusives : `requires_stage_any_of`](0098-voies-exclusives-requires-stage-any-of.md) — dépend de
- **REF-004** : [ADR Template de Michael Nygard](https://github.com/joelparkerhenderson/architecture-decision-record)
