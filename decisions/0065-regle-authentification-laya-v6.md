---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-10"
supersedes: "0060-preselection-laya-authentification-obligatoire.md"
superseded_by: ""
---

# Règle d'authentification de la pré-sélection Laya (contrat v6)

## Status

Accepted

## Date de création

2026-12-10

## Contexte

- **Problème** : la règle v5 retenue par l'[ADR-0060](0060-preselection-laya-authentification-obligatoire.md) émet `saml` et `ldap`, que rien en aval ne sait déployer ([ADR-0024](0024-retrait-temporaire-saml-ldap-authentification.md)), et ignore le critère « OIDC gratuit ». Le texte de RULE-GL-011 (`oidc → forwardauth → local`) diffère de la règle réellement exécutée.
- **Technique** : Laya reconnaît un thème, pas la présence d'une fonctionnalité ni l'édition. Mesure du 2026-12-10 sur 49 stacks : « gratuit » et « réservé au payant » obtiennent tous deux plus de 0,9. Sur 24 stacks dont la documentation ne cite pas OIDC, 2 citent LDAP, aucune ne cite SAML, et 2 citent « OAuth » hors connexion (jetons d'API, fournisseur d'identité).
- **Organisation / humain** : OAuth 2.0 de connexion doit valoir `oidc`. Un OIDC réservé à une édition payante n'est pas utilisable.
- **Tension** : décider automatiquement le plus de cas ⇄ ne jamais recommander un mode non déployable ou payant.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | `saml` et `ldap` renvoyés à l'humain par la règle elle-même (échec fermé à la source) | must |
| CRI-002 | Aucun OIDC payant recommandé | must |
| CRI-003 | OAuth 2.0 de connexion reconnu sans faux positif | should |
| CRI-004 | Couverture automatique conservée | nice-to-have |

## Décision

Le contrat v6 remplace la règle v5 d'[ADR-0060](0060-preselection-laya-authentification-obligatoire.md). Le reste d'[ADR-0060](0060-preselection-laya-authentification-obligatoire.md) (voie unique, obligatoire, échec fermé, emplacement des scripts) est repris tel quel.

Ordre de priorité strict :

1. **OIDC**, sinon **OAuth 2.0 de connexion** : `oidc`.
2. **Édition payante** : si un signal d'offre payante figure près d'un terme OIDC ou OAuth, `oidc` est exclu ; de même pour `saml` et `ldap`. La règle continue et l'exclusion est consignée.
3. **SAML ou LDAP** (hors édition payante) : renvoi à l'humain, jamais recommandés ([ADR-0024](0024-retrait-temporaire-saml-ldap-authentification.md)).
4. **Authentification locale** : `local`, ou `forwardauth` si elle est désactivable.
5. **Aucun mode trouvé** : `forwardauth`.

Précisions :

- OAuth 2.0 est une question séparée, à preuve étroite (`oauth` voisin de connexion, fournisseur, SSO ou authentification), pas `oauth` seul.
- L'édition payante se lit par signal lexical dans une fenêtre autour du terme du mode, jamais par Laya. Le signal doit figurer dans le texte lu : la page des éditions ou tarifs de l'outil s'ajoute à la documentation d'authentification.
- La garde de preuve, le seuil et les échecs fermés de l'[ADR-0063](0063-garde-de-preuve-et-boucle-de-scoring-laya.md) s'appliquent.
- Remplace : la règle v5 d'[ADR-0060](0060-preselection-laya-authentification-obligatoire.md) et le texte de RULE-GL-011. Ne modifie pas [ADR-0024](0024-retrait-temporaire-saml-ldap-authentification.md) : le renvoi à l'humain de `saml` et `ldap` en est l'application.

## Conséquences

### Positives

- **POS-001** : aucun type non déployable ou payant n'est recommandé ; l'écart entre le texte de la règle et le code disparaît.
- **POS-002** : OAuth 2.0 de connexion est reconnu, les jetons d'API ne déclenchent pas `oidc`.
- **POS-003** : le renvoi de `saml` et `ldap` à l'humain ne change pas la couverture mesurée (déjà renvoyés avant).

### Négatives

- **NEG-001** : le signal d'édition est lexical ; un mot comme « Enterprise » près d'OIDC exclut `oidc` à tort et renvoie vers `local` ou `forwardauth`. Sa fréquence de faux signal n'est pas mesurée. Sans page des éditions dans le texte lu, aucun signal n'existe : cas mesuré d'une stack dont la page d'authentification ne cite pas l'offre (faux positif `oidc`).
- **NEG-002** : la question OAuth 2.0 n'a pas été calibrée sur une page « OAuth sans OIDC » (absente du corpus).
- **NEG-003** : la règle d'authentification est un invariant de sélection ; la revue de l'Architecte de sécurité Homelab n'est pas faite à l'acceptation.

## Alternatives étudiées

### ALT-001 - Conserver la règle v5

`saml` et `ldap` émis par le script, renvoi à l'humain laissé au traitement aval ; pas de critère d'édition.

**Raison du rejet** : la règle exécutée recommande des types non déployables et un OIDC payant.

### ALT-002 - Critère « gratuit » posé à Laya

Question « disponible dans l'édition gratuite ? » avec garde de preuve.

**Raison du rejet** : Laya ne distingue pas l'édition (plus de 0,9 pour « gratuit » comme pour « payant »).

### ALT-003 - Preuve OAuth sur le terme seul

Question OAuth 2.0 gardée par `oauth`.

**Raison du rejet** : 2 stacks sur 24 sans OIDC citent « OAuth » hors connexion ; faux positifs `oidc`.

### ALT-004 - Retirer SAML et LDAP de la règle

Chaîne `oidc → forwardauth → local`, sans questions SAML ni LDAP.

**Raison du rejet** : une stack qui impose SAML ou LDAP recevrait `forwardauth` ou `local` sans signal ; l'[ADR-0024](0024-retrait-temporaire-saml-ldap-authentification.md) exige le renvoi à l'humain.

Notes pondérées (référence : règle v5 = 0 sur chaque critère ; poids entre parenthèses).

| Critère | Décision | ALT-002 | ALT-003 | ALT-004 |
| --- | --- | --- | --- | --- |
| CRI-001 (3) | +3 | 0 | +3 | -3 |
| CRI-002 (3) | +3 | 0 | +3 | 0 |
| CRI-003 (2) | +2 | 0 | -2 | 0 |
| CRI-004 (1) | 0 | 0 | 0 | +1 |
| **Total** | **+8** | **0** | **+4** | **-2** |

## Notes d'implémentation

- **IMP-001** : contrat `auth-preselection.questions.json` en version 6 (six questions, champs `preuve` et `exclusion_payante`) ; `decide()` et tests mis à jour.
- **IMP-002** : [ADR-0060](0060-preselection-laya-authentification-obligatoire.md) est `Superseded` (`superseded_by` renseigné) ; ses décisions hors règle de sélection sont reprises ici.
- **IMP-003** : RULE-GL-011 réécrite ; les autres textes renvoient à elle.

## Références

- **REF-001** : [ADR-0060 - Pré-sélection Laya de l'authentification](0060-preselection-laya-authentification-obligatoire.md)
- **REF-002** : [ADR-0024 - Retrait de SAML et LDAP](0024-retrait-temporaire-saml-ldap-authentification.md)
- **REF-003** : [ADR-0063 - Garde de preuve et boucle d'amélioration du scoring](0063-garde-de-preuve-et-boucle-de-scoring-laya.md)
- **REF-004** : [ADR-0066 - Aucune information d'authentification : forwardauth](0066-aucune-information-authentification-forwardauth.md)

## Historique des amendements

- 2026-12-10 : décision acceptée sans la revue de l'Architecte de sécurité Homelab mentionnée en NEG-003, à la demande du responsable de la plateforme. La revue reste à planifier.
- 2026-12-11 : le script `preselection_auth.py` et ses tests sont supprimés ; le contrat `auth-preselection.questions.json` porte la règle (bloc `regle`, type `etapes`) et le moteur vit dans la skill `laya` ([ADR-0071](0071-moteur-de-mesure-laya-generique-dans-la-skill.md)). L'ordre de priorité, les exclusions d'édition payante, le renvoi de `saml` et `ldap` à l'humain, le défaut `forwardauth` et l'échec fermé décrits ici sont inchangés (240 000 réponses simulées identiques, rejeu des 49 stacks identique). Seul l'emplacement de la règle (IMP-001 : `decide()` et tests) est modifié.
