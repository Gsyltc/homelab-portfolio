---
id: vault-placeholder-absent
kind: deterministic
command: "python3 homelab/scripts/sensor.py fire vault-placeholder-absent"
default_severity: advisory
severity_overrides:
  - scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform, service-version-update]
    severity: blocking
description: "Contrôle que chaque clé attendue d'une stack porte une valeur réelle (ni absente, ni vide, ni -, ni to_change). Lit les valeurs pour comparer sans les émettre ; noms et motifs uniquement."
category: security
fire_on: gate
matches: "{**/.a-valider/*/*/parametres.json,**/.a-valider/*/*/cles-version.json}"
origine: HOM-338
---

# Sensor `vault-placeholder-absent` — aucune valeur provisoire

Check déterministe exécuté par le stage [`kestra-deployment`](../../common/stages/deploiement/kestra-deployment.md) (Step 2, avant l'appel au flux, rejoué avant le lancement) et en trace finale par [`closure`](../../common/stages/deploiement/closure.md) Step 1.1. Il n'est porté par aucun gate de phase (`gates.md`). **Bloquant** sur les scopes de déploiement. Contrôle sans émission, blocage.

## Contrat

- Ensemble contrôlé, selon la voie. **Jamais** les clés trouvées dans Vault. Ensemble vide ou illisible = `⛔`.
  - Voie standard : clés de `parametres.json` (`vault.secrets` → montage `services`, `vault.variables` → montage `env_variables`) et références Vault du compose de la stack : celui du répertoire de relecture s'il s'y trouve, puis le compose déposé `docker/stacks/<domaine>/<stack>.yml` (`parametres.json` est conservé jusqu'à `closure`, [`review-directory`](../../common/protocols/review-directory.md)).
  - Voie version (`service-version-update`) : clés de `cles-version.json` (`{"stack_name": "<service>", "cles": ["VERSION"]}`), montage `env_variables` seul. Noms de clés `VERSION` ou `VERSION_<NOM_DU_SERVICE>` uniquement ; aucun compose lu. Le fichier est écrit par [`version-update-application`](../../common/stages/deploiement/version-update-application.md).
- Les montages portant une clé attendue sont lus en lecture stricte (identité de lecture), **sans repli** vers `secret/`.
- Non conforme : clé absente, `null`, non-chaîne, vide ou espaces seuls, `-`, `to_change` (casse ignorée).
- Indisponible (`⛔`, jamais conforme) : Vault injoignable, 403, timeout, lecture partielle, ensemble vide/illisible, 404 sur un montage portant au moins une clé attendue. Un montage sans clé attendue (stack sans secret) n'est pas lu ; son 404 n'est pas bloquant.
- Sortie : **nom de clé et motif énuméré** uniquement (`absente`, `vide`, `tiret`, `to_change`, `indisponible`). Aucune valeur, longueur, hash, extrait ni empreinte.

## Sortie (piste d'audit)

```
Sensor vault-placeholder-absent — <fichier>   (source : homelab/sensors/sensors/vault-placeholder-absent.md @ <commit>)
- verdict : ✅ aucune valeur provisoire | ⛔ <clé> : <motif> | ⛔ indisponible : <motif>
```

## Garde-fou

Lecture pour comparaison sans émission, dans le processus, sans trace de valeur (`stderr` outils supprimé, aucun fichier temporaire, `set +x`). Parsing statique pour l'ensemble attendu ; lecture Vault sous identité de lecture uniquement. Ne remplace pas la validation humaine ni le contrôle sécurité (SG-3).
