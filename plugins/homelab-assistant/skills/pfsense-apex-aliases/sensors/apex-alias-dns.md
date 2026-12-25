---
id: apex-alias-dns
kind: deterministic
command: "python3 plugins/homelab-assistant/skills/pfsense-apex-aliases/scripts/sensors/apex_alias_dns.py --host <alias> --domain <domaine> --ip <ip-apex> --expect present|absent"
default_severity: advisory
description: "Interroge le résolveur DNS du firewall (UDP/53) pour vérifier que l'alias apex résout vers l'IP de l'apex après ajout, et ne résout plus vers cette IP après suppression."
category: pfsense-apex-aliases
fire_on: post-write
matches: "scripts/pfsense_apex_aliases.py"
origine: HOM-570
---

# Sensor `apex-alias-dns` — résolution effective *(advisory)*

Check déterministe complémentaire : requête A UDP minimale (stdlib) envoyée à
`PFSENSE_DNS_SERVER` ou à l'hôte de `PFSENSE_NEXUS_URL`, avec suivi des CNAME
(max 5). Aucun outil externe (`dig`, `nslookup`) requis.

## Contrat de vérification (`checks`)

```yaml
checks:
  ajout:
    reponse_a_contient_ip_apex: true
  suppression:
    reponse_a_contient_ip_apex: false   # NXDOMAIN ou autre IP accepté
  serveur: "<hôte de PFSENSE_NEXUS_URL ou PFSENSE_DNS_SERVER:53>"
```

## Sortie (piste d'audit)

`✅` résolution conforme · `⚠️` IP de l'apex absente après ajout ou encore
présente après suppression · `⛔` serveur DNS injoignable ou réponse invalide.

## Garde-fou

**Advisory par défaut** : le cache DNS et une éventuelle résolution amont peuvent
retarder la convergence ; seul `apex-alias-state` est bloquant par défaut.
`--dns-strict` (ou `--blocking` en appel direct) élève ce sensor au rang de
bloquant et déclenche le rollback en cas d'écart. Lecture seule, aucun secret
affiché (seule l'IP de l'apex et le FQDN sont cités).
