---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab, Tech Lead Homelab, Architecte de sécurité Homelab (revue obligatoire)
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-12"
supersedes: ""
superseded_by: ""
---

# Capture des candidats-règles à l'arbitrage humain

## Status

Accepted

## Date de création

2026-12-12

## Contexte

- **Problème** : une règle se capte quand l'humain corrige. Aujourd'hui `gate.py parse` lit chaque Modify et Redo sans rien émettre ; la capture dépend de l'agent, après le gate, dans le stage qui avait proposé la valeur. L'entrée de la boucle d'apprentissage se perd.
- **Technique** : les fiches d'Initialisation prévoient une remontée « en fin de workflow » liée à un gate, alors qu'aucun gate n'y existe.
- **Organisation / humain** : décision Q16 du Responsable de la plateforme. La qualification et la remontée restent à la clôture ([ADR-0067](0067-capitalisation-regles-structurantes-ou-recurrentes.md)).
- **Tension** : capter au plus près de la correction ⇄ ne rien écrire sans validation humaine (SEC-3, SEC-5).

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Aucune règle écrite sans validation humaine explicite ; aucun effet dans le run courant (SEC-3) | must |
| CRI-002 | Aucun secret copié dans un candidat | must |
| CRI-003 | Capture déterministe, sans dépendre de l'agent | should |
| CRI-004 | Pas de doublon avec la qualification de la clôture | should |

## Décision

1. **Capture par script.** `gate.py parse` écrit une ligne `[candidat-règle]` datée par Modify ou Redo : signature, stage source, valeur proposée, valeur retenue, identifiant de décision.
2. **Secrets exclus**, pour la valeur proposée comme pour la valeur retenue.
   - Un champ déclaré secret par la fiche (Vault, mot de passe, jeton) n'est jamais copié : la ligne porte le nom du champ.
   - Un masquage par motif s'applique aussi aux champs libres, car l'humain peut y saisir un secret.
   - Au moindre doute, la valeur est omise et seul le nom du champ est écrit.
3. **Ligne neutralisée.** La valeur retenue vient de l'humain et sera relue par un agent. Chaque candidat tient sur une seule ligne, échappée (aucune balise, aucun saut de ligne), de longueur plafonnée.
4. **Fiches de gate** : un step de capture à la lecture des réponses. Les stages qui proposent déclarent seulement la signature.
5. **Initialisation** : le `## Learn` se limite au journal. Aucune remontée.
6. **Inchangé, à la clôture** : qualification (structurant ou récurrent), message de remontée, contrôle de conflit, confirmation humaine, écriture ([ADR-0067](0067-capitalisation-regles-structurantes-ou-recurrentes.md)). Le rapport de scoring Laya devient un step de la clôture.

## Conséquences

### Positives

- **POS-001** : chaque correction humaine produit un candidat daté et signé, avec son contexte.
- **POS-002** : la capture ne dépend plus de l'agent ni du stage qui proposait la valeur.

### Négatives

- **NEG-001** : plus de lignes de candidats sur l'issue ; la qualification de la clôture les trie.
- **NEG-002** : une signature mal choisie par le stage source masque une récurrence ; elle est relue à la qualification.
- **NEG-003** : la valeur retenue vient de la réponse humaine : donnée non fiable, jamais exécutée ni appliquée dans le run courant, écrite sous forme neutralisée.
- **NEG-004** : le masquage par motif peut omettre une valeur légitime ; le nom du champ reste, et la qualification à la clôture le signale.

## Alternatives étudiées

### ALT-001 - Capture par l'agent après le gate

**Raison du rejet** : dépend de l'agent, perd le contexte de la correction.

### ALT-002 - Remonter immédiatement à l'humain à chaque correction

**Raison du rejet** : ajoute un message par correction ; contredit [ADR-0067](0067-capitalisation-regles-structurantes-ou-recurrentes.md).

## Notes d'implémentation

- **IMP-001** : remplace, dans `homelab/rules/README.md`, le déclencheur « Arbitrage humain » (capture manuelle) pour les Modify et Redo ; les autres déclencheurs sont inchangés. Remplace aussi [ADR-0015](0015-learning-loop-et-regles-persistantes-homelab.md) § 4 (« à chaque validation granulaire, le Tech Lead propose systématiquement ») : la capture se fait par script, la balise `[candidat-règle]` est conservée, la proposition à l'humain reste à la clôture.
- **IMP-002** : tests de `gate.py parse` : un Modify, un Redo, un champ secret déclaré, un secret saisi dans un champ libre, une valeur multiligne ou contenant une balise.
- **IMP-003** : revue de l'Architecte de sécurité Homelab (SEC-1, SEC-3, SEC-5, absence de secret).

## Historique des amendements

- 2026-12-12 : revue de l'Architecte de sécurité Homelab. Premier avis `NEEDS_CHANGES` : détection déterministe des secrets (valeur proposée et retenue), ligne de candidat neutralisée, deux tests ajoutés. Correctifs inscrits ; second avis `OK`.
- 2026-12-27 : le déclencheur de capture à l'arbitrage est décrit dans `homelab/common/protocols/learning-loop.md`. Sans changement de décision (HOM-602).
- `2026-12-27` — Remplacée en partie par [ADR-0155](0155-reponses-de-validation-homelab-accepter-corriger-rejeter.md) : les réponses qui produisent un candidat-règle sont `Corriger` et `Rejeter`.

## Références

- **REF-001** : [ADR-0067 - Capitalisation des règles](0067-capitalisation-regles-structurantes-ou-recurrentes.md)
- **REF-002** : [ADR-0015 - Boucle d'apprentissage Homelab](0015-learning-loop-et-regles-persistantes-homelab.md)
- **REF-003** : [ADR-0078 - Rôles de phase](0078-roles-de-phase-observer-quoi-comment.md)
