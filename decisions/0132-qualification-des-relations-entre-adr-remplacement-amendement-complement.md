---
auteurs: Sylvain Goubaud
parties_prenantes: ""
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-19"
supersedes: ""
superseded_by: ""
---

# Qualification obligatoire des relations entre ADR : remplacement, amendement, complément

## Status

Accepted

## Date de création

2026-12-19

## Contexte

- **Problème** : une nouvelle ADR qui cite des ADR actives peut les contredire en partie sans que le lien soit qualifié. Rien n'impose de choisir entre remplacer, amender ou compléter.
- **Technique** : une ADR `Accepted` est immuable ; on l'amende par ajout ou on la remplace par une nouvelle ADR (`supersedes` / `superseded_by`). `scripts/adr_index.py` liste les ADR voisines sans rien qualifier et `check` ne vérifie que l'existence des numéros cités.
- **Historique** : sur 132 ADR, aucune incohérence entre une ADR `Superseded` et sa remplaçante. Les ADR 0108 et 0109 déclarent `supersedes` sur 0014, 0079, 0086, 0088, 0091 et 0102, qui restent `Accepted` : remplacement partiel, déjà traité comme un remplacement par l'index.
- **Organisation / humain** : le choix entre remplacer et amender est un jugement de fond, à valider par un humain.
- **Tension** : verdict explicite pour chaque lien ⇄ historique existant à ne pas réécrire.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Chaque lien vers une ADR active reçoit un verdict explicite, validé par un humain | must |
| CRI-002 | Aucune rupture sur les 132 ADR existantes | must |
| CRI-003 | Aucune dépendance entre ensembles de règles indépendants | should |
| CRI-004 | Coût de mise en œuvre limité | should |

## Décision

Tout lien d'une nouvelle ADR vers une ADR active reçoit, avant rédaction, un verdict validé par un humain. Test : « la décision de l'ancienne ADR est-elle encore exacte telle quelle ? ».

| Verdict | Test | Effet |
| --- | --- | --- |
| Remplace | Non, en tout ou en partie | Nouvelle ADR avec `supersedes`. Remplacement total : l'ancienne passe `Superseded` avec `superseded_by`. Remplacement partiel : l'ancienne reste `Accepted` et reçoit une entrée datée dans `Historique des amendements` qui nomme la partie remplacée. |
| Amende | Oui, une information change (précision, valeur, correction) | Pas de nouvelle ADR. Ajout daté dans `Historique des amendements` de l'ancienne. |
| Complète | Oui, et le sujet est nouveau | Nouvelle ADR sans `supersedes`. Lien typé dans `Références`. |
| Dépend de | Simple lien de contexte | Lien typé dans `Références`. |

- **Forme du lien** : `- **REF-NNN** : [ADR-NNNN - titre](fichier.md) — remplace | complète | dépend de`.
- **Détection** : `adr_index.py add <N>` affiche les ADR actives qui partagent un composant avec la nouvelle ADR ou qu'elle cite, comme candidates à qualifier.
- **Contrôle** : `adr_index.py check` signale en **erreur** une ADR `Superseded` sans remplaçante, ou un `superseded_by` dont la cible ne cite pas l'ancienne dans `supersedes`. Il signale en **avertissement** (sortie 0) une ADR qui cite une ADR active sans type de relation, pour les ADR créées à partir de la date de mise en vigueur.
- **Historique** : les ADR antérieures à la date de mise en vigueur sont exemptées de l'avertissement et ne sont pas réécrites.

## Conséquences

### Positives

- **POS-001** : chaque lien entre ADR est qualifié et validé, au moment où l'ADR est préparée.
- **POS-002** : les remplacements partiels, déjà pratiqués, deviennent une règle explicite.
- **POS-003** : les incohérences de statut entre une ADR remplacée et sa remplaçante sont détectées au commit.
- **POS-004** : aucune ADR existante n'est réécrite.

### Négatives

- **NEG-001** : les candidates issues des composants communs produisent des faux positifs.
  - Mitigation : liste courte, simple suggestion, verdict humain.
- **NEG-002** : un lien non typé reste un avertissement et peut être ignoré.
  - Mitigation : le verdict est exigé avant la rédaction de l'ADR, l'avertissement ne sert que de filet.
- **NEG-003** : à la création de l'ADR, les mots-clés ne sont pas encore renseignés ; la détection s'appuie sur les composants et les citations.
  - Mitigation : le contrôle `check` signale ensuite les liens non typés.
- **NEG-004** : le jugement remplace / amende / complète reste humain et peut diverger d'une personne à l'autre.

## Alternatives étudiées

### ALT-001 - Statu quo

Conserver la règle écrite d'immutabilité, sans verdict ni contrôle.

**Raison du rejet** : le choix entre remplacer et amender reste implicite ; les liens non qualifiés ne sont jamais détectés.

### ALT-002 - Erreur bloquante pour tout `supersedes` dont la cible n'est pas `Superseded`

**Raison du rejet** : 7 ADR existantes (0014, 0079, 0086, 0088, 0091, 0102 et 0108) seraient en erreur, car leurs remplacements sont partiels.

### ALT-003 - Verdict calculé par un modèle de langage

Un modèle extrairait des faits des deux décisions, une règle déterministe en tirerait le verdict.

**Raison du rejet** : le contrat n'existe pas et sa fiabilité n'est pas mesurée ; il créerait une dépendance vers un ensemble de règles indépendant. Reportée après mesure sur les paires connues (0055→0060, 0056→0061) et sur les amendements existants.

Comparaison (référence : la décision retenue, notes −1 / 0 / +1 multipliées par le poids) :

| Critère | Poids | Référence | ALT-001 | ALT-002 | ALT-003 |
| --- | --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | −3 | 0 | 0 |
| CRI-002 | 3 | 0 | 0 | −3 | 0 |
| CRI-003 | 2 | 0 | 0 | 0 | −2 |
| CRI-004 | 1 | 0 | +1 | 0 | −1 |
| **Total** | | **0** | **−2** | **−3** | **−3** |

## Notes d'implémentation

- **IMP-001** : documenter le verdict (tableau, test, effets) dans la procédure de modification du dépôt et dans le gabarit de demande de changement, avec le passage verdict → `supersedes` et `Références`.
- **IMP-002** : `adr_index.py add` : afficher les candidates (composants communs, ADR citées, ADR actives seulement).
- **IMP-003** : `adr_index.py check` : erreur de cohérence `Superseded` ⇄ `supersedes` / `superseded_by` ; avertissement de relation non typée pour les ADR créées à partir de la date de mise en vigueur, fixée dans une constante du script à la livraison.
- **IMP-004** : tests dans `scripts/tests/test_adr_index.py` : candidates, les deux contrôles, exemption des ADR antérieures, cas 0108 / 0109.
- **IMP-005** : mettre à jour la description de `check` dans la référence de l'index des ADR.
- **IMP-006** : critère de réussite : `adr_index.py check` sans erreur sur l'historique, avertissements limités aux ADR postérieures à la date de mise en vigueur.

## Historique des amendements

- 2026-12-27 — Remplacé en partie par [ADR-0148](0148-relations-entre-adr-non-typees-bloquantes.md) : un lien non typé vers une ADR active est une erreur de `adr_index.py check`, et non plus un avertissement.

## Références

- **REF-001** : [ADR-0108 - n8n : flux standard, du triage au déploiement](0108-n8n-flux-standard-cadrage-production-validation-application.md) — exemple de remplacement partiel
- **REF-002** : [ADR-0109 - Home Assistant : flux standard, du triage au déploiement](0109-home-assistant-flux-standard-cadrage-production-validation-application.md) — exemple de remplacement partiel
- **REF-003** : [ADR-0061 - Pré-sélection Laya de la base de données obligatoire](0061-preselection-laya-base-de-donnees-obligatoire.md) — exemple de remplacement total
- **REF-004** : [ADR Template de Michael Nygard](https://github.com/joelparkerhenderson/architecture-decision-record)
