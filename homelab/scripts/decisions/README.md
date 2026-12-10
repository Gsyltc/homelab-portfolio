# Canal Laya Laya — pré-sélection advisory

Expérience **additive et advisory** : elle ne remplace aucun stage, ne modifie
aucun artefact actif du workflow Homelab et ne produit aucun livrable.

- **Canal A** (référence, existant) : le Tech Lead applique la règle canonique
  du stage concerné et consigne la pré-sélection active.
- **Canal B** (Laya, ici) : Laya extrait des *faits* de la documentation
  officielle, puis **la règle déterministe du stage** est appliquée en Python.
  Sortie : `<decision>_laya`, dans un fichier séparé.

L'artefact Laya n'entre dans aucun `produces:` / `consumes:`, aucun sensor,
aucun message A2A et aucun gate. Le canal A reste la seule décision active
pendant toute la phase de test. Promotion ultérieure : ADR dédié + accord
humain explicite, jamais un taux d'accord seul.

## Décisions — un répertoire par décision

Chaque décision garde son contrat, son schéma et sa documentation sous
`homelab/scripts/decisions/<nom-de-la-decision>/`. Les scripts
(règle, comparaison, tests) sont dans `homelab/scripts/decisions/<nom-de-la-decision>/`
pour pouvoir évoluer sans affecter les autres :

| Décision | Répertoire | Artefact Laya | Stage parallèle |
| --- | --- | --- | --- |
| D5 — authentification | [`decisions/auth-preselection/`](auth-preselection/) | `auth_type_preselectionne_laya` | [`auth-preselection-laya`](../../common/stages/initialisation/auth-preselection-laya.md) |
| D6 — base de données | [`decisions/database-preselection/`](database-preselection/) | `database_type_preselectionne_laya` | [`database-preselection-laya`](../../common/stages/initialisation/database-preselection-laya.md) |

Les deux stages sont enregistrés dans le
[`conductor`](../../common/conductor.md) et cadrés par
[ADR-0055](../../../decisions/0055-canal-Laya-laya-preselection-advisory-parallele.md).

## Intégration au workflow

Les stages Layas s'exécutent en Phase 0, **en parallèle** des stages actifs,
avec les mêmes `consumes` et le même `requires_stage:
[deployment-target-preselection]`. Chacun consigne son résultat dans un
commentaire d'issue préfixé `[CANAL LAYA … — ADVISORY]`. Aucune écriture dans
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
  et `routing`, consignés comme preuve dans l'artefact Laya.

Si le service est arrêté, lent ou renvoie une réponse invalide, le script
**échoue fermé** : `humain`, `route: review`, `erreur: ...`. Il ne devine jamais
une valeur par défaut (sauf règle explicite du contrat D5).

## Service Laya

Démarrage, appel générique et arrêt de `laya-serve` : skill `laya` du plugin `architecture-assistant` (`laya_ensure.py`). Ici ne vivent que les décisions (contrats, règles, tests). Arrêt : à l'acceptation du gate léger ([`intent-scope-approval`](../../common/stages/ideation/intent-scope-approval.md) Step 4).

## Verdicts de comparaison

| Verdict | Signification |
| --- | --- |
| `accord` | mêmes types, humain a validé (Keep) |
| `vrai_positif` | Laya a trouvé la valeur retenue après correction |
| `accord_sur_reference_erronee` | les deux canaux ont manqué la correction |
| `faux_positif` | Laya diverge et a tort |
| `abstention_justifiee` | Laya s'est abstenue, l'humain a corrigé |
| `abstention_conservatrice` | Laya s'est abstenue, l'humain a validé |
| `divergence` | divergence sans correction renseignée |

Plan de promotion : échantillon couvrant plusieurs familles d'applications et
au moins deux scopes, zéro `faux_positif` sur `security-patch`, zéro cas où
Laya répond `auto` sur une doc ambiguë, seuil d'accord défini dans l'ADR.
