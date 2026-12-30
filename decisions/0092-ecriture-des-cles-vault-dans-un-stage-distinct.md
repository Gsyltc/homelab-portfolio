---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab, Tech Lead Homelab, Architecte de sécurité Homelab
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-13"
supersedes: ""
superseded_by: ""
---

# Écriture des clés Vault dans un stage distinct `vault-keys-write`

## Status

Accepted

## Date de création

2026-12-13

## Contexte

- **Problème** : `file-deposit` déplace les fichiers (Steps 1 à 4), puis écrit les clés Vault de la stack (Step 3 bis). Deux actions à impact, autorisées par deux décisions distinctes, partagent un même stage.
- **Technique** : l'[ADR-0091](0091-phase-deploiement-distincte-de-la-validation.md) place l'écriture Vault entre le dépôt et le lancement Kestra, sous `human_gate: none`, et renvoie l'extraction du stage à une décision distincte.
- **Technique** : dans `file-deposit`, `autorisation_ecriture_vault` est un `consumes` facultatif, car l'écriture est facultative (défaut « non »). La règle de Déploiement ne peut donc pas imposer cette autorisation au stage.
- **Technique** : l'écriture est encadrée par l'[ADR-0057](0057-ecriture-cles-vault-nouvelle-stack.md) : création seule, identité d'écriture dédiée, aucune valeur dans les traces, token révoqué en fin d'opération. Aucun artefact ne matérialise qu'elle a eu lieu.
- **Métier** : l'écriture est indépendante du lancement Kestra ; le dépôt a lieu sur toute validation, l'écriture seulement sur « oui » explicite.
- **Tension** : un stage par action à impact ⇄ une fiche, un artefact et des renvois de plus à maintenir.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Un stage porte une seule action à impact, avec une seule autorisation | must (3) |
| CRI-002 | Aucune écriture Vault sans autorisation explicite, imposée par le lint | must (3) |
| CRI-003 | Garde-fous de l'ADR-0057 inchangés | must (3) |
| CRI-004 | Ordre dépôt → Vault → Kestra lisible dans `requires_stage` | should (2) |
| CRI-005 | Peu de fiches et de renvois à maintenir | should (2) |

## Décision

Extraire le Step 3 bis de `file-deposit` dans un stage `vault-keys-write` de la phase Déploiement. Une action à impact, une autorisation, un stage : l'ordre et l'autorisation deviennent contrôlables par le graphe et par le lint.

1. **Stage** : `vault-keys-write`, phase `deploiement`, exécution conditionnelle à `autorisation_ecriture_vault`, `lead_agent` Tech Lead Homelab (seul agent écrivant), `human_gate: none`, mêmes scopes que `file-deposit`.
2. **Dépendances** : `requires_stage: [human-granular-validation, file-deposit]`. `consumes` : `autorisation_ecriture_vault` et `depot_fichiers_confirme`, tous deux `required: true`. `produces` : `cles_vault_ecrites`.
3. **Contenu repris** de `file-deposit`, sans changement de règle :
   - Step 1 : sans autorisation, ou liste `vault` modifiée depuis le « oui », rien n'est écrit et l'exécution s'arrête.
   - Step 2 : contrôles en lecture seule rejoués (`required-parameters` sur la forme de la liste `vault`, validation du nom de stack et des clés).
   - Step 3 : écriture en création seule, selon la catégorie `generable`, `variable` ou `humain` (ADR-0057).
   - Step 4 : trace par clé (nom et statut, jamais une valeur), token révoqué, puis `vault-secret-exists` (existence seule).
4. **`file-deposit`** : ne garde que le déplacement et la vérification des fichiers. Il perd le Step 3 bis et les sensors `required-parameters` et `vault-secret-exists`. Il garde `autorisation_ecriture_vault` en `consumes` facultatif : avec l'autorisation, son nettoyage conserve `parametres.json` (liste `vault`, sans valeur) ; `vault-keys-write` le lit puis supprime le répertoire de relecture.
5. **Chaîne** : `kestra-deployment` et `closure` requièrent `vault-keys-write`. `kestra-deployment` consomme `cles_vault_ecrites` en `required: false`, l'écriture restant facultative.
6. **Inchangé** : la décision 3 de `human-granular-validation` (même question, défaut « non », absence de réponse = non), les garde-fous de l'ADR-0057, et l'écriture de `VERSION` du parcours `service-version-update`.

Hors périmètre, traité par des décisions distinctes : détail des dépendances de `closure` par voie, frontières de `gates.md`, accord de lancement de `kestra-deployment`, découpe du parcours `service-version-update`.

## Conséquences

### Positives

- **POS-001** : `file-deposit` ne fait que déplacer et vérifier des fichiers. Le dépôt s'exécute sans écriture Vault.
- **POS-002** : l'écriture Vault ne s'exécute que sur son autorisation. Le lint impose `required: true` sur le `consumes`, comme pour les autres stages de Déploiement.
- **POS-003** : `cles_vault_ecrites` matérialise l'écriture. L'ordre dépôt → Vault → Kestra se lit dans `requires_stage`.
- **POS-004** : une écriture en échec se relance seule, sans rejouer le déplacement des fichiers.

### Négatives

- **NEG-001** : une fiche et un artefact de plus. `conductor`, `human-granular-validation`, `kestra-deployment`, `closure` et la référence de la skill `homelab-vault-access` citent `file-deposit` Step 3 bis. *Mitigation* : `stage_lint.py` en mode strict et recherche d'occurrences en fin de mise en œuvre (IMP-005).
- **NEG-002** : un échec d'écriture après le dépôt laisse un état partiel : fichiers déposés, clés absentes. *Mitigation* : le stage s'arrête sans rattrapage automatique, trace le statut `échec` par clé, et `vault-placeholder-absent` bloque le lancement Kestra tant que des clés manquent.
- **NEG-003** : le répertoire de relecture survit au dépôt tant que l'écriture n'est pas faite, avec `parametres.json` seul. Sur échec d'écriture, il est conservé et signalé.
- **NEG-004** : `kestra-deployment` et `closure` requièrent un stage conditionnel de plus. Leur dépendance par voie reste à traiter par la décision sur les voies exclusives.

## Alternatives étudiées

### ALT-001 - Garder l'écriture dans `file-deposit` et renommer le stage

Un stage unique (par exemple `deposit-and-vault`) porte le dépôt et l'écriture.

**Raison du rejet** : deux actions à impact et deux autorisations restent dans un stage. L'autorisation d'écriture reste facultative, donc non imposée par le lint, et l'ordre dépôt → Vault est interne au stage.

### ALT-002 - Écrire les clés dans `kestra-deployment`

L'écriture devient un step préalable du stage de lancement.

**Raison du rejet** : l'écriture est indépendante du lancement et a lieu sans intention de déployer. Le stage cumule alors une écriture sous `none` et un lancement sous `explicit`.

| Critère | Poids | Référence | ALT-001 | ALT-002 |
| --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | −3 | −3 |
| CRI-002 | 3 | 0 | −3 | −3 |
| CRI-003 | 3 | 0 | 0 | 0 |
| CRI-004 | 2 | 0 | −2 | −2 |
| CRI-005 | 2 | 0 | +2 | +2 |
| **Total** | | **0** | **−6** | **−6** |

La référence est la décision retenue.

## Notes d'implémentation

À réaliser seulement après acceptation de l'ADR.

- **IMP-001** : créer `homelab/common/stages/deploiement/vault-keys-write.md` selon la décision, avec les sensors `required-parameters` et `vault-secret-exists` et le nettoyage du répertoire de relecture en dernier step.
- **IMP-002** : `file-deposit` : retirer le Step 3 bis et les deux sensors ; adapter le nettoyage (Step 4) à la présence de `autorisation_ecriture_vault` ; renvoyer vers `vault-keys-write`.
- **IMP-003** : `human-granular-validation` : renvoi de la décision 3 vers `vault-keys-write`. `kestra-deployment` : `requires_stage`, `consumes` `cles_vault_ecrites`, pré-requis amont (Step 0 bis). `closure` : `requires_stage`.
- **IMP-004** : `conductor` (tableau des phases et diagramme), référence `ecrire-cles-nouvelle-stack.md` de la skill `homelab-vault-access`, `CHANGELOG.md`.
- **IMP-005** : `stage_lint.py --workflow homelab --strict` et tests sans écart ; rechercher les renvois à `Step 3 bis` de `file-deposit`.

## Historique des amendements

- 2026-12-13 : NEG-003 amendée. `file-deposit` supprime tout sauf `parametres.json` avec ou sans écriture Vault ; `vault-keys-write` ne supprime plus le répertoire, que `closure` supprime après le contrôle final ([ADR-0100](0100-cycle-de-vie-repertoire-de-relecture-parametres-conserve.md)).
- 2026-12-14 : la clé de version n'est plus écrite par `vault-keys-write` mais par le stage `version-key-write`, sans autorisation propre ([ADR-0111](0111-version-image-placeholder-et-ecriture-cle-version.md)). La décision 3 de la validation humaine l'exclut de la liste montrée.
- 2026-12-14 : un stage `remote-push` suit `vault-keys-write` et `version-key-write` et précède `kestra-deployment`, qui le citent dans leur voie standard ([ADR-0112](0112-push-distant-apres-depot-des-fichiers-homelab.md)).

- **2026-12-30** : remplacement partiel par [ADR-0166](0166-homelab-options-de-validation-nommees.md). Est remplacée : la proposition par défaut « non » de la décision 3. La proposition est « oui », `Rejeter` vaut « non ». L'absence de réponse vaut toujours « non ».

## Références

- **REF-001** : [ADR-0091 - Phase Déploiement distincte de la Validation](0091-phase-deploiement-distincte-de-la-validation.md)
- **REF-002** : [ADR-0087 - `human_gate` décrit la sollicitation émise par le stage](0087-human-gate-sollicitation-emise.md)
- **REF-003** : [ADR-0057 - Écriture des clés Vault d'une nouvelle stack, y compris les clés humain](0057-ecriture-cles-vault-nouvelle-stack.md)
- **REF-004** : [ADR-0058 - Blocage du déploiement tant que des valeurs provisoires subsistent](0058-blocage-deploiement-valeurs-provisoires.md)
