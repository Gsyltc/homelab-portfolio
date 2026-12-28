---
auteurs: Sylvain Goubaud
parties_prenantes: ""
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-28"
supersedes: "0112"
superseded_by: ""
---

# homelab : lint des fichiers avant la livraison Git

## Status

Accepted

## Date de création

2026-12-28

## Contexte

- **Problème** : une livraison a été poussée avec un pipeline GitLab en échec, et ni la production des fichiers ni la livraison Git ne prévoient de lint.
- **Technique** : le dépôt de travail définit des hooks Git (`pre-commit`, `.yamllint`, `terraform_fmt`).
- **Technique** : un reformatage change l'empreinte `sha256` d'un fichier que l'humain a déjà validé.
- **Métier** : les linters passent avant le commit ; l'humain n'est alerté que si l'écart persiste.
- **Tension** : ne publier que la version validée ⇄ ne pas redemander une validation pour un simple reformatage.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Aucun commit ni push d'un fichier en écart de lint | must |
| CRI-002 | Le producteur d'un fichier corrige son fichier | must |
| CRI-003 | Un contrôle ne modifie jamais ce qu'il vérifie | must |
| CRI-004 | Aucune sollicitation humaine pour un changement de forme | should |

## Décision

Chaque type de fichier a un formateur, un outil de lint et un contrôle de passage ; les hooks Git contrôlent ensuite le commit complet.

1. **Trois éléments par type** :
   - le **formateur** met le fichier en forme ;
   - l'**outil de lint**, en lecture seule, vérifie le formatage ;
   - le **contrôle de passage**, en lecture seule, valide la fin de la production.

| Type | Formateur | Lint | Contrôle de passage |
| --- | --- | --- | --- |
| Docker Compose | Prettier, sans repli des lignes (`--print-width 10000`) | `yamllint -c .yamllint` | `lint-compose` |
| Terraform (`.tf`, `.tfvars`) | `terraform fmt` | `terraform fmt -check` | `lint-terraform` |
| Ansible | `ansible-lint --fix` | `ansible-lint`, profil production, strict | `lint-ansible` |

2. **Production** : chaque producteur n'utilise que les outils de son type. La production est conforme si le formateur et le lint ont été exécutés sur la version rendue **et** si le contrôle de passage est conforme. Un écart, ou un contrôle indisponible, bloque le passage.
3. **Ansible** : les trois éléments sont fournis ; leur producteur sera ajouté plus tard.
4. **Livraison Git** : les hooks Git du dépôt sont lancés avant le commit, sur **tous les fichiers du commit**, sans contournement.
5. **Hook en erreur** : rien n'est commité ni poussé. Le fichier est renvoyé **une seule fois** à son producteur, puis les hooks sont relancés. Les corrections écrites par un hook ne sont pas reprises.
6. **Échec persistant** : ni commit ni push, humain notifié (cause, fichiers, aucune valeur secrète), fichiers conservés. Le reste du traitement continue.
7. **Sans renvoi possible** (hook impossible à exécuter, fichier sans producteur) : même issue que l'échec persistant, directement.
8. **Dépôt sans hook** : la livraison a lieu, avec un avertissement.
9. **Fichier modifié après la validation humaine** :
   - **forme seule** : pas de nouvelle validation ; la différence est tracée et le registre des versions validées est mis à jour, avec les contrôles rejoués sur la nouvelle version ;
   - **toute autre modification** : retour à la validation humaine.
   - **Forme seule** se prouve : pour Terraform, `terraform fmt` donne le même résultat sur les deux versions ; pour YAML, les données lues et les commentaires sont identiques. Sans preuve possible, la modification est traitée comme une modification de fond.

Cette décision remplace en partie [ADR-0112](0112-push-distant-apres-depot-des-fichiers-homelab.md) : la version publiée peut différer de la version validée par la seule forme (décision 6), et un hook en échec donne lieu à un renvoi puis à une notification (décision 7).

## Conséquences

### Positives

- **POS-001** : Un écart de forme est corrigé par le producteur avant la revue et la validation.
- **POS-002** : Tout fichier commité passe les hooks du dépôt.
- **POS-003** : L'humain n'est sollicité que sur un échec ou un changement de fond.
- **POS-004** : Un nouveau producteur dispose de ses trois éléments sans changer la chaîne.

### Négatives

- **NEG-001** : Un échec de pipeline que les hooks ne couvrent pas reste possible.
- **NEG-002** : La livraison dépend des outils installés et du réseau pour télécharger les hooks.
  - Mitigation : notifier l'outil manquant sans renvoyer le fichier.
- **NEG-003** : Une version jamais relue par l'humain peut être publiée.
  - Mitigation : preuve de forme seule obligatoire et différence tracée ; la fusion reste humaine.
- **NEG-004** : La version validée doit être conservée le temps de la comparaison.
  - Mitigation : la copier avant le renvoi au producteur.
- **NEG-005** : Le formatage des fichiers Docker Compose ajoute une dépendance à Node.js et à Prettier.
  - Mitigation : fixer la version de Prettier ; son absence bloque le passage et est signalée.

## Alternatives étudiées

### ALT-001 - Lint à la livraison seulement

**Raison du rejet** : Les écarts sont découverts après la validation humaine.

### ALT-002 - Lint avant le dépôt des fichiers

**Raison du rejet** : Le dépôt de fichiers serait mêlé à un outil Git.

### ALT-003 - Correction automatique à la livraison

**Raison du rejet** : Le producteur ne corrige plus son fichier et un contrôle modifie ce qu'il vérifie.

### ALT-004 - Revalidation humaine après tout reformatage

**Raison du rejet** : L'humain revaliderait des espaces et des alignements.

### ALT-005 - Rejouer les scripts de la CI avant le push

**Raison du rejet** : Les hooks Git suffisent au besoin ; ce rejeu dupliquerait la CI.

### ALT-006 - DCLint pour Docker Compose

**Raison du rejet** : Ses règles d'image et de port lisent mal les ancres, et sa correction impose d'assouplir `.yamllint`.

## Notes d'implémentation

- **IMP-001** : écrire, par type, le formateur, l'outil de lint et le contrôle de passage bloquant, avec leurs tests ; fixer la version de Prettier.
- **IMP-002** : ajouter leur usage aux productions Docker et Terraform et au format de leur retour.
- **IMP-003** : écrire la comparaison « forme seule » en script testé.
- **IMP-004** : ajouter à la livraison Git le lancement des hooks, le renvoi unique et la notification.
- **IMP-005** : à l'acceptation, ajouter à ADR-0112 une entrée d'historique nommant les parties remplacées (décisions 6 et 7).
- **IMP-006** : `CHANGELOG.md`.

## Références

- **REF-001** : [ADR-0112 - Push distant après le dépôt des fichiers](0112-push-distant-apres-depot-des-fichiers-homelab.md) — remplace
- **REF-002** : [ADR-0137 - MR, fusion humaine et alignement local](0137-creation-de-mr-fusion-humaine-et-alignement-local.md) — dépend de
- **REF-003** : [ADR-0155 - Accepter, Corriger, Rejeter](0155-reponses-de-validation-homelab-accepter-corriger-rejeter.md) — dépend de
- **REF-004** : [ADR-0160 - Corrections dans les tâches existantes](0160-ecarts-graves-rappels-et-corrections-dans-les-taches-existantes.md) — dépend de
