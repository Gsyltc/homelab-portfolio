---
id: domain-existence
kind: deterministic
command: "python3 homelab/scripts/sensor.py fire domain-existence"
default_severity: advisory
description: "Classe en quatre cas le constat d'existence d'un élément côté n8n et côté Home Assistant ; aucun appel MCP, aucune délégation."
category: governance
fire_on: gate
input: environment
origine: HOM-392
---

# Sensor `domain-existence` : cas du triage de domaine

Classement déterministe des deux constats d'existence du triage ([`domain-triage`](../../common/stages/ideation/domain-triage.md)). Le sensor n'interroge aucun MCP (SG-4) : la recherche d'existence reste faite par le stage, qui fournit le résultat. Il ne décide ni ne délègue ([ADR-0079](../../../decisions/0079-domaine-detecte-en-initialisation-route-en-ideation.md)).

## Entrées (environnement)

Valeurs fermées, comparées sans casse. Toute autre valeur est refusée et jamais recopiée.

| Variable | Valeurs | Sens |
| --- | --- | --- |
| `N8N_MATCH` | `oui`, `non` | Un workflow n8n porte ce nom (existence seule) |
| `HA_MATCH` | `oui`, `non` | Une automatisation Home Assistant porte ce nom (existence seule) |

## Contrat

| `N8N_MATCH` | `HA_MATCH` | Cas (`cas_triage`) |
| --- | --- | --- |
| `oui` | `non` | `n8n-seul` |
| `non` | `oui` | `home-assistant-seul` |
| `oui` | `oui` | `deux-cotes` |
| `non` | `non` | `nulle-part` |

| Cas | Verdict |
| --- | --- |
| Deux variables valides | ✅ `cas_triage` = valeur |
| Variable absente, vide ou hors valeurs fermées | ⛔ indisponible (recherche MCP non faite ou en échec) |

`indisponible` n'est jamais lu comme `non` : une recherche en échec ne conclut pas à l'inexistence.

## Sortie (piste d'audit)

```
Sensor domain-existence — N8N_MATCH, HA_MATCH   (source : homelab/sensors/sensors/domain-existence.md @ <commit>)
- verdict : ✅ constat : cas_triage = <n8n-seul | home-assistant-seul | deux-cotes | nulle-part> | ⛔ indisponible : <motif>
```

## Garde-fou

Ne remplace ni la validation humaine ni le contrôle sécurité (SG-3). N'élève ni n'abaisse la règle absolue n8n : elle s'applique avant ce sensor.
