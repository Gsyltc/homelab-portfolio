---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab, Tech Lead Homelab
accepte_par: ""
accepte_le: ""
supersedes: ""
superseded_by: ""
---

# Cycle de vie du répertoire de relecture : `parametres.json` conservé jusqu'à la clôture

## Status

Proposed

## Date de création

2026-12-13

## Contexte

- **Problème** : le contrôle des valeurs Vault (`vault-placeholder-absent`) lit `parametres.json` et le compose du répertoire `.a-valider/<id>/<stack>/`. Au lancement Kestra et à la clôture, ni l'un ni l'autre n'existe plus. Le sensor renvoie `⛔` (ensemble vide) : lancement et clôture sont impossibles.
- **Technique** : `file-deposit` déplace le compose puis supprime le répertoire, ou n'y garde que `parametres.json` quand l'écriture Vault est autorisée. `vault-keys-write` supprime ensuite le répertoire ([ADR-0092](0092-ecriture-des-cles-vault-dans-un-stage-distinct.md) NEG-003).
- **Technique** : le contrôle des valeurs se joue à deux endroits : `kestra-deployment` Step 2 (bloquant, [ADR-0095](0095-blocage-deploiement-valeurs-provisoires-accord-unique.md)) et `closure` Step 1.1 (trace finale).
- **Technique** : sans autorisation d'écriture Vault, l'humain crée les clés lui-même. Le contrôle a quand même besoin de la liste des clés attendues.
- **Métier** : `parametres.json` ne contient que des noms, catégories et états de clés, jamais de valeur.
- **Tension** : répertoire de relecture nettoyé au plus tôt ⇄ liste des clés attendues disponible jusqu'au contrôle final.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Le contrôle des valeurs lit les clés attendues au lancement et à la clôture | must (3) |
| CRI-002 | Aucune valeur de secret ne persiste hors Vault | must (3) |
| CRI-003 | Une seule source des clés attendues | should (2) |
| CRI-004 | Suppression couverte par une autorisation ou consignée | should (2) |
| CRI-005 | Coût de migration faible | nice-to-have (1) |

## Décision

`parametres.json` reste dans le répertoire de relecture jusqu'à la clôture, qui supprime le répertoire après le contrôle final. Les références Vault du compose se lisent sur le compose déposé.

1. **Dépôt** : `file-deposit` supprime tout fichier du répertoire sauf `parametres.json`, avec ou sans autorisation d'écriture Vault. La suppression fait partie du dépôt autorisé (`autorisation_depot`) et est consignée sur l'issue.
2. **Écriture Vault** : `vault-keys-write` ne supprime plus rien.
3. **Contrôle des valeurs** : `vault-placeholder-absent` lit les clés de `parametres.json`, puis les références Vault du compose du répertoire s'il s'y trouve, puis du compose déposé `docker/stacks/<domaine>/<stack>.yml`.
4. **Clôture** : après le contrôle final, `closure` supprime `.a-valider/<id>/`. La suppression est consignée sur l'issue et couverte par `validation_humaine_explicite`.
5. **Gate de clôture** : `phase5-cloture` porte `livrables_deposes: true` ; avec `--dir`, son périmètre inclut les livrables déposés de la stack (`docker/stacks/<domaine>/<stack>.yml`, `terraform/<type>/<stack>/`). Les frontières antérieures au dépôt gardent le périmètre du répertoire de relecture.
6. **Échec** : le répertoire est conservé et signalé dès qu'un contrôle échoue.

Justification : `parametres.json` est la seule source des clés attendues. Il ne contient aucune valeur, donc sa conservation n'expose aucun secret.

## Conséquences

### Positives

- **POS-001** : le lancement Kestra et la clôture lisent encore les clés attendues.
- **POS-002** : une seule source des clés attendues, sans copie dans un second emplacement.
- **POS-003** : le cas sans écriture Vault autorisée est couvert : les clés créées par l'humain sont contrôlées.

### Négatives

- **NEG-001** : un fichier de travail survit au dépôt, hors des emplacements définitifs. *Mitigation* : répertoire exclu de git, sans valeur de secret ; supprimé par `closure`.
- **NEG-002** : une clôture jamais atteinte laisse le répertoire en place. *Mitigation* : l'issue reste ouverte, le répertoire est signalé.
- **NEG-003** : le sensor dépend de la convention de chemin `docker/stacks/<domaine>/<stack>.yml`. *Mitigation* : même convention que `file-deposit` et `stack-detection` ; test de la chaîne dépôt → écriture Vault → contrôle.

## Alternatives étudiées

### ALT-001 - Copier `parametres.json` dans un emplacement durable

`file-deposit` copie le fichier hors de `.a-valider/` avant le nettoyage.

**Raison du rejet** : crée un second emplacement à tenir à jour, à exclure de git et à nettoyer. Le gain est nul face à un fichier conservé en place.

### ALT-002 - Lire les clés attendues sur l'issue

Le sensor lit la liste `vault` consignée sur l'issue.

**Raison du rejet** : le sensor est déterministe et local. Une lecture sur l'issue ajoute une dépendance à un service externe et une seconde source des clés.

| Critère | Poids | Référence | ALT-001 | ALT-002 |
| --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | 0 | 0 |
| CRI-002 | 3 | 0 | 0 | 0 |
| CRI-003 | 2 | 0 | −2 | −2 |
| CRI-004 | 2 | 0 | −2 | 0 |
| CRI-005 | 1 | 0 | −1 | −1 |
| **Total** | | **0** | **−5** | **−3** |

La référence est la décision retenue.

## Notes d'implémentation

À réaliser seulement après acceptation de l'ADR.

- **IMP-001** : `file-deposit` (Steps 2 et 4, `outputs`), `vault-keys-write` (Step 5, `outputs`), `kestra-deployment` (Step 2), `closure` (Steps 1.1 et 2, `outputs`).
- **IMP-002** : `homelab/common/protocols/review-directory.md` (cycle de vie) et `homelab/sensors/sensors/vault-placeholder-absent.md` (contrat).
- **IMP-003** : `homelab/scripts/sensors/vault_placeholder_absent.py` : lecture du compose déposé ; `homelab/scripts/sensor.py` et `homelab/sensors/gates.md` : clé `livrables_deposes` et périmètre du gate ; tests dans `homelab/scripts/tests/test_sensors.py`.
- **IMP-004** : consigner au `CHANGELOG.md`. `stage_lint.py --workflow homelab --strict` et tests sans écart.

## Références

- **REF-001** : [ADR-0092](0092-ecriture-des-cles-vault-dans-un-stage-distinct.md) - Écriture des clés Vault dans un stage distinct (NEG-003 amendée)
- **REF-002** : [ADR-0095](0095-blocage-deploiement-valeurs-provisoires-accord-unique.md) - Blocage du déploiement sur valeurs provisoires, accord unique
- **REF-003** : [ADR-0096](0096-cloture-sans-gate-et-dependance-par-voie-exclusive.md) - Clôture sans gate et dépendance par voie exclusive
