---
auteurs: Sylvain Goubaud
parties_prenantes: Tech Lead Homelab, Architecte de sécurité Homelab
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-10"
supersedes: ""
superseded_by: ""
---

# Garde de preuve et boucle d'amélioration du scoring des pré-sélections Laya

## Status

Accepted

## Date de création

2026-12-10

## Contexte

- **Problème** : Laya répond « oui » à une question de fonctionnalité sur un texte qui parle du thème sans décrire la fonctionnalité. Mesure hors ligne (49 stacks existantes, checkpoint `multilingual`) : 3 des 5 stacks sans OIDC documenté reçoivent `oidc` avec 0,89 à 0,95 ; un texte sans rapport reçoit `saml` à 1,00.
- **Technique** : les checkpoints sont sur-confiants (`multilingual` n'a pas de températures ajustées) ; le score ne sépare pas les cas. Un `choice` à `criteria` dépend de l'ordre des options.
- **Organisation / humain** : le seuil et les libellés se règlent aujourd'hui à la main, sans trace des corrections humaines.
- **Tension** : décider automatiquement le plus possible ⇄ ne jamais retenir un « oui » sans preuve dans la documentation.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Aucun « oui » confiant sans preuve dans l'extrait | must |
| CRI-002 | Les vrais « oui » restent décidés automatiquement | must |
| CRI-003 | Résultat indépendant de l'ordre des options | should |
| CRI-004 | Réglage auditable, jamais appliqué sans validation humaine | must |

## Décision

Garde de preuve par question, échecs fermés explicites et boucle d'amélioration fondée sur un journal des passages. Ces règles ne font que renvoyer plus de cas à l'humain : aucune ne relâche une règle de sélection.

1. **Garde de preuve** : chaque question de fonctionnalité porte un champ `preuve` (authentification : `oidc|openid`, `saml`, `ldap` ; base de données : nom du moteur ou terme de stockage embarqué). Terme absent de l'extrait lu par Laya : la réponse vaut « non », quel que soit le score ou l'abstention.
2. **Lecture du score** : seuil sur `answer_confidence`, jamais sur `confidence`. `usage.truncated`, `state_tokens_dropped` ou `truncated_questions` renseignés : échec fermé.
3. **Checkpoint imposé** : `model: multilingual` dans la requête, les questions étant en français.
4. **Journal** : chaque passage et chaque validation humaine sont consignés en ajout seul (empreinte de l'extrait, scores, décision, verdict ; ni extrait ni secret).
5. **Amélioration par proposition** : un rapport propose un seuil par question et les gardes trop strictes. Il ne modifie ni contrat, ni seuil, ni règle. Toute modification (seuil, garde, libellé) suit : confirmation humaine, ADR, contrôle sécurité.

## Conséquences

### Positives

- **POS-001** : les « oui » thématiques disparaissent. Sur 49 stacks étiquetées, avec extrait centré sur les termes de preuve et au seuil 0,80 : OIDC, 6 faux « oui » sans garde, 0 avec, 25 vrais « oui » conservés sur 25 ; base de données, de 60 faux « oui » (cinq questions) à 0, 39 vrais « oui » conservés sur 41.
- **POS-002** : un extrait coupé par le serveur ne produit plus de décision.
- **POS-003** : les corrections humaines alimentent une mesure, au lieu de rester sur l'issue.

### Négatives

- **NEG-001** : le terme de preuve est lexical, et les étiquettes de mesure reposent sur la même présence du terme : la garde est favorisée par construction. Une négation (« OIDC n'est pas supporté ») ou une mention en menu passe la garde ; une fonctionnalité nommée autrement (OAuth seul) est écartée.
- **NEG-002** : la garde n'établit pas l'édition (gratuite ou payante) : Laya ne la distingue pas (« gratuit » et « réservé au payant » obtiennent tous deux plus de 0,9). Ce critère se traite séparément.
- **NEG-003** : un seuil n'est valable que pour un checkpoint, un libellé et une version donnés ; le journal impose une recalibration à chaque changement.
- **NEG-004** : le journal est un fichier privé hors dépôt (jamais versionné) ; un échantillon de moins de 20 décisions par question ne donne aucune proposition de seuil.
- **NEG-005** : la règle d'authentification touche un invariant de sélection ; la revue de l'Architecte de sécurité Homelab est requise avant `Accepted`.

## Alternatives étudiées

### ALT-001 - Seuil de confiance seul

Relever `min_confidence` (0,96 sur les mesures).

**Raison du rejet** : supprime les faux « oui » mais perd 2 vrais « oui » sur 9 ; l'écart entre les scores (0,95 et 0,97) est trop étroit pour tenir sur de nouvelles stacks.

### ALT-002 - Questions `choice` à `criteria`

Une option décrite par réponse possible, au lieu d'un `noul`.

**Raison du rejet** : le résultat dépend de l'ordre des options (une même stack passe de 0,73 `sans_oidc` à 0,98 `oidc` quand l'ordre s'inverse) ; faux « non » confiants (jusqu'à 0,96) selon la variante.

### ALT-003 - Règles lexicales seules, sans Laya

Premier terme trouvé dans l'ordre de priorité du contrat.

**Raison du rejet** : 10 faux positifs sur 29 en authentification : la présence d'un mot ne prouve pas la fonctionnalité.

| Critère | Poids | Référence : Laya seule | Décision | ALT-001 | ALT-002 | ALT-003 |
| --- | --- | --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | +3 | +3 | +3 | −3 |
| CRI-002 | 3 | 0 | 0 | −3 | −3 | 0 |
| CRI-003 | 2 | 0 | 0 | 0 | −2 | 0 |
| CRI-004 | 3 | 0 | +3 | 0 | 0 | 0 |
| **Total** | | **0** | **+6** | **0** | **−2** | **−3** |

## Notes d'implémentation

- **IMP-001** : le champ `preuve` est retiré de la requête au serveur ; la preuve trouvée est consignée par question (`preuve_trouvee`).
- **IMP-002** : `decide()` reste rétrocompatible sans garde ni seuil explicite.
- **IMP-003** : la version du contrat n'est pas modifiée par cette décision.
- **IMP-004** : la règle OAuth, l'édition payante et l'ordre de priorité des modes sont traités par une décision séparée.

## Références

- **REF-001** : [ADR-0060 - Pré-sélection Laya de l'authentification](0060-preselection-laya-authentification-obligatoire.md)
- **REF-002** : [ADR-0061 - Pré-sélection Laya de la base de données](0061-preselection-laya-base-de-donnees-obligatoire.md)
- **REF-003** : [Pièges de Laya et règles d'usage](../plugins/general-purpose-assistant/skills/laya/references/pieges.md)
- **REF-004** : [Guide d'usage de Laya](https://laya-ai.com/guides/how-to-use-laya)

## Historique des amendements

- 2026-12-10 : décision acceptée sans la revue de l'Architecte de sécurité Homelab mentionnée en NEG-005, à la demande du responsable de la plateforme. La revue reste à planifier ; la décision ne relâche aucune règle de sélection.
- 2026-12-11 : la skill `laya` passe du plugin `architecture-assistant` au plugin `general-purpose-assistant` ([ADR-0071](0071-moteur-de-mesure-laya-generique-dans-la-skill.md)). Le lien `pieges.md` de REF-003 devient [`plugins/general-purpose-assistant/skills/laya/references/pieges.md`](../plugins/general-purpose-assistant/skills/laya/references/pieges.md). La garde de preuve est portée par le moteur de la skill (champ `preuve` du contrat).
- 2026-12-11 (suite) : le journal, le rapport de scoring et l'emplacement des données privées passent du workflow à la skill `laya` ([ADR-0071](0071-moteur-de-mesure-laya-generique-dans-la-skill.md)). Les règles de la boucle (seuil par question, échantillon minimal, contrat le plus récent, aucune modification automatique, ADR et contrôle sécurité) sont inchangées. `record` reçoit désormais le contrat et consigne les valeurs par question ; `verdict` valide la valeur sur le passage consigné.
- 2026-12-16 : le lien de REF-003 vise `plugins/general-purpose-assistant/skills/laya/references/pieges.md`, comme l'amendement du 2026-12-11 le prévoit. Sans changement de décision (HOM-508).
