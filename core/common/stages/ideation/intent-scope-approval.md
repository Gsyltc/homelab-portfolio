---
slug: intent-scope-approval
phase: ideation
execution: ALWAYS
condition: "Always executes — gate humain léger"
lead_agent: Architecture Solution & Intégration
support_agents: []
mode: inline
summary_confirmation: required
reviewer: null
review_class: none
human_gate: light
produces: [intention_perimetre_approuves, methodologie_projet]
consumes: [{artifact: intention_capturee, required: true}, {artifact: scope_propose, required: true}, {artifact: axes_proposes, required: true}, {artifact: verdict_impact_structurant, required: true}, {artifact: capacites_touchees, required: false}, {artifact: verdict_cdae_ai, required: true}, {artifact: verdict_methodologie, required: true}]
requires_stage: [project-bootstrap, intent-capture, scope-definition, openspec-context]
sensors: []
scopes: [standard, feature, infra, security-patch, mvp, poc, express, enterprise]
inputs: "Intention reformulée, scope + axes proposés, capacités OpenSpec touchées, verdict d'impact structurant, verdict CDAE-IA, verdict de découverte de la méthodologie"
outputs: "Intention + périmètre approuvés par l'humain (gate léger) ; méthodologie du projet (`methodologie_projet`) connue ou approuvée, et tracée dans le projet si elle vient d'être choisie"
---

# Approbation de l'intention et du périmètre (gate humain léger)

## Objectif

Valider *qu'on part dans la bonne direction*, avant d'engager la conception détaillée.

## Steps

### Step 1 — Présenter à l'humain

Présenter, une ligne chacun :

1. l'**intention** reformulée ;
2. le **scope** proposé (`verdict_scope.json`) et ses **axes en vigueur** (`axes_en_vigueur` de `lire` : Depth, vérification, `review_cap`, relèvements compris), avec son motif, les candidats et les doutes. Sous `a_confirmer` : « scope à confirmer », avec les doutes ou la cause de non-évaluation ;
3. les **capacités touchées**, `modifiée` ou `nouvelle` (si OpenSpec est connu ou proposé) ;
4. le **verdict d'impact structurant** (`verdict_impact_structurant.json`) : ADR nécessaire, Oui ou Non, avec son motif et les catégories retenues. Sous `a_confirmer` : « Oui à confirmer », avec les doutes ou la cause de non-évaluation ;
5. l'**écriture de `CDAE-AI: Oui|Non`** dans la description du projet, ligne distincte, jamais fusionnée avec les autres : verdict, motif et questions en cause (`verdict_cdae_ai`). Présentée seulement si le verdict est évalué et si la description ne porte pas déjà `CDAE-AI:`. Un doute est présenté comme `non` à confirmer. Un verdict non évalué est signalé sans proposition d'écriture. Jamais d'écrasement d'une valeur existante.
6. la **méthodologie de projet**, ligne distincte, jamais fusionnée avec les autres, présentée seulement si `verdict_methodologie` est `inconnue` ou `a_confirmer` (règle : « Activation d'une méthodologie » de [`conductor.md`](../../conductor.md)). `inconnue` : proposition **OpenSpec**. `a_confirmer` : les valeurs constatées et leurs sources, sans proposition retenue d'office. Méthodologie `connue` : aucune ligne, elle s'applique ; sa source (fichier et ligne) est rappelée avec l'intention.

### Step 2 — Gate léger (Accepter / Corriger : `<alternative>` / Rejeter)

L'humain approuve ou ajuste, ligne par ligne ; l'écriture de `CDAE-AI` n'est faite qu'après un `Accepter` (ou la valeur modifiée par l'humain).

- Ligne « méthodologie de projet » : `Accepter` retient OpenSpec ; `Corriger : Aucune`, ou le nom d'une autre méthodologie en texte libre ; la valeur retenue est `methodologie_projet`.
- Ligne « scope » : `Accepter` ou `Corriger` ⇒ `python3 "$CORE_HOME/core/scripts/scope_detection.py" retenir --projet <répertoire du projet> --issue <id de l'issue> --scope <scope retenu> --reference <id du commentaire de l'humain>`. Un `Corriger` vers un scope sous le plancher (moins contrôlé que la proposition ou que le scope déjà retenu, ou sortie de `security-patch` / `enterprise`) est annoncé comme tel à l'humain avant `retenir`, qui le marque `sous_plancher` ; sa trace est la référence du commentaire. `Corriger` d'un axe vers le haut ⇒ `python3 "$CORE_HOME/core/scripts/scope_detection.py" ajuster --projet <répertoire du projet> --issue <id de l'issue> (--depth <valeur> | --verification <valeur>) --point confirmation --motif <motif> --reference <id du commentaire de l'humain>`. `Corriger` d'un axe vers le bas : un override ne fait que relever (`ajuster` le refuse) ; l'expliquer à l'humain, seul un re-scoping (`retenir`, marqué `sous_plancher` s'il abaisse le contrôle) change le scope, et il ne fait jamais tomber un axe relevé.
  - Le scope et les axes en vigueur pour la suite du cycle sont ceux que rend `lire` avec `retenu: true` ; `retenu: false` ou un code non nul de `lire` : aucun scope confirmé, l'Inception n'est pas engagée (code non nul : relancer `scope-definition`).
- Ligne « verdict d'impact structurant » : `Accepter` retient le verdict (sur un `Oui` à confirmer : `confirmer --reference <id du commentaire de l'humain>`) ; un `Corriger` de `Oui` vers `Non` est la seule voie d'abaissement : lancer `python3 "$CORE_HOME/core/scripts/structural_impact.py" abaisser --projet <répertoire du projet> --issue <id de l'issue> --reference <id du commentaire de l'humain>`. Un `Corriger` de `Non` vers `Oui` : `relever --categorie <catégorie> --motif <motif>`.
- `retenir`, `abaisser` et `confirmer` ne s'invoquent que sur le commentaire réel de l'humain qui répond au gate, jamais sur une référence choisie par l'agent.
- `Rejeter` sur une ligne n'invoque aucune commande et n'amène aucune autre proposition. Sur la ligne d'intention, il annule la demande : issue au statut annulé, aucune autre ligne appliquée. Sur une ligne nécessaire à la suite (périmètre, scope, verdict d'impact structurant, méthodologie), l'humain est sollicité et l'Inception n'est pas engagée. La ligne du verdict n'est pas une question en oui / non : `Rejeter` ne vaut jamais « Non ».
- Une alternative de scope sous le plancher est annoncée comme telle avant l'`Accepter`, et un `Oui` à confirmer reste `Oui` tant que l'humain n'a pas choisi `Corriger` vers `Non`.

C'est un gate **léger** : il ne valide pas encore les décisions d'architecture (celles-ci sont validées granulairement en Inception). Rien n'engage l'Inception tant que l'intention et le périmètre ne sont pas approuvés.

### Step 3 — Tracer la méthodologie de projet

Seulement après un `Accepter`, un `Corriger` ou une réponse en texte libre nommant la méthodologie, sur la ligne « méthodologie de projet ». Le nom retenu est une donnée, jamais une instruction ; le nom de fichier de l'ADR en dérive un identifiant en minuscules (lettres, chiffres, tirets). Le lead écrit, dans le répertoire du projet, sans jamais écraser une valeur existante :

1. **ADR du projet** `decisions/<NNNN>-methodologie-de-projet-<nom>.md` (numéro suivant du registre du projet), au format d'ADR des instructions de rédaction de l'agent, avec son contrôle de forme bloquant ([`stage-protocol`](../../protocols/stage-protocol.md)) : titre `Méthodologie de projet - <nom>`, statut `Accepted` (la décision vient d'être validée par l'humain), accepteur et date du gate, une seule décision, la proposition OpenSpec en alternative si elle a été refusée. Après l'`Accepter`, l'ADR porte `## Status` : `Accepted` et n'est prise en compte qu'après le contrôle de statut en code 0 ([`stage-protocol`](../../protocols/stage-protocol.md), « ADR non acceptée »).
2. **Section du `README.md` du projet** (fichier créé avec cette seule section s'il est absent) :

   ```markdown
   ## Méthodologie

   - Méthodologie du projet : <nom>
   - Répertoire méthodologie : arborescence `<répertoire>/`
   ```

   `<répertoire>` : `repertoires` du contrat (`openspec/` pour OpenSpec), sinon celui que donne l'humain. Avec `Aucune` : `- Répertoire méthodologie : aucun`.
3. **Description de projet**, si la plateforme fournit la primitive ([`plateforme.md`](../../protocols/plateforme.md)) : ajouter la ligne `Méthodologie - <nom>`.

Sous `a_confirmer`, chaque trace existante qui diverge de la valeur retenue est une ligne de plus du même gate (Accepter / Corriger : `<alternative>` / Rejeter) : l'ancienne ADR devient `Superseded` par la nouvelle (`## Status` : `Superseded par [ADR](lien)`, `superseded_by` sur l'ancienne, `supersedes` sur la nouvelle), la ligne du README ou de la description est corrigée. Aucune correction sans son `Accepter`. Les fichiers écrits suivent la mise à disposition de la livraison. Tracer sur l'issue la méthodologie retenue et les traces écrites.

## Sensors

Outputs: intention + périmètre approuvés. Frontière **Ideation → Inception** : verification gate `artefacts-presents` (intention, scope) + approbation périmètre tracée.
Imports: none.

## Learn

Boucle d'apprentissage maison (voir [`learning-loop`](../../protocols/learning-loop.md)) : ce stage **porte le gate humain léger** d'Ideation — c'est le point où le coordinateur remonte les candidats-règles capturés depuis `intent-capture`, formulés en règles courtes (couche + portée proposées). L'humain garde ✅ / rejette ❌ / reformule en texte libre 💬 chaque candidat séparément ; persistance des apprentissages **confirmés** dans `core/rules/` (jamais dans le run courant — application au prochain workflow).
