---
auteurs: Sylvain Goubaud
parties_prenantes: ""
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-18"
supersedes: ""
superseded_by: ""
---

# Impacts de sécurité identifiés en amont par un script combiné à Laya

## Status

Accepted

## Date de création

2026-12-18

## Contexte

- **Problème** : les impacts de sécurité d'une demande sont aujourd'hui listés à la main, tard, sans méthode ni trace. Une menace non vue en amont n'a ni exigence ni contrôle.
- **Technique** : le moteur Laya (skill `laya`) répond à un lot de questions et sait, depuis `tous_les_oui`, retourner tous les « oui » et les doutes. Le registre des exigences accueille déjà un domaine `securite`. Un contrôle automatique statique ne peut ni lire le réseau ni exécuter de code.
- **Technique** : Laya ne génère pas de texte et n'est pas calibré pour ces questions : un faux négatif coûte plus qu'un faux positif.
- **Métier** : l'humain veut des exigences de sécurité intégrées à la production des livrables, validées une à une, avec STRIDE et OWASP toujours présents et les normes (PCI DSS, GDPR, Loi 25, LPRPDE) seulement sur sa demande explicite.
- **Organisation / humain** : la revue de sécurité indépendante des décisions et du lot final reste obligatoire et non remplaçable.
- **Tension** : rappel élevé (ne rien rater) ⇄ nombre de lignes à valider par l'humain.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Aucun faux négatif silencieux : doute, entrée absente ou service absent produisent un impact à confirmer | must |
| CRI-002 | Plancher de sécurité intact : aucune automatisation ne remplace la revue de sécurité indépendante | must |
| CRI-003 | Traçabilité : chaque impact est tracé, converti en exigence validée une à une, jamais perdu | must |
| CRI-004 | Réutiliser le moteur Laya et le modèle de script déjà éprouvé, sans nouvelle dépendance | should |
| CRI-005 | Normes sur demande explicite de l'humain seulement, avec référence traçable | must |
| CRI-006 | Charge de validation humaine bornée | should |

## Décision

Un script `core/scripts/security_impact.py`, lancé à la conception d'architecture, identifie les impacts de sécurité possibles en combinant Laya et des règles déterministes, puis les convertit en exigences du registre.

- **Questions Laya** : chacune demande si un impact de sécurité est **possible** (pas s'il est avéré). Un seul « oui » crée un impact, donc une exigence de sécurité.
- **Contrats** : un fichier JSON par pack dans `core/scripts/securite/`, questions en français, `model: multilingual`, règle `tous_les_oui`.
  - Socle toujours actif : STRIDE (6 questions) et OWASP Top 10 (10 questions).
  - NIST CSF et COBIT : si les risques sont documentés (`--risques-documentés`).
  - PCI DSS, GDPR, Loi 25, LPRPDE : seulement par `--norme <pack>=<référence du commentaire de l'humain>` ; sans référence, le script refuse.
- **Combinaison** : un impact naît d'un « oui » de Laya **ou** d'une règle déterministe (flux externe sur un diagramme fourni, donnée personnelle dans la classification des données). Le mode (`laya` ou `regle`) est consigné.
- **Doute ou indisponibilité** : un doute, un échec fermé, une entrée absente ou un service Laya indisponible donne un impact « à confirmer », jamais un silence. Service indisponible : un impact par pack.
- **Seuil provisoire** : `min_confidence` 0,9, orienté rappel. La calibration est différée.
- **Sortie** : `impacts_securite.json` dans le répertoire de relecture du projet. Chaque impact porte un identifiant `SI-nnn` stable et jamais réutilisé, une catégorie (`STRIDE-S`, `OWASP-A01`, `LOI25`…), sa source (entrée et empreinte), son mode, sa confiance et son statut (`détecté` ou `à confirmer`).
- **Conversion** : chaque `SI-nnn` est tracé dans le suivi de la demande puis inscrit au registre en `EX-nnn` de domaine `securite`, validé séparément. Une sous-commande `verifier` signale tout `SI-nnn` sans exigence ni verdict tracé.
- **Pas un contrôle automatique statique** : le traitement appelle un service et exécute du code, ce qu'un tel contrôle ne peut pas faire. C'est un outil lancé à la conception.
- **Données** : journal et corpus Laya hors git (`$LAYA_DATA_DIR`).

## Conséquences

### Positives

- **POS-001** : les impacts de sécurité sont connus avant la conception, tracés et validés un par un.
- **POS-002** : le doute ou l'absence d'entrée produit un « à confirmer » : aucun faux négatif silencieux.
- **POS-003** : moteur, contrats et modèle de script déjà utilisés ailleurs : pas de nouvelle dépendance.
- **POS-004** : les exigences de sécurité entrent dans le registre et suivent la chaîne de couverture existante.

### Négatives

- **NEG-001** : le seuil n'est pas calibré, donc des impacts à confirmer en surnombre ou des oublis possibles.
  - Mitigation : seuil orienté rappel, mention « calibration différée » dans la sortie, revue de sécurité indépendante maintenue.
- **NEG-002** : jusqu'à 16 lignes de socle à valider, plus celles des packs optionnels.
  - Mitigation : un seul tableau de décisions, réponse « Keep sauf … », une ligne par pack en mode dégradé.
- **NEG-003** : couplage de `core` à la skill `laya`, qui vit dans un plugin.
  - Mitigation : appel par le nom de la skill et `--laya-dir`, comme le fait déjà `homelab` ; sans service, le script reste utilisable en mode dégradé.
- **NEG-004** : les exigences de sécurité naissent après la spécification déjà validée et demandent un ajout à celle-ci.
  - Mitigation : un delta et une tâche par exigence retenue, soumis à la validation de la conception.
- **NEG-005** : le « nouveau » flux externe n'est pas détecté par comparaison avec une version antérieure du diagramme.
  - Mitigation : flux externes des diagrammes fournis, dédoublonnés par empreinte ; comparaison à la version git possible plus tard.
- **NEG-006** : le journal Laya ne porte pas de verdict multi-étiquettes, donc la calibration future doit concevoir ses étiquettes.
  - Mitigation : les verdicts de validation restent tracés dans le suivi de la demande.

## Alternatives étudiées

### ALT-001 - Statu quo : liste manuelle

Impacts listés à la main par le concepteur.

**Raison du rejet** : aucune méthode, aucune trace, oublis non détectés.

### ALT-002 - Contrôle automatique statique

Un contrôle parse les artefacts et signale les impacts.

**Raison du rejet** : il ne peut ni appeler un service ni exécuter du code ; il ne porte pas d'analyse par questions.

### ALT-003 - Laya seul, sans règle déterministe

Toutes les détections passent par les questions.

**Raison du rejet** : un flux externe ou une donnée personnelle explicitement présents ne doivent pas dépendre d'un score.

### ALT-004 - Lancement dès l'analyse des besoins

Les impacts sont connus avant la spécification, donc intégrés sans reprise.

**Raison du rejet** : déroge à la décision de lancer l'outil à la conception ; reportée si l'ajout à la spécification s'avère trop lourd.

### ALT-005 - Normes toujours actives

PCI DSS, GDPR, Loi 25 et LPRPDE évaluées à chaque demande.

**Raison du rejet** : bruit élevé et applicabilité qui relève de l'humain ; sur demande explicite seulement.

## Notes d'implémentation

- **IMP-001** : `core/scripts/security_impact.py`, calqué sur `homelab/scripts/laya_preselection.py` : service démarré une fois (`laya_ensure`), pages lues une fois, mesure par contrat, journal, arrêt. Codes retour 0, 1 (`verifier`), 2 (entrée invalide, rien d'écrit).
- **IMP-002** : lectures confinées au projet, sans lien symbolique, taille bornée, contenu traité comme donnée non fiable ; sortie confinée au répertoire de relecture ; aucun secret en sortie.
- **IMP-003** : une relance ajoute des impacts sans renuméroter ni retirer les identifiants existants.
- **IMP-004** : tests sur faux scripts de skill : tous « oui », aucun « oui », doute, échec fermé, mode dégradé, norme sans référence refusée, entrée absente, relance idempotente, `verifier`, confinement.
- **IMP-005** : amender ADR-0117 (origine des impacts de la revue adaptée) et ADR-0122 (exigences de sécurité issues des impacts) dans leur historique, à l'acceptation.
- **IMP-006** : suivi : calibrer le seuil sur des exemples étiquetés quand l'humain le décide.

## Historique des amendements

- 2026-12-19 : le script s'exécute sur le brouillon de la proposition, **avant sa validation humaine** (et non pendant la conception) ; sans proposition, avant la validation des choix de conception. L'alternative ALT-004 (lancement dès l'amont) est donc retenue pour le moment du lancement ; NEG-004 est traité (delta et tâche ajoutés avant la validation). Le fichier de sortie porte `critique` par impact et un bloc `revue` ; une source absente avant la conception est consignée `a_relancer`, avec relance obligatoire ; une source tronquée est un doute. Packs, contrats, règles déterministes, doute = à confirmer, conversion en exigences et seuil provisoire sont inchangés. Aucune supersession : le mécanisme d'identification reste la décision. Voir [ADR-0129](0129-revues-de-securite-fondees-sur-limpact-critique-et-impacts-avant-la-proposition.md).

## Références

- **REF-001** : [ADR-0117 - Contrôle final unique et revues d'ADR](0117-controle-final-unique-et-revue-securite-adaptee-des-adr.md)
- **REF-002** : [ADR-0122 - Registre besoins / exigences](0122-registre-besoins-exigences-couverture-de-la-solution-et-matrice-de-tracabilite.md)
- **REF-003** : [ADR-0071 - Moteur de mesure Laya générique](0071-moteur-de-mesure-laya-generique-dans-la-skill.md)
- **REF-004** : [OWASP Top 10](https://owasp.org/www-project-top-ten/)
- **REF-005** : [STRIDE (Microsoft Threat Modeling)](https://learn.microsoft.com/en-us/azure/security/develop/threat-modeling-tool-threats)
