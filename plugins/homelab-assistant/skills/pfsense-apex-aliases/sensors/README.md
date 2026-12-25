# Sensors de la skill `pfsense-apex-aliases` — vérification et rollback

Manifestes déclaratifs (`sensors/*.md`) et scripts Python déterministes
(`../scripts/sensors/*.py`, stdlib uniquement). Conventions reprises du dépôt :
verdicts `✅ conforme` · `⚠️ écart` · `⛔ indisponible`, output JSON
`sensors_resultats`, aucun secret affiché ni journalisé.

| Sensor | Moment | Sévérité | Rôle | Script |
| --- | --- | --- | --- | --- |
| [`apex-config-backup`](apex-config-backup.md) | avant écriture | **blocking** | Sauvegarde `config` présente, intègre (schéma + `config_sha256`) et alignée sur le `GET` courant avec `--live`. | `apex_config_backup.py` |
| [`apex-alias-state`](apex-alias-state.md) | après `apply`, après rollback | **blocking** | Alias présent (ajout) / absent (suppression) ; apex, autres overrides et autres aliases intacts ; `enable` vrai ; `dirty_subsystems` vide. | `apex_alias_state.py` |
| [`apex-alias-dns`](apex-alias-dns.md) | après `apply` | advisory (`--dns-strict` → blocking) | Résolution A de `<alias>.<domaine>` contre le firewall : IP de l'apex après ajout, plus cette IP après suppression. | `apex_alias_dns.py` |

## Politique de rollback

Toute écriture est sérialisée par `PFSENSE_LOCK_FILE` (`fcntl.flock`), précédée
d'une sauvegarde en `0600` hors dépôt. Si `POST services/dnsresolver`, `apply` ou
un sensor bloquant échoue (`⚠️` ou `⛔`), l'orchestrateur :

1. restaure le `config` de la sauvegarde par `POST` + `apply` ;
2. relance `apex-alias-state` (et vérifie `dirty_subsystems` vide) ;
3. rend `échec-avec-rollback` (code 1) si la restauration est vérifiée, ou
   `rollback-en-échec` (code 2) avec le chemin de la sauvegarde si elle échoue.

Le sensor DNS est advisory par défaut (cache DNS et résolution amont) : il ne
déclenche pas de rollback sauf `--dns-strict`.

## Exécution autonome (lecture seule)

```bash
SKILL_DIR=plugins/homelab-assistant/skills/pfsense-apex-aliases
python3 "$SKILL_DIR/scripts/sensors/apex_config_backup.py" --backup-file <chemin> --live
python3 "$SKILL_DIR/scripts/sensors/apex_alias_state.py" --host <alias> --expect present \
  --backup-file <chemin>
python3 "$SKILL_DIR/scripts/sensors/apex_alias_dns.py" --host <alias> --domain <domaine> \
  --ip <ip-apex> --expect present
```

## Tests (hors ligne, sans secret ni réseau)

```bash
python3 -m unittest discover -s plugins/homelab-assistant/skills/pfsense-apex-aliases/sensors/tests
```
