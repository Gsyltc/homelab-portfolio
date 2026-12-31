---
name: homelab-vault-access
description: "Accès Vault du Homelab : lire les noms de clés, la présence et la version d'une stack (montages services/ et env_variables/) et réaliser les quatre écritures encadrées sur acceptation humaine explicite (clé de version d'un parcours de mise à jour ; clé de version d'une stack à la création seule, sur la version validée au Cadrage ; clés generable d'une nouvelle stack préfixées to_change ; clés humain à valeur déduite validée). Création seule, jamais d'écrasement. Utiliser dès qu'un secret, une variable ou une clé VERSION d'une stack Vault doit être lu, vérifié ou écrit."
---

# homelab-vault-access

Accès au HashiCorp Vault du Homelab pour les stacks Docker. Il n'existe **pas** de fichier
`.env` : toute valeur provient exclusivement de Vault. La skill est en **lecture seule**, sauf
**quatre écritures encadrées** (clé de version, clé de version à la création seule, clés d'une nouvelle stack).

**Invariant** : aucune valeur de secret n'est affichée, journalisée ni transmise. Sortent
uniquement les **noms de clés**, la **présence**, un **numéro de version** et un **statut**.

## Workflow

- Step 1: Identifier la tâche et lire uniquement le fichier de référence correspondant
- Step 2: Vérifier les prérequis (bash, curl, jq, openssl) et les identifiants AppRole
- Step 3: Lecture : `bash $SKILL_DIR/scripts/vault-read.sh keys|has|version|mounts ...` → code 0 (`has` : 2 = absente, 1 = erreur), jamais un curl en ligne
- Step 4: Écriture : empreinte `--print-digest` montrée et accord humain explicite obtenu
- Step 5: Écriture exécutée avec `--accept-sha256 <empreinte>` (`vault-write-version.sh`, `vault-create-version-key.sh` ou `vault-create-stack-keys.sh`) → code 0, uniquement après l'accord
- Step 6: Compte rendu limité aux noms de clés, présence, version et statut

## Critères de complétion

- [ ] Chaque appel Vault est passé par un script de `scripts/` et se termine avec le code attendu (0 ; pour `has`, 0 présente ou 2 absente).
- [ ] Pour une écriture, l'empreinte `--print-digest` et l'accord humain explicite figurent sur l'issue avant l'exécution avec `--accept-sha256`.
- [ ] Le compte rendu ne contient que des noms de clés, une présence, une version et un statut : aucune valeur de secret, token ou `role_id`.
- [ ] Aucun `curl` en ligne ni secret passé en argument n'apparaît dans les commandes exécutées.

Si un critère échoue, corriger puis relancer la validation avant de continuer.

## Sommaire — lire un seul fichier de référence, celui de la tâche

| Tâche | Fichier à lire | Script |
| --- | --- | --- |
| Comprendre le layout Vault, préparer les identifiants AppRole | [`references/layout-et-identifiants.md`](references/layout-et-identifiants.md) | — |
| Lister les clés d'une stack, vérifier qu'une clé existe, lire la version | [`references/lire.md`](references/lire.md) | `vault-read.sh` |
| Écrire `VERSION` après le « oui » du gate léger unique | [`references/ecrire-cle-version.md`](references/ecrire-cle-version.md) | `vault-write-version.sh` |
| Créer la clé de version d'une stack sur la version validée au Cadrage (sans question) | [`references/creer-cle-version.md`](references/creer-cle-version.md) | `vault-create-version-key.sh` |
| Créer les clés d'une nouvelle stack après le « oui » du gate final | [`references/ecrire-cles-nouvelle-stack.md`](references/ecrire-cles-nouvelle-stack.md) | `vault-create-stack-keys.sh` |
| Comprendre un 403, un 404, un montage, un échec d'authentification | [`references/diagnostic.md`](references/diagnostic.md) | `vault-read.sh mounts` |

Chaque fichier de référence est autonome et se lit **à la demande** : ouvrir uniquement celui de
la tâche, puis appliquer les règles de sécurité ci-dessous. Une section d'écriture ne s'ouvre que
si l'accord humain qu'elle exige est donné ; sinon la lecture suffit.

## Scripts

Toute lecture et toute écriture Vault passent par ces scripts, **jamais par un `curl` en ligne**.
Ils sont exécutables et appelés par les agents au moment où le cas l'exige.

```bash
bash "$SKILL_DIR/scripts/vault-read.sh" --help
bash "$SKILL_DIR/scripts/vault-write-version.sh" --help
bash "$SKILL_DIR/scripts/vault-create-version-key.sh" --help
bash "$SKILL_DIR/scripts/vault-create-stack-keys.sh" --help
```

`$SKILL_DIR` désigne le répertoire contenant ce `SKILL.md`. Prérequis : `bash`, `curl`, `jq` ;
`openssl` pour la génération de secrets. Absents → STOP, le signaler.

Chaque écriture est liée à la décision humaine par `--accept-sha256 <empreinte>` :
`--print-digest` affiche l'empreinte de ce qui sera écrit (noms et catégories pour une stack,
`(stack, clé, version)` pour une clé de version), sans contacter Vault ni écrire. L'agent la
montre avec la décision et la fait confirmer ; une empreinte différente annule l'accord.

Garanties communes : identifiants, token et valeurs transitent par stdin ou par descripteur
(**jamais en argument** visible par `ps`) ; le token est révoqué par un `trap`, succès comme
échec ; aucune valeur n'est écrite sur disque.

## Règles de sécurité absolues

1. **Aucun secret ne doit être divulgué.** Jamais de valeur de secret, de token, de `role_id` ou
   de `secret_id` dans : un commentaire ou un livrable d'issue, une pièce jointe, une
   notification (ntfy ou autre), une sortie de commande partagée, un fichier livrable.
2. Dans les comptes-rendus, ne citer que les **noms de clés** et leur statut (présente / absente /
   écrite / existante / à créer / échec) — jamais les valeurs.
3. Ne pas écrire token ni valeur sur disque. Variables shell seulement, effacées par le `trap`
   des scripts ; pour un appel manuel, `unset` puis révocation.
4. Ne pas logger une commande contenant une valeur sensible ; préférer stdin, descripteurs et
   variables aux arguments en ligne.
5. En fin de tâche, révoquer le token. Les scripts le font par `trap` ; pour un appel manuel :

```bash
curl -sS -X POST -H "X-Vault-Token: $TOKEN" \
  "${VAULT_ADDR}/v1/auth/token/revoke-self"
unset TOKEN VALUE SECRET_ID ROLE_ID
```

1. Si une donnée demandée n'existe pas dans Vault (404), le signaler tel quel — ne pas la deviner
   ni la remplacer par une valeur arbitraire.
2. **Écritures = quatre exceptions.** (a) Les clés de version (`VERSION` /
   `VERSION_<NOM_DU_SERVICE>`) du montage `env_variables/data/<service>`, après acceptation
   humaine explicite, remise de l'ancien numéro sur abandon validé comprise (empreinte propre) ;
   jamais `services/` ni une autre clé. (b) La création des clés `generable`
   et `variable` absentes d'une nouvelle stack, sur « oui » explicite à la décision d'écriture
   des clés ; la valeur `generable` porte le préfixe `to_change-`. (c) La création des clés
   `humain` absentes d'une nouvelle stack, **seulement** avec une valeur déduite validée par
   l'humain à l'Idéation ou au Cadrage, **sans marqueur** ; une clé `humain` sans valeur validée
   n'est pas écrite. (d) La création des clés de version (`VERSION` / `VERSION_<NOM_DU_SERVICE>`)
   absentes d'une stack, sans question, sur la version validée au Cadrage (`--accept-sha256`
   de la ligne de version) ; une clé existante n'est jamais modifiée. Jamais sans acceptation,
   jamais de modification ni de suppression d'une clé existante hors clé de version du parcours (a). Toute autre demande d'écriture est refusée et signalée.
