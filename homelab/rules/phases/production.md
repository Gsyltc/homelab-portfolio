# Règles — couche `phase` : Production et Contrôle

Règles propres à la phase **Production et Contrôle** (Phase 2 : création docker-compose, vérification Analyste QA, configuration Terraform, branches n8n/HA, contrôle qualité central). Chargées **à la demande** quand la phase Production est déclenchée.

Précédence : sous `global` et `stack`, au-dessus de `scope`.

## Manière de travailler

- **RULE-PH-001** — Les agents sont appelés **un après l'autre, dans l'ordre du workflow** (jamais lancés en parallèle) : le Tech Lead sérialise les délégations de phase Production et n'enchaîne le suivant qu'après le retour contrôlé du précédent.
  - _portée_ : phase Production · _origine_ : homelab-workflow.md §« Concurrence » + arbitrage humain (HOM-149, erreur de lancement simultané en début de phase 3) · _ajoutée le_ : 2026-09-04

- **RULE-PH-002** — Les messages A2A `retour` (`retour-<agent>-<stack>.yaml`) restent **joints à l'issue** et ne sont jamais écrits dans le répertoire de relecture `.a-valider/<id-tâche>/<stack>/` : `versions.py` y lirait un livrable et le sensor `version-livrables` signalerait des verdicts absents.
  - _portée_ : phase Production · _origine_ : HOM-334 (arbitrage humain D28, 2026-12-06) · _ajoutée le_ : 2026-12-06
