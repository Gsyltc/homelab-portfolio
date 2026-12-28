---
id: plaintext-secret
kind: deterministic
command: "python3 homelab/scripts/sensor.py fire plaintext-secret"
default_severity: advisory
severity_overrides:
  # décision humaine (arbitrage humain) + contrôle sécurité Analyste QA : bloquant sur les scopes sécuritaires
  - scopes: [security-patch, new-stack]
    severity: blocking
description: "Détecte des motifs de secret en clair (mot de passe / token / clé API) dans les livrables compose et Terraform."
category: security
fire_on: write
matches: "{**/*.yml,**/*.yaml,**/*.tf,**/*.tfvars,**/architecture/decisions/**/*.md}"
origine: ALI-204
---

# Sensor `plaintext-secret` — détection de secret en clair *(prioritaire, sécurité)*

Check déterministe déclenché **à l'écriture** (`fire_on: write`) : détecte des **motifs de secret en clair** (mot de passe, token, clé API) dans un livrable compose ou Terraform, et dans une ADR de service (motifs de [`secrets.py`](../../scripts/sensorlib/secrets.py), blocs de code et tableaux compris : § ADR de service). **Advisory par défaut**, **bloquant sur `security-patch` / `new-stack`** (décision humaine + contrôle sécurité de l'Analyste QA, cf. `severity_overrides` ; SG-1). Recoupe le garde-fou absolu « aucun secret en clair » du workflow (§ langue, format et sécurité) et le contrôle macro « un secret en clair saute-t-il aux yeux ? » du Tech Lead.

## Contrat de vérification (`checks`)

```yaml
checks:
  motifs_interdits:
    # affectation directe d'un secret à une valeur littérale non-référencée
    - "(?i)(password|passwd|pwd)\\s*[:=]\\s*['\\\"]?[^\\s'\\\"$]{6,}"
    - "(?i)(token|api[_-]?key|secret|access[_-]?key)\\s*[:=]\\s*['\\\"]?[A-Za-z0-9/_+.-]{12,}"
    - "(?i)(-----BEGIN [A-Z ]*PRIVATE KEY-----)"
  exceptions_tolerees:
    # convention _FILE (secret monté depuis un fichier / Vault, jamais en clair)
    - "*_FILE"
    # référence Vault / variable d'environnement / secret Docker (pas une valeur en clair)
    - "${...}"
    - "vault:*"
    - "/run/secrets/*"
```

> **Ne lit ni ne recopie jamais la valeur détectée** : le signal indique **l'emplacement** (fichier + ligne + clé) et le **type de motif**, pas le contenu du secret (garde-fou « aucun secret dans les commentaires / notifications »).

## ADR de service

- `*` et accents graves sont ignorés ; les libellés `jeton`, `clé d'API`, `clé secrète`, `clé privée`, « mot de passe … » et « secret … » sont reconnus, ainsi que les noms collés à un préfixe (`dbpassword`, `clientSecret`, `authkey`).
- Tableaux avec ou sans `|` initial, toutes colonnes.
- Tableaux, sauf comparatifs et catalogues (1re colonne « Critère » ou « ID », aucune colonne de valeur) : pour un paramètre au nom de secret, chaque colonne « valeur » (à défaut la 2e) porte une clé de la liste `vault` de `.a-valider/*/*/parametres.json`, une référence, une durée, ou `oidc`, `local`, `forwardauth`, `none`, `aucun`, `oui`, `non`, `true`, `false`, `généré`, `refusés`, `à renseigner`.
- Un nom en `MAJUSCULES_SOULIGNÉ` absent de la liste `vault` n'est pas exempté. `parametres.json` absent ou illisible : aucune exemption.
- Non détecté : une valeur sans guillemets faite de lettres seules, hors des colonnes contrôlées ci-dessus (prose, listes, blocs de code, autres colonnes, tableaux comparatifs).
- La liste des noms est limitée : `PSK`, `Clé SSH`, `Clé de chiffrement`, `encryptionKey`, `signingKey`, `masterKey`, `Identifiants` ou `Motdepasse` ne sont pas reconnus. Un suffixe en camelCase (`passwordProd: …`) n'est reconnu que dans un tableau.
- Sans `--path`, le balayage couvre toutes les ADR de `architecture/decisions/`, anciennes comprises.

## Sortie (piste d'audit)

Verdicts : `✅` conforme · `⚠️` motif détecté · `⛔` indisponible (SG-2, jamais lu comme conforme). Source tracée (SG-5).

```
Sensor plaintext-secret — <fichier>   (source : homelab/sensors/sensors/plaintext-secret.md @ <commit>)
- verdict : ✅ aucun secret en clair détecté | ⚠️ motif suspect : <fichier:ligne clé + type, jamais la valeur> | ⛔ indisponible : <motif>
```

## Garde-fou

- **Advisory par défaut** : signale un motif suspect **sans jamais divulguer la valeur**, ne bloque pas hors scope sécuritaire.
- **ADR de service** : un écart bloque sur tous les scopes, par la consigne de [`service-adr`](../../common/stages/cadrage/service-adr.md) Step 4 (le dispatcher rapporte toujours la sévérité du scope).
- **Bloquant sur `security-patch` / `new-stack`** (décision humaine + contrôle sécurité Analyste QA) : un motif détecté **arrête l'avancée** jusqu'à correction ou levée humaine explicite tracée.
- Même bloquant, le sensor **ne remplace pas** l'audit de sécurité de l'Analyste QA (niveau `renforcé`) ni la validation humaine (SG-3).
- **Parsing statique uniquement** (SG-4) : détection par motif, jamais de résolution ni de lecture de secret Vault.
