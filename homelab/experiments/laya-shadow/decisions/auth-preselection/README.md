# D5 — canal ombre Laya, pré-sélection de l'authentification

Décision autonome du canal ombre. Vue d'ensemble et règles communes :
[`README.md`](../../README.md). Stage parallèle :
[`auth-preselection-shadow.md`](../../../../common/stages/initialisation/auth-preselection-shadow.md).

- **Canal A** (référence) : le Tech Lead applique le Step 2 de
  [`required-parameters-collection.md`](../../../../common/stages/cadrage/required-parameters-collection.md)
  et consigne `auth_type_preselectionne`.
- **Canal B** (ombre) : Laya extrait des *faits* de la documentation, puis la
  règle déterministe `decide()` est appliquée en Python. Sortie :
  `auth_type_preselectionne_shadow`.

## Contrat v5

`auth-preselection.questions.json` est du JSON — sous-ensemble de YAML 1.2 —
pour rester en bibliothèque standard, comme les scripts de `homelab/scripts/`.
Les questions portent sur des **faits**, jamais sur le type d'auth final.

| Ordre | Question (fait observé) | Impact si « oui » |
|---|---|---|
| 1 | Le service supporte-t-il OIDC, SSO ou OAuth ? | `oidc` |
| 2 | Le service supporte-t-il SAML ? (si 1 non) | `saml` |
| 3 | Le service supporte-t-il LDAP ? (si 1 et 2 non) | `ldap` |
| 4 | Le service supporte-t-il l'authentification locale ? (si 1-3 non) | `local` |
| 5 | Si auth locale disponible, peut-elle être désactivée ? | `forwardauth` (prioritaire sur `local`) |
| — | Aucun mode trouvé | `forwardauth` par défaut, motif `defaut_forwardauth` |

Si Laya s'abstient sur la question dont dépend la décision, le résultat reste
`humain` / `review`. Une abstention sur une question déjà rendue superflue par
un « oui » plus prioritaire ne bloque pas. Toute dérive du contrat (contenu ou
ordre) échoue fermé.

**Traçabilité** : cette règle v5 diffère de RULE-GL-011 et de l'ADR-0024 —
notamment SAML/LDAP, le critère « OIDC gratuit » et le renvoi à l'humain lorsqu'
aucun mode n'est identifié. Le workflow actif n'est pas modifié. Promotion :
[ADR-0055](../../../../../decisions/0055-canal-ombre-laya-preselection-advisory-parallele.md),
ADR dédié et briques aval SAML/LDAP à ré-implémenter.

## Utilisation

Prérequis : `laya-serve` accessible, checkpoint `multilingual` chargé, Python ≥ 3.9.

```bash
# 1. Canal B
python3 homelab/scripts/decisions/auth-preselection/preselection_auth.py \
  --doc /chemin/extrait-doc-officielle.txt \
  --out preselection_shadow.json

# 2. Canal A : le Tech Lead consigne sa décision habituelle dans auth_type_preselectionne

# 3. Comparaison (labels Keep / Modify / Redo du gate léger)
python3 homelab/scripts/decisions/auth-preselection/compare.py --reference auth_type_preselectionne.json \
  --shadow preselection_shadow.json --label keep --out shadow-comparison.json

# Si l'humain a corrigé (Modify / Redo) :
python3 homelab/scripts/decisions/auth-preselection/compare.py --reference auth_type_preselectionne.json \
  --shadow preselection_shadow.json --label modify \
  --correction valeur-retenue.json --out shadow-comparison.json
```

Variables d'environnement : `LAYA_BASE_URL` (défaut `http://127.0.0.1:8000`),
`LAYA_API_KEY_FILE` ou `LAYA_API_KEY` (facultatives). `--doc -` lit sur stdin.

## Tests

```bash
python3 -m unittest -v homelab/scripts/decisions/auth-preselection/test_preselection_auth.py
```

Les tests injectent une réponse Laya factice : aucun serveur, aucun réseau.
Le harnais `homelab/scripts/decisions/auth-preselection/run_actualbudget_excerpt_test.py` rejoue le test réel sur Actual
Budget avec le checkpoint local (`HF_HUB_OFFLINE=1`) ; ses résultats ne sont pas
des livrables et n'entrent dans aucun artefact du workflow.
