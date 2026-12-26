---
auteurs: Sylvain Goubaud
parties_prenantes: ""
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-19"
supersedes: "0038-workflow-core-agnostique-du-harnais.md"
superseded_by: ""
---

# Neutralité de plateforme du workflow `core` : mécanismes concrets dans `plateforme.md` seulement

## Status

Accepted

## Date de création

2026-12-19

## Contexte

- **Problème** : le workflow `core` nomme la plateforme d'exécution dans une soixantaine d'endroits répartis sur 12 fichiers : commandes, syntaxe de mention, identifiants de statut, options. Changer de plateforme exige de modifier tous ces fichiers.
- **Technique** : `plateforme.md` existe déjà et porte les primitives de jointure d'étape et d'étiquette, avec une section réservée à la plateforme actuelle. Le workflow `homelab` applique déjà la règle de neutralité, avec des primitives neutres, cinq statuts neutres et une « mention active » ([ADR-0107](0107-neutralite-de-plateforme-hors-plateforme-md.md)).
- **Technique** : une ADR de 2026 sur une couche d'adaptation du harnais, avec capacités abstraites, détection du harnais et repli sur fichiers, est restée `Proposed` et n'a jamais été implémentée.
- **Technique** : un contrôle de rédaction de workflow signale déjà ces mentions en avis sur `core`.
- **Métier** : l'humain veut corriger ces mentions avant la livraison du contrôle final de workflow.
- **Tension** : comportement inchangé sur la plateforme actuelle ⇄ texte neutre, avec les commandes déplacées dans un autre fichier que les agents doivent charger.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Comportement inchangé sur la plateforme actuelle | must |
| CRI-002 | Un seul fichier à modifier pour changer de plateforme | must |
| CRI-003 | Même règle et même vocabulaire que le workflow `homelab` | should |
| CRI-004 | Coût de mise en œuvre proportionné | should |
| CRI-005 | Repli possible sur une plateforme sans primitive | could |

## Décision

Dans `core`, les mécanismes concrets de la plateforme vivent dans `plateforme.md` seulement. Les autres fichiers emploient des primitives neutres et renvoient vers ce protocole.

1. **Règle** : hors `plateforme.md`, aucun nom d'outil ou de plateforme, aucune commande ni option de commande, aucune syntaxe de lien de mention, aucun identifiant de statut.
2. **Primitives neutres** ajoutées à `plateforme.md` : annuaire d'agents (résolution d'un identifiant), mention active (agent et humain), accusé de déclenchement, piste d'audit, statut (à faire, en cours, en revue, bloqué, terminé), pièce jointe, description de projet. Jointure d'étape et étiquette existent déjà.
3. **Section de la plateforme actuelle** : commandes, syntaxe de mention, correspondance des cinq statuts, résolution des identifiants.
4. **Chargement** : le conducteur charge `plateforme.md` au démarrage ; la délégation rappelle de s'y référer.
5. **Primitive absente** : l'agent s'arrête et demande (halt-and-ask), sans repli sur fichiers.
6. **Exceptions** : `README`, commentaires de code des scripts, noms de sensors, fixtures de tests, nom de la personne qui a demandé une règle.
7. **Remplacement** : l'ADR sur la couche d'adaptation du harnais (jamais acceptée) est remplacée.

## Conséquences

### Positives

- **POS-001** : `core` et `homelab` suivent la même règle et le même vocabulaire.
- **POS-002** : `plateforme.md` devient le seul fichier à modifier pour changer de plateforme.
- **POS-003** : le contrôle final de workflow ne signale plus d'avis de plateforme sur `core`.
- **POS-004** : aucun nouveau protocole ni détection de harnais : on étend un fichier existant.

### Négatives

- **NEG-001** : un agent qui ne charge pas `plateforme.md` perd les commandes et casse la délégation.
  - Mitigation : chargement au démarrage par le conducteur ; rappel dans le protocole de délégation ; constat sur le premier run.
- **NEG-002** : la reformulation peut changer le sens d'une règle de délégation.
  - Mitigation : remplacement terme à terme ; revue de cohérence et revue de sécurité indépendantes ; tests et lint.
- **NEG-003** : les textes sont plus indirects, avec un renvoi de plus.
  - Mitigation : primitives nommées de façon stable, dans une seule table.
- **NEG-004** : pas de repli sur fichiers pour une plateforme sans primitive.
  - Mitigation : halt-and-ask, sans contournement ; un repli pourra faire l'objet d'une décision distincte.

## Alternatives étudiées

### ALT-001 - Statu quo

Laisser les commandes et les mentions de la plateforme dans les fichiers du workflow.

**Raison du rejet** : changer de plateforme reste un chantier sur 12 fichiers ; `core` diverge de `homelab`.

### ALT-002 - Couche d'adaptation du harnais

Capacités abstraites, détection du harnais au démarrage, repli sur fichiers hors plateforme actuelle.

**Raison du rejet** : un protocole d'adaptation et une détection de plus, jamais implémentés ; vocabulaire différent de `homelab`.

### ALT-003 - Gardes « sous la plateforme X » dans chaque fichier

Garder les commandes en place, précédées d'une condition de contexte.

**Raison du rejet** : les commandes restent dispersées ; le but d'un seul fichier à modifier n'est pas atteint.

Comparaison (référence : la décision retenue, notes −1 / 0 / +1 multipliées par le poids) :

| Critère | Poids | Référence | ALT-001 | ALT-002 | ALT-003 |
| --- | --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | 0 | 0 | 0 |
| CRI-002 | 3 | 0 | −3 | 0 | −3 |
| CRI-003 | 2 | 0 | −2 | −2 | −2 |
| CRI-004 | 2 | 0 | +2 | −2 | 0 |
| CRI-005 | 1 | 0 | 0 | +1 | 0 |
| **Total** | | **0** | **−3** | **−3** | **−5** |

## Notes d'implémentation

- **IMP-001** : compléter `plateforme.md` : table des primitives neutres, section de la plateforme actuelle (commandes, syntaxe de mention, correspondance des cinq statuts, accusé de déclenchement).
- **IMP-002** : dans les 12 fichiers touchés, remplacer commande, syntaxe de lien, identifiant de statut et nom de la plateforme par le terme neutre et un renvoi vers `plateforme.md`. Aucun changement de comportement.
- **IMP-003** : le conducteur charge `plateforme.md` au démarrage ; le protocole de délégation rappelle de s'y référer.
- **IMP-004** : reformuler la règle de workspace sur la piste d'audit sans nommer la plateforme ; le nom de la personne dans l'origine de la règle reste.
- **IMP-005** : passer l'ADR remplacée à `Superseded`, avec `superseded_by` vers cette ADR, à l'acceptation.
- **IMP-006** : contrôle textuel hors `plateforme.md` sans reste, `stage_lint` sans écart, tests de `core`, `workflow_check core` sans ⛔ ni avis de plateforme.
- **IMP-007** : contrôle final : script, puis revue de cohérence et revue de sécurité indépendantes, avant la livraison.
- **IMP-008** : entrée de changelog. Facultatif : étendre le contrôle de plateforme du script de contrôle final aux motifs de cette règle (mention, statut, option de commande), avec tests.
- **IMP-009** : critère de réussite : aucune occurrence hors exceptions ; sur le premier run après livraison, délégation et statuts identiques à l'état précédent.

## Historique des amendements

- 2026-12-20 — Statuts neutres : sept termes (à faire, en réserve, en cours, en revue, bloqué, terminé, annulé) ; « en revue » désigne un travail remis, en attente de relecture par un agent ou un humain. Primitive absente : halt-and-ask, sauf deux primitives facultatives (étiquette, statuts personnalisés de l'ADR) dont l'absence ne porte aucune validation humaine ni contrôle de sécurité. Ajout de la primitive « étiquette de notification ». Le hook d'écriture et l'option d'audit par fichier des scripts de sensors restent en vigueur ; ils ne relèvent pas de la décision 5.
- 2026-12-26 — Exceptions (décision 6) étendues à deux familles de commandes, écrites là où elles servent : commandes du harnais local (interpréteur `python3` lançant, avec leurs options, les scripts de `core/scripts/`, de `core/sensors/` et du répertoire `scripts/` de la skill `laya`, racine `$CORE_HOME` ; exécution locale, sans appel à la plateforme d'exécution) et commandes Git locales de mise à disposition (branche, commit, staging par hunk ; aucune commande de publication, de suppression ou de réécriture d'historique). La règle vise la plateforme d'exécution : ses commandes, syntaxes de mention et identifiants de statut restent cantonnés à `plateforme.md`. La décision est inchangée.

## Références

- **REF-001** : [ADR-0107 - Neutralité de plateforme : mécanismes concrets dans `plateforme.md` seulement](0107-neutralite-de-plateforme-hors-plateforme-md.md) — complète
- **REF-002** : [ADR-0038 - Rendre le workflow `core` agnostique du harnais via une couche d'adaptation](0038-workflow-core-agnostique-du-harnais.md) — remplace
- **REF-003** : [ADR-0113 - Agents communs à plusieurs workflows : répertoire `common/agents/`](0113-agents-communs-a-la-racine-common-agents.md) — dépend de
- **REF-004** : [ADR-0133 - Contrôle final de workflow : script de contrôle et revues indépendantes de cohérence et de sécurité](0133-controle-final-de-workflow-script-et-revues-independantes.md) — dépend de
- **REF-005** : [ADR Template de Michael Nygard](https://github.com/joelparkerhenderson/architecture-decision-record)
