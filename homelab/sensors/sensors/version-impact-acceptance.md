---
id: version-impact-acceptance
kind: deterministic
command: "python3 homelab/scripts/sensor.py fire version-impact-acceptance"
default_severity: blocking
description: "Vérifie que l'analyse d'impact de version est cohérente, que son compte-rendu la reflète et qu'un halt n'est levé que par une acceptation formelle dédiée de l'humain."
category: governance
fire_on: gate
matches: "**/.a-valider/*/*/analyse-impact-version.json"
absent_hors_scope: service-version-update
origine: HOM-369
---

# Sensor `version-impact-acceptance` : halt d'impact de version levé par l'humain seul

Check déterministe exécuté avant la Validation du scope `service-version-update` ([`version-update-approval`](../../common/stages/validation/version-update-approval.md)) et à la sortie de l'Idéation (gates `phase1-sortie-version-update` et `phase1-sortie`, ce dernier couvrant le report vers `security-patch` ; sans fichier sous un autre scope : sans objet), sur `${WORK_DIRECTORY}/.a-valider/<id-tâche>/<stack>/analyse-impact-version.json`. Écrit par [`version-impact-analysis`](../../common/stages/ideation/version-impact-analysis.md) Step 4. Invariant : « Laya ne lève jamais un blocage » (`RULE-GL-014`).

## Format du fichier

```json
{
  "version_cible": "2.0.0",
  "controles": ["rupture_declaree"],
  "enjeux": ["rupture"],
  "halt": true,
  "rapport": {"…": "voir version-impact-analysis, Format de compte-rendu"},
  "blocage": {"commentaire": "<id du commentaire de blocage>", "date": "2026-12-12T10:00:00Z"},
  "acceptation": {
    "par": {"nom": "<membre>", "type": "humain"},
    "commentaire": "<id du message de l'humain>",
    "date": "2026-12-12T10:30:00Z",
    "version": "2.0.0",
    "enjeux": ["rupture"]
  }
}
```

## Contrat de vérification (`checks`)

| Clé | Règle |
| --- | --- |
| `version_cible` | Requise, non vide. |
| `controles` | Requise. Motifs relevés par le sensor [`version-impact-checks`](version-impact-checks.md), reportés tels quels (liste éventuellement vide, motifs connus et distincts). Un motif avec `halt: false` est un écart. |
| `enjeux` | Liste (éventuellement vide) de signaux distincts (`rupture`, `non_stable`, `migration`, `variable_env`, `impact_securite`, ou toute autre cause de halt du stage, en minuscules et `_`). Chaque motif de `controles` impose son enjeu. |
| `halt` | Booléen. `true` si et seulement si un enjeu ou un motif de `controles` est relevé. |
| `rapport` | Requis. Données du compte-rendu, contrôlées par [`version_report.py`](../../scripts/version_report.py) : une variable relevée impose l'enjeu `variable_env` et le halt. |
| `blocage` | Avec `halt` : `commentaire` (message de blocage) et `date` ISO. |
| `acceptation` | Avec `halt` : requise. `par` = `{nom, type: humain}` ; `commentaire` distinct du blocage ; `date` postérieure au blocage ; `version` = `version_cible` ; avec des services à `visee` différentes, `versions` les nomme toutes ; `enjeux` nomme chaque enjeu relevé. Sans `halt` : non requise. |

Contrôles transverses :
- Clé inconnue → écart.
- Halt sans acceptation → écart (**bloquant** : le scope ne passe pas en Validation).
- Nouvelle version cible ou nouvel enjeu → nouvelle acceptation (version ou enjeux différents → écart).

## Sortie (piste d'audit)

```
Sensor version-impact-acceptance — <fichier>   (source : homelab/sensors/sensors/version-impact-acceptance.md @ <commit>)
- verdict : ✅ analyse cohérente, halt levé par une acceptation formelle ou absent | ⚠️ <règle non respectée> | ⛔ indisponible : <motif>
```

## Garde-fou

Le sensor contrôle la forme et la cohérence, pas l'identité réelle de l'auteur : le Tech Lead reporte le type d'auteur lu sur l'issue, et un type `agent` ou absent est un écart. Il ne remplace ni le gate léger ni la validation humaine (SG-3). Parsing statique uniquement (SG-4).
