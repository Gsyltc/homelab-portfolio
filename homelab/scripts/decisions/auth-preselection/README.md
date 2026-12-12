# D5 : pré-sélection de l'authentification

Règles communes : [`README.md`](../README.md). Moteur : skill `laya`. Stage : [`auth-preselection-laya`](../../../common/stages/initialisation/auth-preselection-laya.md). Sortie : `auth_type_preselectionne_laya`, traduit en `auth_type_preselectionne` par le stage.

## Contrat v6

`auth-preselection.questions.json` : questions et règle `etapes` (bloc `regle`). Les questions portent sur des faits, jamais sur le type final.

| Ordre | Question (fait observé) | Impact si « oui » |
|---|---|---|
| 1 | Le service supporte-t-il OIDC ? | `oidc` |
| 2 | Le service supporte-t-il la connexion par OAuth 2.0 ? (si 1 non) | `oidc` |
| 3 | Le service supporte-t-il SAML ? (si 1 et 2 non) | `humain` (`saml_non_implemente`), sauf édition payante |
| 4 | Le service supporte-t-il LDAP ? (si 1 à 3 non) | `humain` (`ldap_non_implemente`), sauf édition payante |
| 5 | Le service supporte-t-il l'authentification locale ? (si 1 à 4 non) | `local` |
| 6 | Si auth locale disponible, peut-elle être désactivée ? | `forwardauth` (prioritaire sur `local`) |
| - | Aucun mode trouvé | `forwardauth`, motif `defaut_forwardauth` |
| - | Extrait sans aucun terme d'authentification | `forwardauth`, motif `defaut_forwardauth_sans_information`, sans appel à Laya |

- Abstention sur la question décisive : `humain` / `review`. Une abstention sur une question rendue superflue par un « oui » plus prioritaire ne bloque pas.
- Dérive du contrat (contenu ou ordre) : échec fermé.
- **Information minimale** : le champ `information_minimale` (termes d'authentification) doit trouver au moins un terme dans l'extrait. Sinon : `forwardauth` par défaut, sans appel à Laya ; le stage signale l'absence d'information.
- **Garde de preuve** : les questions 1 à 4 portent un champ `preuve`. Terme absent de l'extrait lu par Laya : réponse « non », quel que soit le score ni l'abstention. Laya reconnaît un thème (authentification externe), pas la présence d'une fonctionnalité. Le champ n'est pas envoyé au serveur ; la preuve trouvée est consignée par question (`preuve_trouvee`).
- **OAuth 2.0** : preuve étroite (`oauth` voisin de `login`, `sign in`, `provider`, `SSO`, `authentication`), pas `oauth` seul : les jetons d'API et les fournisseurs d'identité citent « OAuth » sans offrir la connexion.
- **Édition payante** : le champ `exclusion_payante` (signal d'offre payante à moins de 150 caractères d'un terme du mode : OIDC ou OAuth, SAML, LDAP) exclut ce mode ; la chaîne continue et l'exclusion est consignée (`decision.exclusions`, `preuve.edition_payante` par mode). Laya ne distingue pas l'édition : lecture lexicale. Le signal doit figurer dans l'extrait : fournir aussi la page des éditions ou tarifs de l'outil (`--page`).
- `saml` et `ldap` ne sont pas implémentés en aval (ADR-0024) : la règle les renvoie à l'humain, jamais recommandés.
- Règle : [ADR-0065](../../../../decisions/0065-regle-authentification-laya-v6.md) (remplace la règle v5 d'[ADR-0060](../../../../decisions/0060-preselection-laya-authentification-obligatoire.md)) et [ADR-0066](../../../../decisions/0066-aucune-information-authentification-forwardauth.md).

Tests : [`test_contract_auth.py`](../test_contract_auth.py) (réponses simulées, aucun réseau). `run_actualbudget_excerpt_test.py` rejoue un cas réel (Actual Budget) avec le checkpoint local (`HF_HUB_OFFLINE=1`) ; ses résultats ne sont pas des livrables. `laya.schema.json` décrit l'artefact.
