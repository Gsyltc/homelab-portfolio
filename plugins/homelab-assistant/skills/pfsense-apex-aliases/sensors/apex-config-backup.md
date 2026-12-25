---
id: apex-config-backup
kind: deterministic
command: "python3 plugins/homelab-assistant/skills/pfsense-apex-aliases/scripts/sensors/apex_config_backup.py --backup-file <chemin> --live"
default_severity: blocking
description: "Vérifie avant toute écriture qu'une sauvegarde intègre de la configuration DNS Resolver existe (schéma, config.hosts, empreinte config_sha256) et, avec --live, qu'elle correspond à l'état courant du firewall."
category: pfsense-apex-aliases
fire_on: pre-write
matches: "scripts/pfsense_apex_aliases.py"
origine: HOM-570
---

# Sensor `apex-config-backup` — sauvegarde préalable *(bloquant)*

Check déterministe exécuté **avant** `POST .../services/dnsresolver`. Sans
sauvegarde conforme, l'orchestrateur s'arrête sans aucune écriture.

## Contrat de vérification (`checks`)

```yaml
checks:
  fichier:
    exists: true                  # JSON lisible, droits 0600 à l'écriture
    schema: "pfsense-apex-aliases/1"
    config_hosts_present: true
    config_sha256_coherent: true # empreinte canonique de config
  apex:
    unique: true                 # exactement une entrée host == ""
  live:                          # si --live
    get_dnsresolver_egal_backup: true   # aucune écriture concurrente
```

## Sortie (piste d'audit)

`✅` sauvegarde intègre et utilisable pour rollback · `⚠️` schéma/empreinte
incohérent ou state courant différent (`--live`) · `⛔` fichier absent/illisible
ou Nexus injoignable. Verdict bloquant : `⚠️`/`⛔` → code 1, aucune écriture.

## Garde-fou

Lecture seule sur Nexus (`GET` uniquement avec `--live`). Aucun secret affiché :
seule l'empreinte tronquée et le nombre d'aliases sont cités. Le fichier de
sauvegarde contient la config DNS (nom de domaine du homelab) : il reste hors
dépôt en `0600` et n'est jamais commité ni attaché publiquement.
