---
id: domain-existence
kind: deterministic
command: "python3 homelab/scripts/sensor.py fire domain-existence"
default_severity: advisory
description: "Classe le constat d'existence d'une automatisation Home Assistant en deux cas ; aucun appel MCP, aucune délégation."
category: governance
fire_on: gate
input: environment
origine: HOM-392
---

# Sensor `domain-existence` : cas du triage de domaine

Classement déterministe du constat d'existence du triage ([`domain-triage`](../../common/stages/ideation/domain-triage.md)). Le sensor n'interroge aucun MCP (SG-4) : la recherche d'existence reste faite par le stage, qui fournit le résultat. Il ne décide ni ne délègue. Aucun constat côté n8n : le flux est recherché par [`n8n-documentation`](../../common/stages/ideation/n8n-documentation.md).

## Entrées (environnement)

Valeurs fermées, comparées sans casse. Toute autre valeur est refusée et jamais recopiée.

| Variable | Valeurs | Sens |
| --- | --- | --- |
| `HA_MATCH` | `oui`, `non` | Une automatisation Home Assistant porte ce nom (existence seule) |

## Contrat

| `HA_MATCH` | Cas (`cas_triage`) |
| --- | --- |
| `oui` | `home-assistant` |
| `non` | `hors-home-assistant` |

| Cas | Verdict |
| --- | --- |
| Variable valide | ✅ `cas_triage` = valeur |
| Variable absente, vide ou hors valeurs fermées | ⛔ indisponible (recherche MCP non faite ou en échec) |

`indisponible` n'est jamais lu comme `non` : une recherche en échec ne conclut pas à l'inexistence.

## Sortie (piste d'audit)

```
Sensor domain-existence — HA_MATCH   (source : homelab/sensors/sensors/domain-existence.md @ <commit>)
- verdict : ✅ constat : cas_triage = <home-assistant | hors-home-assistant> | ⛔ indisponible : <motif>
```

## Garde-fou

Ne remplace ni la validation humaine ni le contrôle sécurité (SG-3). N'élève ni n'abaisse les garde-fous n8n de [`domain-triage`](../../common/stages/ideation/domain-triage.md) : le Tech Lead ne lit aucun contenu n8n.
