# Canal ombre Laya — pré-sélection advisory

Expérience **additive et advisory** : elle ne remplace aucun stage, ne modifie
aucun artefact actif du workflow Homelab et ne produit aucun livrable.

- **Canal A** (référence, existant) : le Tech Lead applique la règle canonique
  du stage concerné et consigne la pré-sélection active.
- **Canal B** (ombre, ici) : Laya extrait des *faits* de la documentation
  officielle, puis **la règle déterministe du stage** est appliquée en Python.
  Sortie : `<decision>_shadow`, dans un fichier séparé.

L'artefact ombre n'entre dans aucun `produces:` / `consumes:`, aucun sensor,
aucun message A2A et aucun gate. Le canal A reste la seule décision active
pendant toute la phase de test. Promotion ultérieure : ADR dédié + accord
humain explicite, jamais un taux d'accord seul.

## Décisions — un répertoire par décision

Chaque décision garde son contrat, son schéma et sa documentation sous
`homelab/decisions/<nom-de-la-decision>/`. Les scripts
(règle, comparaison, tests) sont dans `homelab/scripts/decisions/<nom-de-la-decision>/`
pour pouvoir évoluer sans affecter les autres :

| Décision | Répertoire | Artefact ombre | Stage parallèle |
| --- | --- | --- | --- |
| D5 — authentification | [`decisions/auth-preselection/`](../../decisions/auth-preselection/README.md) | `auth_type_preselectionne_shadow` | [`auth-preselection-shadow`](../../common/stages/initialisation/auth-preselection-shadow.md) |
| D6 — base de données | [`decisions/database-preselection/`](../../decisions/database-preselection/README.md) | `database_type_preselectionne_shadow` | [`database-preselection-shadow`](../../common/stages/initialisation/database-preselection-shadow.md) |

Les deux stages sont enregistrés dans le
[`conductor`](../../common/conductor.md) et cadrés par
[ADR-0055](../../../decisions/0055-canal-ombre-laya-preselection-advisory-parallele.md).

## Intégration au workflow

Les stages ombres s'exécutent en Phase 0, **en parallèle** des stages actifs,
avec les mêmes `consumes` et le même `requires_stage:
[deployment-target-preselection]`. Chacun consigne son résultat dans un
commentaire d'issue préfixé `[CANAL OMBRE … — ADVISORY]`. Aucune écriture dans
`preselection.json` ni dans `.a-valider/`, aucun sensor, aucun gate, aucune
question à l'humain.

**Écart D5** : la règle v5 (SAML/LDAP sélectionnables, `forwardauth` par défaut)
diffère de RULE-GL-011 et de l'ADR-0024. Le stage ne les modifie pas : il mesure
et compare. **D6** suit la règle canonique du stage `database-preselection`, sans
déviation. Toute promotion passerait par un ADR dédié, la ré-implémentation des
briques aval SAML/LDAP pour D5 et un gate humain.

## Ce qu'est la requête HTTP des scripts

```python
req = urllib.request.Request(
    "http://127.0.0.1:8000/v1/systemone",
    data=json.dumps(body).encode("utf-8"),
    headers={"content-type": "application/json", ...},
    method="POST",
)
with urllib.request.urlopen(req, timeout=120) as response:
    payload = json.load(response)
```

- `http://127.0.0.1:8000` — **loopback** : `laya-serve` tourne dans le homelab.
  Aucun appel à GitHub, OpenAI, Multica ou un service externe. `LAYA_BASE_URL`
  permet de viser `http://laya-serve:8000` en Swarm.
- `/v1/systemone` — endpoint « System 1 » : classification rapide d'un contexte
  par un lot de questions. Ce n'est **pas** un agent qui raisonne : une passe,
  des probabilités, pas de génération de texte.
- `body` contient `state = {"documentation": <extrait de la doc officielle>}`
  (50 000 caractères max), `questions` (le contrat `noul` de la décision),
  `min_confidence` et `max_len`.
- `headers` — `authorization: Bearer <clé>` n'est ajouté **que** si le serveur
  l'exige (`LAYA_API_KEY_FILE`, secret Vault monté en fichier, prioritaire, ou
  `LAYA_API_KEY`). Aucune clé en dur.
- La réponse contient `answers.<question>.noul`, l'état d'abstention, `usage`
  et `routing`, consignés comme preuve dans l'artefact ombre.

Si le service est arrêté, lent ou renvoie une réponse invalide, le script
**échoue fermé** : `humain`, `route: review`, `erreur: ...`. Il ne devine jamais
une valeur par défaut (sauf règle explicite du contrat D5).

## Verdicts de comparaison

| Verdict | Signification |
| --- | --- |
| `accord` | mêmes types, humain a validé (Keep) |
| `vrai_positif` | l'ombre a trouvé la valeur retenue après correction |
| `accord_sur_reference_erronee` | les deux canaux ont manqué la correction |
| `faux_positif` | l'ombre diverge et a tort |
| `abstention_justifiee` | l'ombre s'est abstenue, l'humain a corrigé |
| `abstention_conservatrice` | l'ombre s'est abstenue, l'humain a validé |
| `divergence` | divergence sans correction renseignée |

Plan de promotion : échantillon couvrant plusieurs familles d'applications et
au moins deux scopes, zéro `faux_positif` sur `security-patch`, zéro cas où
l'ombre répond `auto` sur une doc ambiguë, seuil d'accord défini dans l'ADR.
