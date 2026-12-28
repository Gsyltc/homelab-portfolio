---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab, Tech Lead Homelab, Experte d'archivage
accepte_par: sylvain.rodgers
accepte_le: "2026-12-14"
supersedes: ""
superseded_by: ""
---

# Push vers le dépôt distant après le dépôt des fichiers (Homelab)

## Status

Accepted

## Date de création

2026-12-14

## Contexte

- **Problème** : `file-deposit` déplace les livrables dans `${WORK_DIRECTORY}` et s'arrête. Rien ne les publie vers le dépôt distant (GitLab) du répertoire de travail.
- **Technique** : une action à impact a une autorisation consommée en `required: true`, dans un stage de la phase Déploiement ([ADR-0091](0091-phase-deploiement-distincte-de-la-validation.md), [ADR-0087](0087-human-gate-sollicitation-emise.md)). `vault-keys-write` a été extrait de `file-deposit` pour cette raison ([ADR-0092](0092-ecriture-des-cles-vault-dans-un-stage-distinct.md)).
- **Technique** : l'autorisation de dépôt (`autorisation_depot`) est recueillie à la décision 2 du message de validation finale. Les chemins de destination y sont montrés.
- **Technique** : l'Experte d'archivage porte la capacité de mise à disposition par Git (skill `git-delivery`, forge détectée par `.git/config`, push de fichiers sur une nouvelle branche d'un dépôt externe). Elle ne décide ni de l'opportunité du push ni de la branche.
- **Technique** : `.a-valider/` reste hors git ([ADR-0100](0100-cycle-de-vie-repertoire-de-relecture-parametres-conserve.md)). Le répertoire de travail est un checkout partagé, qui peut contenir des changements étrangers.
- **Métier** : les clés Vault sont écrites avant toute publication. Un échec de push doit prévenir l'humain sans arrêter le déploiement.
- **Tension** : une autorisation par action ⇄ ne pas alourdir un message de validation déjà chargé.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Aucun push sans accord humain explicite | must |
| CRI-002 | Seuls les fichiers déposés sont publiés, jamais `.a-valider/` ni un secret | must |
| CRI-003 | Jamais de push sur `main` / `master`, jamais de force push, fusion humaine | must |
| CRI-004 | Ordre : dépôt, écritures Vault, puis push | must |
| CRI-005 | Un échec de push prévient l'humain sans bloquer l'issue | must |
| CRI-006 | Un message de validation sans question supplémentaire | should |
| CRI-007 | Une action à impact, un stage (ADR-0092) | should |

## Décision

Un stage `remote-push` de la phase Déploiement publie sur le dépôt distant les fichiers déposés, sur l'autorisation de dépôt existante, par délégation à l'Experte d'archivage.

1. **Stage** : `remote-push`, phase `deploiement`, exécution conditionnelle à `autorisation_depot`, `lead_agent` Tech Lead Homelab, `support_agents` Experte d'archivage, `mode: subagent`, `human_gate: none`, mêmes scopes que `file-deposit`. Il produit `push_distant_confirme`.
2. **Autorisation** : `autorisation_depot` (décision 2 de `human-granular-validation`) couvre le dépôt et le push. Aucune décision ni aucun artefact d'autorisation de plus. Le message de la décision 2 montre, avec les chemins de destination, le dépôt distant, la branche et la mention du push. Sans autorisation, ou liste ou branche modifiée après l'accord, rien n'est poussé.
3. **Ordre** : `file-deposit`, puis `vault-keys-write` (si autorisé), puis `version-key-write`, puis `remote-push`, puis `kestra-deployment`.
4. **Délégation** : le Tech Lead résout l'Experte d'archivage dans l'annuaire et lui transmet des paramètres déjà résolus : fichiers déposés avec leur chemin relatif, dépôt distant, branche de base, nom de la branche à créer, accord, message de commit. Elle exécute (skill `git-delivery`, mode dépôt externe) et remonte forge, dépôt, branche, hash du commit et `sha256` des fichiers. Le Tech Lead les consigne sur l'issue.
5. **Branche** : une branche dédiée par issue, nouvelle, dont le nom suit la convention du dépôt et contient l'identifiant de l'issue et la stack. Push seul : aucune PR / MR, aucune fusion. Jamais de push sur la branche par défaut, jamais de force push.
6. **Périmètre** : les seuls fichiers déposés par `file-deposit` (compose, `config.tfvars`). Jamais `.a-valider/` ni `parametres.json`. Avant le push, le Tech Lead vérifie que les `sha256` des fichiers correspondent à la version validée et que `plaintext-secret` n'a pas d'écart.
7. **Échec** : un push impossible (authentification, base absente, branche existante, outil manquant) n'arrête pas l'issue. Le Tech Lead prévient l'humain par un commentaire (cause factuelle, aucun secret), les fichiers déposés restent en place et le flux continue vers `kestra-deployment`. Le récapitulatif de `closure` indique « non poussé ».
8. **Gates** : `push_distant_confirme` n'est requis par aucune frontière : l'échec du push ne doit pas bloquer. `closure` consomme `push_distant_confirme` en `required: false`.
9. **Hors périmètre** : voies `service-version-update`, n8n et Home Assistant (aucun fichier déposé). Création d'une PR / MR. Lecture du remote par le flux Kestra.

## Conséquences

### Positives

- **POS-001** : les livrables validés sont publiés sans geste manuel, sur une branche que l'humain relit et fusionne.
- **POS-002** : aucune question de plus dans la validation finale.
- **POS-003** : la capacité Git reste chez l'Experte d'archivage. Le Tech Lead garde la décision.
- **POS-004** : les clés Vault sont écrites avant toute publication.
- **POS-005** : le lint impose l'ordre par `requires_stage` et `consumes`.

### Négatives

- **NEG-001** : une autorisation couvre deux actions, ce qui déroge à « une action, une autorisation » (ADR-0091, ADR-0092).
  - Mitigation : la décision 2 nomme le push, le dépôt distant et la branche. Une modification de l'un d'eux annule l'accord.
- **NEG-002** : un push en échec laisse le dépôt distant en retard sur `${WORK_DIRECTORY}` pendant que Kestra continue.
  - Mitigation : avertissement immédiat, mention dans le récapitulatif de clôture.
- **NEG-003** : publication sur un remote partagé, difficile à annuler.
  - Mitigation : branche dédiée, jamais de force push ni de fusion, fichiers contrôlés avant le push.
- **NEG-004** : une délégation de plus (accusé de déclenchement à contrôler).
  - Mitigation : protocole de délégation existant.
- **NEG-005** : le flux Kestra peut lire le remote sur une branche précise ; une branche dédiée ne le met pas à jour.
  - Mitigation : hors périmètre, à traiter par une décision distincte si le besoin se confirme.

## Alternatives étudiées

### ALT-001 - Étendre `file-deposit` au push

Le stage dépose puis publie.

**Raison du rejet** : le push dépend des écritures Vault, qui suivent le dépôt. Un seul stage ne peut pas encadrer cet ordre.

### ALT-002 - Autorisation distincte (décision 5, `autorisation_push_distant`)

Une décision à part, défaut « non ».

**Raison du rejet** : demande humaine explicite de réutiliser l'autorisation de dépôt. Coût : NEG-001.

### ALT-003 - Push bloquant en cas d'échec

L'issue passe en bloqué tant que le push échoue.

**Raison du rejet** : demande humaine explicite de prévenir sans bloquer.

### ALT-004 - Le Tech Lead exécute lui-même le push

**Raison du rejet** : la capacité Git et ses garde-fous (stage explicite, clone isolé, `sha256`) sont portés par l'Experte d'archivage.

| Critère | Poids | Référence | ALT-001 | ALT-002 | ALT-003 | ALT-004 |
| --- | --- | --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | 0 | +1 | 0 | 0 |
| CRI-004 | 3 | 0 | −3 | 0 | 0 | 0 |
| CRI-005 | 3 | 0 | 0 | 0 | −3 | 0 |
| CRI-006 | 2 | 0 | 0 | −2 | 0 | 0 |
| CRI-007 | 2 | 0 | −2 | 0 | 0 | 0 |
| **Total** | | **0** | **−5** | **−1** | **−3** | **0** |

La référence est la décision retenue. ALT-004 égale la référence sur le total mais affaiblit les garde-fous Git (hors critères chiffrés).

## Notes d'implémentation

À réaliser seulement après acceptation de l'ADR.

- **IMP-001** : créer `homelab/common/stages/deploiement/remote-push.md` (Steps : contrôles préalables, délégation, remontée, échec). `requires_stage: [file-deposit]`, `consumes` `autorisation_depot` et `depot_fichiers_confirme` en `required: true`. Sensors `workspace-resolved`, `plaintext-secret`.
- **IMP-002** : `human-granular-validation` décision 2 : montrer dépôt distant, branche et push. `file-deposit` : renvoi vers `remote-push`.
- **IMP-003** : `kestra-deployment` (ordre, Step 0 bis, `consumes` `push_distant_confirme` en `required: false`) et `closure` (`consumes`, récapitulatif « poussé / non poussé »). `requires_stage_any_of` de la voie `standard`.
- **IMP-004** : `homelab/agents/README.md` et `homelab/common/protocols/plateforme.md` : rôle « Experte d'archivage » et correspondance avec l'agent du workspace. `conductor.md`, `homelab/rules/phases/deploiement.md`.
- **IMP-005** : ne pas modifier `gates.md` ni `sensor.py` (aucun artefact requis). Vérifier que le lint accepte un artefact produit non requis.
- **IMP-006** : `CHANGELOG.md`, guide d'utilisation `homelab`, version du plugin si concerné.
- **IMP-007** : `stage_lint.py --workflow homelab --strict`, `validate_agents.py` et tests sans écart.
- **IMP-008** : à l'acceptation, amender l'ADR-0092 et l'ADR-0100 (historique) avec un renvoi vers cette décision.

## Historique des amendements

- 2026-12-24 : remplacement partiel par [ADR-0137](0137-creation-de-mr-fusion-humaine-et-alignement-local.md) (HOM-569) — la décision 5 (`push seul`, aucune PR / MR) et la décision 9 (création de PR / MR hors périmètre) sont remplacées : à la gate, proposition par défaut ✅ `Commit + Push + PR/MR`, Redo `Commit seul`, Modify libre, fusion toujours soumise à une seconde approbation humaine explicite, alignement local non destructif sur `master` après confirmation du merge. Les décisions 1 à 4 et 6 à 8 restent en vigueur.
- 2026-12-28 : remplacement partiel par [ADR-0161](0161-homelab-lint-des-fichiers-avant-la-livraison-git.md) — les décisions 6 et 7 sont complétées et remplacées en partie : la version publiée peut différer de la version validée par la seule forme ; un hook Git en échec donne lieu à un renvoi au producteur puis à une notification.

## Références

- **REF-001** : [ADR-0087 - `human_gate` décrit la sollicitation émise par le stage](0087-human-gate-sollicitation-emise.md)
- **REF-002** : [ADR-0091 - Phase Déploiement distincte de la Validation](0091-phase-deploiement-distincte-de-la-validation.md)
- **REF-003** : [ADR-0092 - Écriture des clés Vault dans un stage distinct](0092-ecriture-des-cles-vault-dans-un-stage-distinct.md)
- **REF-004** : [ADR-0100 - Cycle de vie du répertoire de relecture](0100-cycle-de-vie-repertoire-de-relecture-parametres-conserve.md)
- **REF-005** : [ADR-0111 - Version d'image en placeholder et écriture de la clé de version](0111-version-image-placeholder-et-ecriture-cle-version.md)
