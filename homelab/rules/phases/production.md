# Règles — couche `phase` : Production et Contrôle

Règles propres à la phase **Production et Contrôle** (Phase 3 : création docker-compose, vérification Analyste QA, configuration Terraform, [`n8n-produce`](../../common/stages/production/n8n-produce.md), [`home-assistant-produce`](../../common/stages/production/home-assistant-produce.md), contrôle qualité central). Chargées **à la demande** quand la phase Production est déclenchée.

Précédence : sous `global` et `stack`, au-dessus de `scope`.

## Manière de travailler

- **RULE-PH-001** — Les agents sont appelés **un après l'autre, dans l'ordre du workflow**. Le Tech Lead n'enchaîne l'étape suivante qu'après le retour contrôlé de **tous** les agents de l'étape courante. Seuls les **parallèles déclarés** par les fiches de stage sont autorisés dans une étape : Docker ∥ Terraform ([`docker-compose-creation`](../../common/stages/production/docker-compose-creation.md), [`terraform-configuration`](../../common/stages/production/terraform-configuration.md)) ; QA ∥ sécurité ([`quality-assurance`](../../common/stages/production/quality-assurance.md), [`security-delegation`](../../common/stages/production/security-delegation.md)). Tout autre lancement simultané reste interdit ; le verrou par artefact s'applique à chaque branche.
  - _portée_ : phase Production · _origine_ : socle Homelab (concurrence) + arbitrage humain (HOM-149, erreur de lancement simultané en début de phase 3) · _ajoutée le_ : 2026-09-04 · _reformulée le_ : 2026-12-13

- **RULE-PH-002** — Les messages A2A `retour` (`retour-<agent>-<stack>.yaml`) restent **joints à l'issue** et ne sont jamais écrits dans le répertoire de relecture `.a-valider/<id-tâche>/<stack>/` : `versions.py` y lirait un livrable et le sensor `version-livrables` signalerait des verdicts absents.
  - _portée_ : phase Production · _origine_ : HOM-334 (arbitrage humain D28, 2026-12-06) · _ajoutée le_ : 2026-12-06
