---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab, Tech Lead Homelab
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-13"
supersedes: ""
superseded_by: ""
---

# Conditions de domaine, d'autorisation et de cible des gates

## Status

Accepted

## Date de création

2026-12-13

## Contexte

- **Problème** : `phase0-sortie` exige sans condition `detection_stack_existante_vs_nouvelle`, `verrou_stack_pose`, `lien_documentation_officielle` et `cibles_disponibles`. Leurs stages producteurs sont conditionnés par le domaine : sous `n8n`, `home-assistant` ou `ambigu`, le gate signale un écart artificiel.
- **Technique** : le scope est inconnu à cette frontière. `conditional_on_scope` ne s'applique pas.
- **Technique** : `sensor.py` ne lit que `blocking_on_scope` et `conditional_on_scope`. Sans scope actif, l'artefact reste requis.
- **Technique** : `phase5-cloture` et `phase3-phase4` ont le même défaut pour l'autorisation (écriture Vault, lancement Kestra) et la cible (`livrable_compose` pour Proxmox).
- **Métier** : un gate qui signale un faux écart perd sa valeur de signal.
- **Tension** : gate déterministe, lu par fichier ⇄ conditions que seul le coordinateur connaît.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Aucun écart artificiel sous un domaine, une cible ou une autorisation donnés | must (3) |
| CRI-002 | Un artefact sans objet se distingue d'un artefact présent dans le rapport | must (3) |
| CRI-003 | Une condition non fournie ne masque jamais un artefact | must (3) |
| CRI-004 | Une clé commune aux trois dimensions | should (2) |

## Décision

Chaque frontière de `gates.md` peut déclarer un bloc `conditional_on`. Une entrée nomme un artefact et, par dimension, les valeurs qui le rendent requis. Les dimensions sont `domaine`, `cible` et `autorisation`.

1. **Évaluation** : `sensor.py gate --condition <dimension>=<valeur>` (répétable). Valeur hors liste : artefact « sans objet », avec le motif. Dimension non fournie : artefact requis.
2. **Refus** : une dimension inconnue dans `gates.md` ou dans `--condition` est une erreur d'usage.
3. **`phase0-sortie`** : `detection_stack_existante_vs_nouvelle` et `cibles_disponibles` pour `domaine` = `stack` ; `verrou_stack_pose` et `lien_documentation_officielle` pour `stack` et `ambigu`. Ces valeurs reprennent la condition de chaque stage producteur.
4. **Réutilisation** : les conditions d'autorisation et de cible de `phase3-phase4` et `phase5-cloture` ajoutent des entrées, sans nouveau mécanisme.
5. **Dimension répétée** (HOM-441) : `--condition` se répète pour une même dimension ; l'artefact reste requis dès qu'une valeur fournie figure dans sa liste. Valeurs : `cible` = `docker-swarm` ou `proxmox` ; `autorisation` = `vault` (décision 3) et `kestra` (décision 4) pour chaque « oui » de `human-granular-validation`, `aucune` sinon.
6. **Application** : `livrable_compose` (`phase3-phase4`, `cible` = `docker-swarm`), `autorisation_ecriture_vault` (`phase4-phase5`, `vault`), `cles_vault_ecrites` (`phase5-cloture`, `vault`) et `deploiement_kestra_si_demande` (`phase5-cloture`, `kestra`).

Justification : une clé unique de condition couvre les trois dimensions et garde le format lisible par le parseur ligne à ligne. Le rapport garde la trace de chaque artefact écarté.

## Conséquences

### Positives

- **POS-001** : `phase0-sortie` ne signale plus d'écart artificiel sous `n8n`, `home-assistant`, `ambigu` ni `service-version-update`.
- **POS-002** : le rapport indique `sans objet : domaine = n8n` au lieu d'une attestation.
- **POS-003** : les gates conditionnels de cible et d'autorisation s'ajoutent sans modifier le parseur.

### Négatives

- **NEG-001** : le coordinateur doit passer `--condition`. *Mitigation* : sans condition, l'artefact reste requis et le rapport nomme la condition attendue.
- **NEG-002** : la condition d'un artefact duplique celle de son stage producteur. *Mitigation* : test de cohérence sur les scopes des producteurs.

## Alternatives étudiées

### ALT-001 - Attestation manuelle

Le coordinateur atteste (`--attest`) les artefacts sans objet.

**Raison du rejet** : un artefact attesté s'affiche comme présent ; le rapport ne distingue plus l'absence légitime d'un oubli.

### ALT-002 - Déduire le domaine depuis un sensor

`sensor.py` relance `domain-detection` pour connaître le domaine.

**Raison du rejet** : le domaine retenu est un fait consigné sur l'issue, pas un fichier. Le gate resterait dépendant du texte de la demande.

| Critère | Poids | Référence | ALT-001 | ALT-002 |
| --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | 0 | 0 |
| CRI-002 | 3 | 0 | −3 | 0 |
| CRI-003 | 3 | 0 | 0 | −3 |
| CRI-004 | 2 | 0 | −2 | −2 |
| **Total** | | **0** | **−5** | **−5** |

La référence est la décision retenue.

## Notes d'implémentation

À réaliser seulement après acceptation de l'ADR.

- **IMP-001** : `homelab/scripts/sensor.py` (parseur, `--condition`, rapport) et `homelab/scripts/tests/test_sensors.py`.
- **IMP-002** : `homelab/sensors/gates.md` (bloc `conditional_on`, section de description), `homelab/sensors/README.md`, `conductor.md` (commande du gate).
- **IMP-003** : consigner au `CHANGELOG.md`. `stage_lint.py --workflow homelab --strict` et tests sans écart.

## Références

- **REF-001** : [ADR-0099](0099-gates-noms-alignes-sur-produces-et-source-stage.md) - Gates : noms alignés sur `produces`
- **REF-002** : [ADR-0102](0102-scopes-des-stages-avant-la-detection-du-scope.md) - Scopes des stages exécutés avant la détection du scope
