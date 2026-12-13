---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab, Tech Lead Homelab, Expert n8n, Expert Home Assistant
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-13"
supersedes: ""
superseded_by: ""
---

# Clôture sans gate, dépendance par voie exclusive

## Status

Accepted

## Date de création

2026-12-13

## Contexte

- **Problème** : `closure` déclare `human_gate: explicit` et affirme que la clôture « reste une décision humaine ». Aucune question n'est pourtant posée à ce stage : l'humain a déjà validé chaque livrable et chaque action, élément par élément.
- **Technique** : `closure` liste en conjonction `file-deposit`, `vault-keys-write`, `kestra-deployment`, `n8n-branch` et `home-assistant-branch` dans `requires_stage`. Ces stages appartiennent à des voies exclusives selon le scope, et plusieurs sont conditionnels (aucun lancement demandé, parcours version sans dépôt). La dépendance déclarée est fausse sur chaque scope.
- **Technique** : le Step 2 bis produit un rapport de scoring Laya. Ce rapport n'a aucun lien avec le rôle du stage (clore l'issue), alors que `## Learn` porte déjà la boucle d'apprentissage de fin de workflow.
- **Technique** : l'[ADR-0087](0087-human-gate-sollicitation-emise.md) fait décrire par `human_gate` la sollicitation émise par le stage. L'[ADR-0091](0091-phase-deploiement-distincte-de-la-validation.md) (point 6) renvoie le contenu et le gate de `closure` à une décision distincte.
- **Métier** : aucune clôture sans validation humaine explicite et sans contrôle final des valeurs conforme.
- **Tension** : trace d'un accord humain en fin de parcours ⇄ nombre de sollicitations égal aux messages réellement envoyés.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Le nombre de gates humains égale le nombre de sollicitations émises | must (3) |
| CRI-002 | Aucune clôture sans validation humaine explicite ni contrôle final conforme | must (3) |
| CRI-003 | La dépendance de `closure` est exacte sur chaque voie | should (2) |
| CRI-004 | Chaque stage porte un seul rôle | nice-to-have (1) |
| CRI-005 | Coût de migration faible | nice-to-have (1) |

## Décision

`closure` n'émet aucune sollicitation. Elle clôt l'issue une fois l'autorisation humaine acquise et le contrôle final conforme.

1. **Gate** : `human_gate: none`. `validation_humaine_explicite` reste dans `consumes` avec `required: true` ([ADR-0087](0087-human-gate-sollicitation-emise.md)).
2. **Clôture** : l'issue est close après `validation_humaine_explicite` et un contrôle final conforme. Aucune question « clôturer ? » n'est posée. Le contrôle final est bloquant et couvre trois points :
   - valeurs Vault conformes (Step 1 actuel) ;
   - `validation_humaine_explicite` présent, avec une autorisation pour chaque action exécutée ;
   - livrables identiques à la version validée (`versions.json`, sensor `version-livrables`).

   Au moindre écart : pas de clôture, issue bloquée, motif factuel. Le récapitulatif des livrables et des actions exécutées est publié avant la clôture. L'humain peut rouvrir l'issue.
3. **Dépendance par voie** : `closure` requiert les stages de la voie suivie, jamais la conjonction de toutes les voies. Voies exclusives : standard (dépôt, écriture Vault, lancement Kestra), version (écriture de `VERSION`, lancement Kestra), `n8n`, `home-assistant`. La syntaxe qui exprime cette alternative relève de la décision distincte sur les voies exclusives (`requires_stage_any_of`).
4. **Rapport Laya** : le Step 2 bis disparaît du corps de la fiche. Le rapport (seuil de 20 verdicts, sans modification automatique) est décrit dans `## Learn`, avec le bilan des candidats-règles.
5. **Capitalisation** : le message séparé de règles proposées (Step 3) relève de la boucle d'apprentissage, pas d'un gate. Il ne bloque pas la clôture.

Justification : le gate `explicit` ne décrit aucun message réel. La trace de l'accord vit dans `validation_humaine_explicite`, consommé en `required: true`.

## Conséquences

### Positives

- **POS-001** : le gate de `closure` correspond aux messages envoyés : aucun.
- **POS-002** : la dépendance de `closure` suit la voie réellement exécutée, sans stage conditionnel absent.
- **POS-003** : `closure` ne porte plus qu'un rôle : contrôle final, clôture, bilan d'apprentissage.

### Négatives

- **NEG-001** : l'issue est close sans dernier accord humain. Un défaut de production de `validation_humaine_explicite` laisserait la clôture partir. *Mitigation* : `consumes` requis, contrôle final bloquant à trois points (valeurs, autorisations par action, livrables identiques à la version validée), récapitulatif publié avant la clôture, réouverture possible par l'humain.
- **NEG-002** : la dépendance par voie suppose une syntaxe qui n'existe pas encore. *Mitigation* : la mise en œuvre est scindée. La partie gate, clôture et Learn ne dépend pas de la syntaxe et passe d'abord. La dépendance par voie n'est appliquée qu'après la syntaxe, et la liste actuelle de `requires_stage` reste valide d'ici là : `stage_lint.py --strict` n'est pas dégradé.
- **NEG-003** : `## Learn` de `closure` s'alourdit du rapport Laya, au bénéfice du corps de la fiche.

## Alternatives étudiées

### ALT-001 - Conserver `explicit` (question « clôturer ? »)

Un dernier message demande à l'humain de confirmer la clôture après la validation.

**Raison du rejet** : sollicitation redondante avec la validation granulaire, et compteur de gates humains faussé (ADR-0087).

### ALT-002 - `none` sans dépendance par voie

Gate à `none`, `requires_stage` en conjonction, rapport Laya laissé au Step 2 bis.

**Raison du rejet** : le graphe reste faux sur chaque scope et la fiche garde un rôle sans lien avec la clôture.

| Critère | Poids | Référence | ALT-001 | ALT-002 |
| --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | −3 | 0 |
| CRI-002 | 3 | 0 | 0 | 0 |
| CRI-003 | 2 | 0 | 0 | −2 |
| CRI-004 | 1 | 0 | 0 | −1 |
| CRI-005 | 1 | 0 | +1 | +1 |
| **Total** | | **0** | **−2** | **−2** |

La référence est la décision retenue.

## Notes d'implémentation

À réaliser seulement après acceptation de l'ADR.

- **IMP-001** : première livraison, sans dépendance à la syntaxe. `closure` : `human_gate: none`, Objectif et Step 2 (clôture après validation et contrôle final, sans « décision humaine »). Step 1 étendu aux autorisations par action et à `version-livrables`. Récapitulatif publié avant la clôture. Step 2 bis déplacé dans `## Learn`. Ligne `Sensors`, `inputs` et `outputs` alignés.
- **IMP-002** : seconde livraison, après acceptation et mise en œuvre de la décision sur les voies exclusives (`requires_stage_any_of`). `requires_stage` de `closure` exprimé par voie. D'ici là, conserver la liste actuelle.
- **IMP-003** : `gates.md` : renvois à `closure` alignés, sans changement de frontière (artefacts de `phase5-cloture` traités par une décision distincte).
- **IMP-004** : `stage-protocol`, `conductor` et `rules/README.md` : renvois à « Step 2 bis » et mention de la clôture comme décision humaine à corriger. Consigner la livraison au `CHANGELOG.md`.
- **IMP-005** : `stage_lint.py --workflow homelab --strict` et tests sans écart ; rechercher « reste une décision humaine » et « Step 2 bis ».

## Historique des amendements

- `2026-12-13` : point 5 amendé par l'[ADR-0106](0106-capitalisation-des-regles-stage-dedie.md) : la capitalisation des règles (Step 3) est portée par le stage `rules-capitalization`.
- `2026-12-13` : `versions.json` est supprimé au dépôt des fichiers. Le contrôle « livrables identiques à la version validée » lit la confirmation `depot_fichiers_confirme`, qui atteste le `sha256` contrôlé par `version-livrables` avant et après le déplacement. Aucune relance du sensor.

## Références

- **REF-001** : [ADR-0073 - Pré-sélection Laya de l'activation de Valkey](0073-laya-activation-valkey.md)
- **REF-002** : [ADR-0087 - `human_gate` décrit la sollicitation émise par le stage](0087-human-gate-sollicitation-emise.md)
- **REF-003** : [ADR-0091 - Phase Déploiement distincte de la Validation](0091-phase-deploiement-distincte-de-la-validation.md)
- **REF-004** : [ADR-0095 - Blocage du déploiement sur valeurs provisoires, accord unique de lancement](0095-blocage-deploiement-valeurs-provisoires-accord-unique.md)
