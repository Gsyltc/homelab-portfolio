---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab, Tech Lead Homelab, Spécialiste Docker, Architecte de sécurité Homelab
accepte_par: sylvain.rodgers
accepte_le: "2026-12-14"
supersedes: ""
superseded_by: ""
---

# Version d'image en placeholder `${VERSION}` et écriture de la clé de version dans Vault

## Status

Accepted

## Date de création

2026-12-14

## Contexte

- **Problème** : le compose produit porte le tag d'image réel. Changer de version impose de modifier et redéposer le compose, alors que le parcours `service-version-update` ne modifie qu'une clé Vault.
- **Technique** : `VERSION` (ou `VERSION_<NOM_DU_SERVICE>`) est déjà la clé de version du montage `env_variables/data/<service>` ([ADR-0044](0044-parcours-service-version-update-gate-leger-unique-ecriture-vault-version.md)). Le compose du parcours est décrit avec `${VERSION:-<défaut>}`, qui embarque une version réelle.
- **Technique** : aucun stage de Cadrage ne consigne la version. Le Spécialiste Docker la choisit en Production, et elle n'existe que dans le compose.
- **Technique** : `parametres.json` ne porte aucune valeur ([ADR-0057](0057-ecriture-cles-vault-nouvelle-stack.md)). `vault-keys-write` n'écrit que sur « oui » explicite à la décision 3 ([ADR-0092](0092-ecriture-des-cles-vault-dans-un-stage-distinct.md)).
- **Métier** : une version d'image n'est pas un secret. L'humain veut garder la validation de toutes les autres clés.
- **Tension** : écrire la version sans question ⇄ conserver l'« oui » explicite pour toute écriture Vault.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Le compose ne porte jamais la version réelle | must |
| CRI-002 | Garde-fou humain conservé sur toutes les clés autres que la version | must |
| CRI-003 | Version validée par l'humain avant toute écriture | must |
| CRI-004 | Création seule : aucune clé de version existante n'est écrasée | must |
| CRI-005 | Une action à impact, une autorisation, un stage (ADR-0092) | should |
| CRI-006 | Peu de fiches et de renvois à maintenir | should |

## Décision

La version devient une valeur de Cadrage, écrite dans Vault par un stage dédié sans question, et le compose ne porte que `${VERSION}`.

1. **Compose** : le tag d'image est `${VERSION}`, ou `${VERSION_<NOM_DU_SERVICE>}` pour un service à version distincte. Aucune valeur par défaut, aucune version réelle. Scopes : `new-stack`, `stack-update`, `config-change`, `security-patch`.
2. **Capture au Cadrage** : la version est proposée à partir de la documentation officielle, avec sa source (dernière version stable). Sur une stack existante, elle vient du compose en cours. Elle est validée au gate granulaire du Cadrage.
3. **Consignation** : la clé de version est dans la liste `vault`, catégorie `variable`. `parametres.json` porte sa valeur, seule valeur consignée du fichier, car non secrète.
4. **Écriture sans question** : un stage `version-key-write` de la phase Déploiement écrit la clé de version après le dépôt des fichiers, en création seule. Il ne consomme pas `autorisation_ecriture_vault` : la validation de la version au Cadrage et celle des livrables en tiennent lieu.
5. **Clé existante** : jamais écrasée. Si la version visée diffère de celle de Vault, l'écart est signalé à l'humain. Le changement de version passe par `service-version-update`.
6. **Vault inaccessible** : rien n'est écrit. La clé est signalée « à créer par l'humain » et le contrôle de `kestra-deployment` bloque le lancement.
7. **Décision 3 inchangée** : la clé de version est exclue de la liste montrée. Pour toute autre clé, défaut « non », absence de réponse = non, liste modifiée = accord annulé.
8. **Alignement** : le parcours `service-version-update` décrit `${VERSION}` sans défaut.
9. **Portée** : les stacks déjà déposées avec une version réelle ne sont pas reprises.

## Conséquences

### Positives

- **POS-001** : changer de version modifie une clé Vault, sans toucher au compose déposé.
- **POS-002** : la version est choisie et validée avant la production, sur la même base que les autres valeurs déduites.
- **POS-003** : le garde-fou de l'ADR-0057 reste entier pour toutes les clés autres que la version.
- **POS-004** : `version-key-write` consomme des artefacts `required: true`, donc le lint impose son ordre, comme pour `vault-keys-write`.

### Négatives

- **NEG-001** : le compose seul n'indique plus la version déployée.
  - Mitigation : la valeur reste lisible dans Vault et dans la trace de l'issue de la livraison.
- **NEG-002** : `parametres.json` porte une valeur pour une clé, ce qui déroge à la règle « noms, catégories et états uniquement ».
  - Mitigation : le sensor `required-parameters` accepte la valeur pour la seule clé de version, avec un format de version borné.
- **NEG-003** : un stage et un artefact de plus à maintenir. `conductor`, `kestra-deployment` et `closure` le citent.
  - Mitigation : `stage_lint.py` en mode strict en fin de mise en œuvre.
- **NEG-004** : une clé existante qui diffère de la version visée bloque le changement de version hors `service-version-update`.
  - Mitigation : l'écart est signalé avec le parcours à suivre.

## Alternatives étudiées

### ALT-001 - Étendre `vault-keys-write` à la clé de version

Le stage écrit sur `autorisation_ecriture_vault` ou, à défaut, la clé de version seule.

**Raison du rejet** : l'autorisation redevient facultative, donc non imposée par le lint, et le Step 1 devient conditionnel. L'ADR-0092 a séparé ces cas.

### ALT-002 - Laisser le Spécialiste Docker choisir et écrire la version

La version est choisie en Production et renvoyée dans le message de retour.

**Raison du rejet** : `parametres.json` change après le Cadrage et la version n'est validée qu'à la validation finale. Le Spécialiste Docker n'est pas l'agent d'écriture Vault.

| Critère | Poids | Référence | ALT-001 | ALT-002 |
| --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | 0 | 0 |
| CRI-002 | 3 | 0 | 0 | −3 |
| CRI-003 | 3 | 0 | 0 | −3 |
| CRI-004 | 3 | 0 | 0 | 0 |
| CRI-005 | 2 | 0 | −2 | 0 |
| CRI-006 | 2 | 0 | +2 | 0 |
| **Total** | | **0** | **0** | **−6** |

La référence est la décision retenue. ALT-001 égale la référence sur le total mais affaiblit le contrôle de l'autorisation par le lint, ce qui a motivé l'ADR-0092.

## Notes d'implémentation

À réaliser seulement après acceptation de l'ADR.

- **IMP-001** : `docker-composer` (`references/template.yml`, skill) : `image: ${image_de_la_stack}:${VERSION}`. `docker-compose-creation` et agent Spécialiste Docker : interdire la version réelle dans le tag.
- **IMP-002** : `preselection` Step 6 et `required-parameters-collection` Step 4 : clé de version dans `vault` (`variable`), valeur proposée avec sa source. Stack existante : version du compose en cours.
- **IMP-003** : sensor `required-parameters` : accepter la valeur de la seule clé de version, format borné. `vault-placeholder-absent` inchangé.
- **IMP-004** : créer `homelab/common/stages/deploiement/version-key-write.md` (écriture en création seule, accès Vault testé, trace par clé, jamais d'écrasement). `requires_stage: [required-parameters-collection, file-deposit]`, `consumes` `parametres_requis_complets` et `depot_fichiers_confirme` en `required: true`.
- **IMP-005** : `human-granular-validation` décision 3 et `vault-keys-write` Step 3 : exclure la clé de version. `kestra-deployment` et `closure` : `requires_stage` et `consumes`.
- **IMP-006** : skill `homelab-vault-access` (`ecrire-cles-nouvelle-stack.md`, règle absolue 7) : ajouter l'exception d'écriture de la clé de version.
- **IMP-007** : `homelab/scopes/service-version-update.md` : `${VERSION}` sans défaut. `conductor`, `CHANGELOG.md`, `plugins/homelab-assistant/README.md`, version mineure du plugin.
- **IMP-008** : à l'acceptation, ajouter une entrée à l'historique des amendements des ADR-0057 et ADR-0092 renvoyant à cette décision.
- **IMP-009** : `stage_lint.py --workflow homelab --strict` et tests sans écart.

## Historique des amendements

- 2026-12-27 : `version-key-write` consomme `validation_humaine_explicite` (`required: true`) : la validation des livrables citée au point 4 est déclarée dans ses prérequis ([ADR-0144](0144-autorisation-de-validation-exigee-au-deploiement-et-prerequis-des-stages-ignores.md)).

- **2026-12-30** : remplacement partiel par [ADR-0166](0166-homelab-options-de-validation-nommees.md). Est remplacée : le défaut « non » de la décision 3. La proposition est « oui », `Rejeter` vaut « non ». L'absence de réponse vaut toujours « non ».

## Références

- **REF-001** : [ADR-0044 - Parcours `service-version-update`](0044-parcours-service-version-update-gate-leger-unique-ecriture-vault-version.md)
- **REF-002** : [ADR-0057 - Écriture des clés Vault d'une nouvelle stack, y compris les clés humain](0057-ecriture-cles-vault-nouvelle-stack.md)
- **REF-003** : [ADR-0092 - Écriture des clés Vault dans un stage distinct `vault-keys-write`](0092-ecriture-des-cles-vault-dans-un-stage-distinct.md)
