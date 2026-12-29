---
auteurs: Sylvain Goubaud
parties_prenantes: ""
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-19"
supersedes: ""
superseded_by: ""
---

# Revues de sécurité fondées sur l'impact critique, impacts identifiés avant la validation de la proposition

## Status

Accepted

## Date de création

2026-12-19

## Contexte

- **Problème** : la première validation humaine d'une demande porte sur la proposition de spécification. À ce moment, aucun impact de sécurité n'est identifié et aucune revue indépendante n'a eu lieu. La sécurité entre dans la conception après coup.
- **Problème** : une modification sans décision d'architecture écrite n'a aucune revue de sécurité avant le contrôle final.
- **Problème** : deux revues de cohérence (maquettes, besoins) s'ajoutent aux revues de la décision et du contrôle final sans valeur propre.
- **Technique** : le script d'impacts de sécurité s'exécute aujourd'hui pendant la conception, après la validation de la proposition. Il lit des sources (classification des données, diagrammes) qui n'existent pas encore avant la conception.
- **Technique** : le plancher de sécurité interdit qu'un script conditionne, remplace ou court-circuite la revue de sécurité.
- **Métier** : « Security First » : la sécurité est intégrée dès l'origine, sans ajouter de validation humaine.
- **Organisation / humain** : la règle de l'espace de travail sur le contrôle de sécurité nomme encore l'architecte de cybersécurité, alors que la revue indépendante est portée par le reviewer de sécurité.
- **Tension** : sécurité dès l'origine ⇄ nombre de validations humaines et délai d'attente.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Aucune validation humaine ajoutée | must |
| CRI-002 | Plancher de sécurité intact : un script n'allège jamais une revue | must |
| CRI-003 | Impacts de sécurité connus avant la première validation humaine | must |
| CRI-004 | Critère d'impact critique déterministe et testable | must |
| CRI-005 | Auteur de la décision jamais son propre relecteur | must |
| CRI-006 | Doute ou service absent traité comme un risque, jamais ignoré | must |
| CRI-007 | Peu de revues sans valeur propre | should |

## Décision

Le flux des revues est fixé comme suit. Aucune décision n'ajoute de validation humaine : les revues nouvelles n'ont pas de validation propre et leurs rapports sont affichés aux validations existantes.

1. **Revues de cohérence retirées** : plus de revue de cohérence des maquettes ni des besoins. Restent la revue de la décision d'architecture, le contrôle final unique et la revue du plan de déploiement.
2. **Impacts avant la validation de la proposition** : le script d'impacts de sécurité s'exécute sur le brouillon de la proposition, avant sa validation humaine. Les impacts sont affichés avec la proposition. Les exigences de sécurité retenues reçoivent leur delta et leur tâche avant cette validation.
   - Sans proposition de spécification, le script s'exécute avant la validation des choix de conception.
   - Avant la conception, la classification des données et les diagrammes n'existent pas : leur absence est consignée comme `a_relancer`, jamais comme absence d'impact. Cette entrée est affichée à la validation de la proposition comme « non évalué ».
   - Le script est relancé une fois ces sources produites. La relance est **obligatoire** avant la validation de la décision d'architecture ; sous `express` et `poc` (conception limitée aux Steps 1 et 1b, sans document des données), avant la validation unique de Construction. Une entrée toujours absente à la relance devient un impact à confirmer.
   - La commande `verifier` retourne le code 1 tant qu'un `a_relancer` est ouvert.
   - Chaque exécution recalcule le bloc `revue` à partir des impacts. Un impact critique ou un doute apparu après la validation de la proposition déclenche la revue de la décision complète, ou, sans décision écrite, la revue ciblée sur les choix de conception.
3. **Impact critique, calculé par le script** : un impact est critique s'il relève d'une élévation de privilèges, d'une altération, d'une usurpation d'identité, d'un renseignement personnel, de données de paiement, d'une nouvelle frontière de confiance, d'une divulgation de secrets ou d'identifiants, ou d'une catégorie OWASP A01, A02 (cryptographie, secrets), A03, A07 (authentification), A08 ou A10 (SSRF), détecté par une question ou une règle. Tout impact à confirmer est un doute. Sont des doutes : l'abstention ou la confiance basse de Laya, une entrée absente, le service indisponible et toute **source tronquée**. Le fichier de sortie porte `critique` par impact et un bloc `revue` : revue ciblée requise, revue de la décision complète.
   - Avant la conception, une détection déterministe sur la demande et le brouillon (renseignement personnel, paiement, intégration ou flux externe, secret) donne un impact critique ou un doute, car la classification et les diagrammes qui déclenchent ces catégories n'existent pas encore.
   - L'extrait lu par Laya contient toujours, en intégralité, la demande de l'humain et le registre ; le brouillon de la proposition ne s'y ajoute que dans la limite restante.
   - Règle de cliquet : `ciblee_requise` et `adr_complete` ne repassent à faux que si un impact est supplanté (source enfin évaluée) ou écarté avec référence au commentaire de l'humain.
4. **Revue de sécurité ciblée de la proposition**, sans validation propre :
   - requise sur impact critique ou doute ;
   - requise pour tout impact quand aucune décision d'architecture écrite n'est nécessaire ;
   - **requise par défaut** : elle n'est écartée que par un bloc `revue` valide, recalculé par le script, portant `ciblee_requise: false`. Un fichier absent, un code retour non nul ou un bloc incohérent valent doute, donc revue requise ;
   - la tâche est ouverte par le coordinateur d'après le fichier, sans jugement, jamais par l'agent qui a lancé le script ;
   - rapport joint à la tâche close, sans mention, un seul réveil du coordinateur ; il est affiché tel quel à la validation de la proposition (sous `express` et `poc`, à la validation unique de Construction, où il peut être la seule revue de sécurité avant cette validation). Un rapport non rendu est affiché comme écart « revue non rendue », jamais comme vert ;
   - aucune boucle : chaque écart devient une ligne Keep / Modify / Redo. Si l'humain écarte un impact, le delta et la tâche créés pour lui sont retirés et `verifier` est relancé.
5. **Revue de sécurité de la décision d'architecture** : sa condition de scope est inchangée (adaptée par défaut, absente ou allégée sous `poc` et `express` selon la matrice stage × scope). Elle devient **complète** sous `security-patch` et `enterprise`, et dès que le script signale un impact critique ou un doute.
6. **Plancher de sécurité** : le script ne peut qu'augmenter la profondeur ou le nombre des revues. La condition de scope de la revue de la décision et celle du contrôle final restent inchangées. **Précision de SG-3**, validée par l'humain avec cet ADR et sans abaissement : « aucun script ne conditionne, ne remplace ni ne court-circuite une revue de sécurité existante ; il peut seulement ajouter une revue ou augmenter la profondeur d'une revue ». Elle est écrite à l'identique dans `reviewer.md` et `governance-security.md`.
7. **Concepteur de sécurité en appui** : l'architecte de cybersécurité co-produit le modèle de menaces et les contrôles de la décision, en appui de la conception. Le reviewer de sécurité reste distinct et indépendant. Les deux reviewers de la décision sont déclarés en appui de la conception mais n'entrent pas dans sa ronde de production. L'exclusion est vérifiable : le message de délégation du Step 2 liste les participants de la ronde, le reviewer atteste dans son rapport n'avoir produit aucune partie de l'artefact, et un contrôle de `stage_lint` (ou un test) refuse un reviewer hors Step 3 parmi les participants.
8. **Règles corrigées** : `RULE-WS-001` devient « Toute modification d'architecture passe par le contrôle sécurité indépendant du Reviewer de sécurité, obligatoire et non substituable, avant la validation humaine. » (origine ADR-0129, date d'acceptation, sans condition ajoutée). Les occurrences modifiées sont : l'en-tête et la règle de `core/rules/workspace.md`, l'étape 4 du cycle de vie et l'exemple de format de `learning-loop.md` (SEC-4, contrôle d'admission des règles de l'espace de travail, pas seulement des modifications d'architecture), et les manifestes des sensors `checklist-progress`, `required-sections-adr` et `required-sections-architecture` qui nomment encore l'Architecte cybersécurité (SG-1 : modification par pull request relue). Les exceptions du reviewer obligatoire couvrent la proposition (revue conditionnelle) et la décision d'architecture.
9. **Principe d'entreprise d'exemple** : le gabarit d'architecture d'entreprise nomme son principe de sécurité « Security First » ; libre de modification par client.

## Conséquences

### Positives

- **POS-001** : les impacts de sécurité sont connus et affichés avant la première validation humaine.
- **POS-002** : un changement sans décision d'architecture écrite reçoit une revue de sécurité ciblée avant le contrôle final.
- **POS-003** : la profondeur de la revue suit le risque (impact critique) et non le seul scope.
- **POS-004** : aucune validation humaine ajoutée ; deux revues sans valeur propre en moins.
- **POS-005** : le critère d'impact critique est calculé et testé, jamais laissé à l'appréciation d'un agent.

### Négatives

- **NEG-001** : le seuil du moteur n'est pas calibré et orienté rappel : la revue ciblée peut se déclencher souvent.
  - Mitigation : elle ajoute une attente, jamais une validation ; la calibration, déjà différée, réduira les faux positifs.
- **NEG-002** : avant la conception, des sources manquent : un impact peut apparaître après la validation de la proposition.
  - Mitigation : signal `a_relancer` affiché « non évalué » à la validation de la proposition, `verifier` en échec tant qu'il est ouvert, relance obligatoire avant la validation de la décision (ou de Construction sous `express` et `poc`), revue complète ou ciblée déclenchée par tout impact apparu à la relance.
- **NEG-003** : le service indisponible donne toujours un doute, donc toujours la revue ciblée.
  - Mitigation : choix assumé (un faux négatif coûte plus qu'un faux positif).
- **NEG-004** : le script s'exécute à deux moments, avec deux jeux d'entrées.
  - Mitigation : même commande, une seule option.
- **NEG-005** : un reviewer déclaré en appui d'une production en ronde pourrait y participer.
  - Mitigation : participants de la ronde listés dans la délégation, attestation d'indépendance du reviewer, contrôle de `stage_lint` ou test.
- **NEG-007** : le défaut « revue requise » (fichier absent, bloc incohérent, source tronquée) augmente le nombre de revues ciblées.
  - Mitigation : choix assumé (échec fermé) ; elle ajoute une attente, jamais une validation ; taux de déclenchement mesuré (IMP-008).
- **NEG-006** : sans proposition ni décision écrite, la revue ciblée porte sur les choix de conception, moins complets qu'une proposition.
  - Mitigation : la revue de la décision reste présente quand elle existe.

## Alternatives étudiées

### ALT-001 - Statu quo

Script pendant la conception, aucune revue avant la décision d'architecture.

**Raison du rejet** : la première validation humaine reste sans analyse de sécurité ; les changements sans décision écrite sont sans revue avant le contrôle final.

### ALT-002 - Revue de sécurité systématique de la proposition

Le reviewer de sécurité relit toute proposition, impact ou non.

**Raison du rejet** : revue sans objet pour la majorité des demandes ; coût et attente non proportionnés au risque.

### ALT-003 - Validation humaine ajoutée pour les impacts

Un point de validation dédié aux impacts avant la proposition.

**Raison du rejet** : contraire à la condition de ne pas ajouter de validation humaine.

### ALT-004 - Impact critique décidé par un agent

L'auteur ou le reviewer qualifie les impacts.

**Raison du rejet** : non reproductible, non testable ; un script déterministe ne peut qu'augmenter la profondeur.

### ALT-005 - Garder le script à la conception et ajouter la revue ciblée après

Impacts après la validation de la proposition, revue avant la décision.

**Raison du rejet** : la première validation humaine resterait sans impacts ni rapport.

## Notes d'implémentation

- **IMP-001** : fiches `mockups` et `requirements-analysis` sans reviewer ni step de revue ; fiche de la proposition : étape des impacts (préparer, lancer, lire, tracer et convertir, delta et tâche par exigence, vérifier après la validation, relancer) puis étape de la revue ciblée ; la fiche de conception garde une étape courte, pour les cas sans proposition, qui renvoie à la procédure.
- **IMP-002** : `core/scripts/security_impact.py` : champ `critique` par impact, bloc `revue` (`ciblee_requise`, `adr_complete`), option `--avant-conception`, docstring ; critères d'impact critique en constantes au début du script.
- **IMP-003** : tests : critique par catégorie (dont A02, A07, A10, STRIDE-S), doute (abstention, confiance basse, entrée absente, troncature), service indisponible, avant la conception, relance (`a_relancer` levé ou converti en doute), fichier absent, bloc `revue` modifié à la main, impact écarté, aucune revue sans impact sous le parcours avec décision écrite, revue ciblée requise pour tout impact sans décision.
- **IMP-009** : `security_impact.py` : `verifier` recalcule le bloc `revue` et retourne 1 si le bloc diffère, si un `a_relancer` est ouvert ou si une revue requise n'a pas de rapport ; extrait de la source : demande et registre intégralement lus avant le brouillon, avertissement « source tronquée » converti en impact à confirmer ; détection avant la conception sur la demande et le brouillon.
- **IMP-010** : proposition : le coordinateur ouvre la tâche d'après le fichier, le rapport est affiché tel quel (écarts bloquants non reformulés, une ligne Keep / Modify / Redo par écart, rapport absent affiché comme écart) ; si l'humain écarte un impact, retrait du delta et de la tâche, puis `verifier`.
- **IMP-011** : `reviewer.md` : encadré « jamais dans l'issue d'origine » amendé pour la revue ciblée (l'artefact revu est la proposition, portée par l'issue d'origine) ; vérification d'indépendance ; `stage_lint` ou test sur les participants de la ronde.
- **IMP-004** : protocoles `reviewer.md`, `governance-security.md`, `stage-definition.md`, `stage-protocol.md` et conducteur : séquence des revues, revue ciblée (parcours du contrôle final : tâche close, sans mention), plancher et précision de SG-3 (Décision 6).
- **IMP-005** : règle `RULE-WS-001` du fichier de règles de l'espace de travail et ses recopies du protocole de la boucle d'apprentissage ; manifestes des trois sensors cités en Décision 8 ; fiches des agents concernés.
- **IMP-006** : gabarit d'architecture d'entreprise : `EA-P-005` renommé « Security First », énoncé conservé jusqu'à fourniture du texte par l'humain ; version du plugin.
- **IMP-007** : amendements datés dans [ADR-0117](0117-controle-final-unique-et-revue-securite-adaptee-des-adr.md), [ADR-0123](0123-impacts-securite-identifies-par-script-combine-a-laya.md), [ADR-0008](0008-alignement-definitions-agents-sur-ai-dlc.md) et [ADR-0009](0009-alignement-fiches-de-stage-sur-ai-dlc.md), à l'acceptation.
- **IMP-008** : suivi daté : calibrer le seuil du moteur et mesurer le taux de revues ciblées déclenchées ; une dérive vers un seuil moins sensible exige une validation humaine tracée (SG-6) ; régénérer le guide d'utilisation de `core`.

## Historique des amendements

- 2026-12-19 : point 4, sous `express` et `poc`, le rapport de la revue de sécurité ciblée de la proposition est affiché au gate de l'ADR quand il y a une ADR, sinon au gate unique de Construction. Voir [ADR-0131](0131-gates-dinception-sous-poc-et-express-et-controle-final-toujours-produit.md).
- 2026-12-29 : décision 4, « rapport joint à la tâche close » est remplacé. La tâche de la revue ciblée passe en revue à la remise ; le coordinateur la clôt après lecture. Le reste est inchangé. Voir [ADR-0163](0163-core-revues-livrees-en-revue-et-reveil-a-la-livraison.md).

## Références

- **REF-001** : [ADR-0117 - Contrôle final unique et revues d'ADR](0117-controle-final-unique-et-revue-securite-adaptee-des-adr.md)
- **REF-002** : [ADR-0123 - Impacts de sécurité identifiés par un script combiné à Laya](0123-impacts-securite-identifies-par-script-combine-a-laya.md)
- **REF-003** : [ADR-0121 - Cycle OpenSpec rattaché aux phases](0121-cycle-openspec-rattache-aux-phases-et-archivage-dans-la-livraison.md)
- **REF-004** : [ADR-0122 - Registre besoins / exigences](0122-registre-besoins-exigences-couverture-de-la-solution-et-matrice-de-tracabilite.md)
- **REF-005** : [ADR-0008 - Alignement des définitions d'agents sur AI-DLC](0008-alignement-definitions-agents-sur-ai-dlc.md)
- **REF-006** : [ADR-0009 - Alignement des fiches de stage sur AI-DLC](0009-alignement-fiches-de-stage-sur-ai-dlc.md)
- **REF-007** : [OWASP Top 10](https://owasp.org/www-project-top-ten/)
- **REF-008** : [STRIDE (Microsoft Threat Modeling)](https://learn.microsoft.com/en-us/azure/security/develop/threat-modeling-tool-threats)
