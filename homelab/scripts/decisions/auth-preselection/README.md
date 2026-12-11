# D5 : pré-sélection de l'authentification

Règles communes et requête HTTP : [`README.md`](../README.md). Stage : [`auth-preselection-laya`](../../../common/stages/initialisation/auth-preselection-laya.md). Sortie : `auth_type_preselectionne_laya`, traduit en `auth_type_preselectionne` par le stage.

## Contrat v5

`auth-preselection.questions.json` (JSON, bibliothèque standard). Les questions portent sur des faits, jamais sur le type final.

| Ordre | Question (fait observé) | Impact si « oui » |
|---|---|---|
| 1 | Le service supporte-t-il OIDC ? | `oidc` |
| 2 | Le service supporte-t-il SAML ? (si 1 non) | `saml` |
| 3 | Le service supporte-t-il LDAP ? (si 1 et 2 non) | `ldap` |
| 4 | Le service supporte-t-il l'authentification locale ? (si 1 à 3 non) | `local` |
| 5 | Si auth locale disponible, peut-elle être désactivée ? | `forwardauth` (prioritaire sur `local`) |
| - | Aucun mode trouvé, extrait contenant de l'information d'authentification | `forwardauth`, motif `defaut_forwardauth` |

- Abstention sur la question décisive : `humain` / `review`. Une abstention sur une question rendue superflue par un « oui » plus prioritaire ne bloque pas.
- Dérive du contrat (contenu ou ordre) : échec fermé.
- **Information minimale** : le champ `information_minimale` (termes d'authentification : `oidc|openid|saml|ldap|password|login|…`) doit trouver au moins un terme dans l'extrait. Sinon : `humain` / `review`, motif `aucune_information_authentification`, sans appel à Laya ; la règle par défaut `forwardauth` ne s'applique jamais à un texte sans information.
- **Garde de preuve** : les questions 1 à 3 portent un champ `preuve` (`oidc|openid`, `saml`, `ldap`). Terme absent de l'extrait lu par Laya : réponse « non », quel que soit le score ni l'abstention. Laya reconnaît un thème (authentification externe), pas la présence d'une fonctionnalité. Le champ n'est pas envoyé au serveur ; la preuve trouvée est consignée par question (`preuve_trouvee`).
- `saml` et `ldap` ne sont pas implémentés en aval (ADR-0024) : le stage ne les recommande jamais et renvoie à l'humain.
- La règle v5 diffère de RULE-GL-011 (critère « OIDC gratuit »). Cadre : [ADR-0060](../../../../decisions/0060-preselection-laya-authentification-obligatoire.md).

## Utilisation

Prérequis : `laya-serve` joignable (skill `laya`), Python 3.9 ou plus.

```bash
python3 homelab/scripts/decisions/auth-preselection/preselection_auth.py \
  --doc /chemin/extrait-doc-officielle.txt \
  --out preselection_laya.json
```

Variables : `LAYA_BASE_URL`, `LAYA_API_KEY_FILE` ou `LAYA_API_KEY` (facultatives). `--doc -` lit sur stdin. `laya.schema.json` décrit l'artefact.

## Tests

```bash
python3 -m unittest -v homelab/scripts/decisions/auth-preselection/test_preselection_auth.py
```

Réponses factices : aucun serveur, aucun réseau. `run_actualbudget_excerpt_test.py` rejoue un cas réel (Actual Budget) avec le checkpoint local (`HF_HUB_OFFLINE=1`) ; ses résultats ne sont pas des livrables.
