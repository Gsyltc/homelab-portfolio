---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab, Tech Lead Homelab, Architecte de sécurité Homelab
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-27"
supersedes: "0076"
superseded_by: ""
---

# Contrôles déterministes de l'analyse d'impact de version : versions traversées, variables, avis de sécurité et compte-rendu

## Status

Accepted

## Date de création

2026-12-27

## Contexte

- **Problème** : seules les notes de la version visée sont lues, et une rupture introduite par une version intermédiaire passe.
- **Problème** : tout changement de variable d'environnement vaut rupture, mais aucun script ne les compare.
- **Problème** : un avis de sécurité cité dans les notes n'est relevé que par lecture, et l'ordre entre le halt et le passage en `security-patch` n'est pas écrit.
- **Problème** : le compte-rendu est rédigé à la main et son gabarit n'a pas de place pour les enjeux à accepter.
- **Technique** : des notes en texte libre ne permettent pas de comparer des variables ; les contrôles fonctionnent sans réseau.
- **Organisation / humain** : seul l'humain lève un halt, par une acceptation dédiée.
- **Tension** : relever davantage d'impacts ⇄ ne pas bloquer les mises à jour sans enjeu.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Un impact annoncé ou constaté n'est pas manqué | must (3) |
| CRI-002 | Aucun contrôle ne lève un halt | must (3) |
| CRI-003 | Le contrôle est reproductible | should (2) |
| CRI-004 | Peu de collecte et de code pour le gain obtenu | should (2) |

## Décision

Ajouter des contrôles par script, sans nouvelle question Laya. Ils ne peuvent qu'ajouter un motif de halt.

- **Versions traversées** : les notes de chaque version stable après la version actuelle, jusqu'à la version visée incluse, sont lues, un fichier par version. La liste des versions est déclarée ; une version déclarée sans notes lisibles donne un halt.
- **Variables d'environnement** : un script compare le fichier déclaratif amont (`.env.example` ou compose) aux versions actuelle et visée. Un nom ajouté ou retiré, ou une valeur par défaut modifiée, donne le motif `variable_env`. Seuls les noms sont émis.
- **Fichier déclaratif absent** : le script répond « diff indisponible », jamais « aucun changement ». La lecture des notes reste obligatoire.
- **Avis de sécurité** : un identifiant CVE ou GHSA dans une source donne le motif `impact_securite`, donc un halt. L'authentification, l'exposition et les secrets restent jugés à la lecture.
- **Ordre** : le halt précède le passage en `security-patch`. Ce passage ne lève pas le halt et ne remplace pas l'acceptation.
- **Compte-rendu** : un script le compose depuis des données structurées. En cas de halt, il ajoute les enjeux à accepter et la recommandation.

## Conséquences

### Positives

- **POS-001** : une rupture ou un avis de sécurité d'une version intermédiaire est lu et contrôlé.
- **POS-002** : les variables à ajouter, modifier ou retirer sont listées par nom.
- **POS-003** : l'humain voit dans le compte-rendu chaque enjeu qu'il doit nommer.

### Négatives

- **NEG-001** : le script ne vérifie pas que la liste des versions traversées est complète.
  - Mitigation : la liste figure dans le compte-rendu, sous les yeux de l'humain.
- **NEG-002** : un projet sans fichier déclaratif, ou au fichier incomplet, n'a pas de diff fiable.
  - Mitigation : la lecture des notes et le contrat Laya restent appliqués.
- **NEG-003** : un changement de valeur d'exemple peut donner un halt inutile.
- **NEG-004** : une version qui corrige une faille citée donne un halt.
  - Mitigation : une seule acceptation nomme la version et tous les enjeux.
- **NEG-005** : un saut de nombreuses versions demande de collecter autant de sources.

## Alternatives étudiées

### ALT-001 - Garder la version visée et la lecture

Aucun contrôle ajouté.

**Raison du rejet** : les ruptures intermédiaires passent et les variables restent relevées à la main (CRI-001).

### ALT-002 - Mots-clés sur les variables dans les notes

Chercher les termes de variable ou d'option dans les notes, sans fichier amont.

**Raison du rejet** : aucun nom de variable n'est obtenu et les changements non annoncés sont manqués (CRI-001).

### ALT-003 - Questions Laya sur l'authentification, l'exposition et les secrets

Étendre le contrat `version-impact`.

**Raison du rejet** : un corpus et une campagne de mesure sont nécessaires, et le résultat n'est pas une règle fixe (CRI-003, CRI-004).

| Critère | Poids | Référence | ALT-001 | ALT-002 | ALT-003 |
| --- | --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | −3 | −3 | +3 |
| CRI-002 | 3 | 0 | 0 | 0 | 0 |
| CRI-003 | 2 | 0 | −2 | 0 | −2 |
| CRI-004 | 2 | 0 | +2 | +2 | −2 |
| **Total** | | **0** | **−3** | **−1** | **−1** |

## Notes d'implémentation

- **IMP-001** : `version-impact-analysis` : sources des versions traversées et fichier déclaratif amont aux deux versions.
- **IMP-002** : script de comparaison des variables ; lecture seule, aucune valeur émise.
- **IMP-003** : `version_impact_checks.py` : plusieurs sources, motifs `variable_env` et `impact_securite` ; `version_impact_acceptance.py` accepte ces motifs.
- **IMP-004** : ordre halt puis `security-patch` dans la fiche, le scope `service-version-update` et `gates.md`.
- **IMP-005** : script de rendu du compte-rendu.
- **IMP-006** : `sensor.py` (clé `absent_hors_scope`), `gates.md` (`phase1-sortie`), `test_sensors.py` ; manifestes des deux sensors, tests, `CHANGELOG.md` ; `workflow_check.py homelab` sans bloquant.

## Historique des amendements

- `2026-12-27` : précisions issues des revues, décision inchangée.
  - Remplace en partie l'[ADR-0076](0076-laya-impact-de-version.md), ligne « Sources » : « dans les notes de la `Release` de la **version cible** [...] Les notes d'une autre version ne comptent pas ». Les notes de toutes les versions traversées comptent.
  - L'acceptation d'un halt est aussi contrôlée à la sortie de l'Idéation après le passage en `security-patch`.
  - Le compte-rendu dit si les variables ont été comparées ; chaque motif impose son enjeu.
  - Un fichier déclaratif qui renvoie à un autre fichier n'est pas comparé.
  - Avec des services à versions visées différentes, l'acceptation nomme chaque version.
  - Limite : après le passage en `security-patch`, sans fichier d'analyse, le contrôle de l'acceptation répond « sans objet ».
  - Limite : la concordance du compte-rendu avec les sources n'est vérifiée qu'à sa composition.
  - Références ajoutées : ADR-0071 et ADR-0145. Les ADR-0099 et 0111 ne sont pas référencées : la décision ne change ni les noms d'artefacts des gates ni l'écriture de la clé de version.

## Références

- **REF-001** : [ADR-0076 - Halt sur rupture annoncée](0076-laya-impact-de-version.md) — remplace en partie
- **REF-002** : [ADR-0044 - Parcours de mise à jour de version](0044-parcours-service-version-update-gate-leger-unique-ecriture-vault-version.md) — complète
- **REF-003** : [ADR-0085 - Analyse d'impact en Idéation](0085-analyse-d-impact-de-version-en-ideation.md) — dépend de
- **REF-004** : [ADR-0094 - Accord de lancement distinct](0094-gate-leger-version-et-accord-de-lancement-distinct.md) — dépend de
- **REF-005** : [ADR-0063 - Garde de preuve](0063-garde-de-preuve-et-boucle-de-scoring-laya.md) — dépend de
- **REF-006** : [ADR-0071 - Moteur de mesure Laya générique](0071-moteur-de-mesure-laya-generique-dans-la-skill.md) — dépend de
- **REF-007** : [ADR-0145 - Contrôles déterministes du Cadrage](0145-controles-deterministes-du-cadrage-homelab.md) — dépend de
