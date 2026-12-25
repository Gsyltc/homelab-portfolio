---
id: apex-alias-state
kind: deterministic
command: "python3 plugins/homelab-assistant/skills/pfsense-apex-aliases/scripts/sensors/apex_alias_state.py --host <alias> --expect present|absent --backup-file <chemin>"
default_severity: blocking
description: "Vérifie après apply (et après rollback) que l'alias cible est présent ou absent de l'entrée apex, que l'apex, les autres host overrides et les autres aliases sont inchangés, que le DNS Resolver reste activé et que dirty_subsystems est vide."
category: pfsense-apex-aliases
fire_on: post-write
matches: "scripts/pfsense_apex_aliases.py"
origine: HOM-570
---

# Sensor `apex-alias-state` — état de l'alias apex *(bloquant)*

Check déterministe relu depuis l'API Nexus après `POST .../system/config/dirty
{"apply": true}` (et après chaque restauration). C'est le **contrat bloquant**
déclenchant le rollback.

## Contrat de vérification (`checks`)

```yaml
checks:
  alias_cible:
    cle: "(host, domain) comparée en minuscules"
    present: true            # --expect present (ajout)
    absent: true             # --expect absent (suppression)
  perimetre_apex:
    apex_unique: true        # une seule entrée host == ""
    champs_inchanges: [host, domain, ip, descr]
    autres_aliases_inchanges: true
    autres_hosts_inchanges: true
    dnsresolver_enable: true
  application:
    dirty_subsystems_vide: true
```

## Sortie (piste d'audit)

`✅` état conforme · `⚠️` alien attendu manquant/persistant, autre entrée
modifiée ou `dirty_subsystems` non vide · `⛔` variables d'environnement
absentes ou Nexus injoignable. Verdict bloquant : `⚠️`/`⛔` → code 1 → rollback.

Mode hors ligne (tests) : `--snapshot <fichier.json>` lit une config sans
appel réseau et ignore le contrôle `dirty_subsystems`.

## Garde-fou

Lecture seule sur Nexus (`GET services/dnsresolver` et `GET system/config/dirty`).
Ne supprime jamais l'entrée apex : un écart sur l'apex est un écart, pas une
correction automatique. Aucun secret affiché.
