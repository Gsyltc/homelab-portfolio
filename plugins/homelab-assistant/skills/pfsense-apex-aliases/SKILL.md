---
name: pfsense-apex-aliases
description: "Ajouter ou supprimer des aliases de sous-domaine sur l'entrée apex du DNS Resolver (Unbound) du Netgate 4100 via l'API officielle Netgate Nexus, avec sauvegarde préalable de la configuration, sensors de vérification et rollback automatique. Utiliser quand l'utilisateur demande d'ajouter/retirer un sous-domaine, un alias DNS ou un host override apex sur pfSense+/Nexus ; déclencheurs : 'alias DNS', 'sous-domaine pfSense', 'host override apex', 'supprimer un alias sur Netgate Nexus'."
---

# Skill: Aliases de l'entrée apex DNS Resolver (Netgate Nexus)

Gère les `aliases` de l'**entrée apex** (`host == ""` dans `config.hosts`) du
DNS Resolver via l'API officielle Netgate Nexus. Ne touche **jamais** aux autres
*Host Overrides* autonomes, et ne supprime jamais l'entrée apex (qui porte tous
les sous-domaines).

Toutes les écritures passent par : sauvegarde préalable → read-modify-write
sous verrou → `apply` → sensors déterministes → **rollback automatique** si un
sensor bloquant échoue.

Aucune écriture sur le firewall sans demande explicite de l'humain.

## Workflow

- Step 1: Lire `references/api-nexus.md` et `sensors/README.md` pour confirmer le contrat d'API, les variables d'environnement et la politique de rollback
- Step 2: Vérifier la présence de `PFSENSE_NEXUS_URL` et `PFSENSE_JWT` sans jamais afficher leur valeur ; configurer `PFSENSE_TLS_CA` si le certificat du firewall est auto-signé
- Step 3: Obtenir l'accord explicite de l'humain pour toute écriture ; en l'absence d'accord, s'arrêter après un `--dry-run` ou un `backup` en lecture seule
- Step 4: Exécuter `backup` pour enregistrer la configuration courante hors dépôt (JSON `0600`) et valider le sensor bloquant `apex-config-backup`
- Step 5: Exécuter `add --host <alias> [--description "..."]` ou `delete --host <alias>` avec `--backup-file <chemin>` (l'orchestrateur repart toujours d'un `GET` frais sous `flock` et réécrit une sauvegarde immédiatement avant le `POST`)
- Step 6: Lire les verdicts des sensors `apex-alias-state` (bloquant : présence/absence, intégrité de l'apex et des autres overrides, `dirty_subsystems` vide) et `apex-alias-dns` (advisory, ou bloquant avec `--dns-strict`) ; en cas d'écart bloquant, vérifier le rollback automatique (`échec-avec-rollback`) et ne pas réessayer sans diagnostic
- Step 7: Rendre compte du statut, des verdicts sensors et du chemin de sauvegarde, sans exposer `PFSENSE_JWT`, l'URL complète ni le domaine du homelab dans un canal public

## Commandes

```bash
SKILL_DIR=plugins/homelab-assistant/skills/pfsense-apex-aliases
SCRIPT="$SKILL_DIR/scripts/pfsense_apex_aliases.py"

# 0) Lecture seule : aperçu de la modification
python3 "$SCRIPT" add --host mon-service --description "Mon service" --dry-run

# 1) Sauvegarde préalable obligatoire (sensor apex-config-backup)
python3 "$SCRIPT" backup

# 2) Ajout / suppression avec sauvegarde + sensors + rollback automatique
python3 "$SCRIPT" add    --host mon-service --description "Mon service" --backup-file <chemin-backup>
python3 "$SCRIPT" delete --host mon-service --backup-file <chemin-backup>

# 3) Vérification indépendante (lecture seule) et restauration manuelle
python3 "$SCRIPT" verify --host mon-service --expect present --backup-file <chemin-backup> --dns-check
python3 "$SCRIPT" rollback --backup-file <chemin-backup>
```

Codes de sortie : `0` succès (ou `déjà-en-état`, sans écriture) · `1` opération
échouée mais rollback confirmé · `2` échec du rollback (intervention humaine,
sauvegarde à conserver) · `3` refus/erreur avant toute écriture.

## Critères de complétion

- [ ] `PFSENSE_NEXUS_URL` et `PFSENSE_JWT` sont présents dans l'environnement, jamais affichés ni loggés ; aucun secret ni domaine du homelab n'est écrit dans le dépôt.
- [ ] Accord explicite obtenu avant tout `POST` sur le firewall ; `--dry-run` utilisé pour la prévisualisation.
- [ ] Une sauvegarde JSON `0600` hors dépôt a été écrite avant la modification et le sensor `apex-config-backup` rend `✅`.
- [ ] `apex-alias-state` rend `✅` : alias présent après ajout / absent après suppression, entrée apex et autres overrides inchangés, `dirty_subsystems` vide.
- [ ] Si un sensor bloquant ou une écriture échoue, le rollback a restauré la sauvegarde et `apex-alias-state` a confirmé la restauration (code `1`) ; sinon code `2` et alerte humaine.
- [ ] Tests hors ligne : `python3 -m unittest discover -s plugins/homelab-assistant/skills/pfsense-apex-aliases/sensors/tests` passe sans réseau ni secret.

## Fichiers de la skill

- `scripts/pfsense_apex_aliases.py` : CLI `backup` / `add` / `delete` / `verify` / `rollback`, verrou `flock`, orchestration et rollback.
- `scripts/sensors/_nexus.py` : client stdlib (auth base64 → JWT ou Bearer direct, TLS, verrou, sauvegarde).
- `scripts/sensors/apex_config_backup.py`, `apex_alias_state.py`, `apex_alias_dns.py` : sensors déterministes.
- `sensors/*.md` + `sensors/README.md` : manifestes et contrats de vérification.
- `sensors/tests/test_sensors.py` : tests hors ligne (configs fictives, sans réseau).
- `references/api-nexus.md` : endpoints, forme de `config`, variables et garde-fous.

## Garde-fous

- `PFSENSE_JWT` contient dans le homelab un base64 `utilisateur:motdepasse` (malgré son nom) : la skill appelle `POST /api/login` avec `username` et `password` encodés séparément ; un JWT `eyJ...` est utilisé directement en Bearer.
- `POST .../services/dnsresolver` remplace **toute** la configuration du résolveur : jamais de config reconstruite de zéro, toujours `GET` → copie → modification d'un seul alias.
- Sérialiser les écritures : `PFSENSE_LOCK_FILE` (`flock`) empêche deux cycles concurrents de s'écraser.
- Les sauvegardes contiennent la configuration DNS (domaine du homelab) : répertoire privé `0600`, jamais commité ni attaché à une issue publique.
- Les sensors sont advisory dans la gouvernance du dépôt ; ici `apex-config-backup` et `apex-alias-state` sont **bloquants par contrat d'opération** pour garantir le rollback, sans jamais remplacer l'accord humain.
