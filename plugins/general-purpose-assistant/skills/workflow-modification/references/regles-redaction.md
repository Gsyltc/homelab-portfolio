# Règles de rédaction des fichiers d'instruction d'un workflow

Applicables à tout fichier d'instruction créé ou modifié (conducteur, protocole, fiche de stage, scope, sensor, agent, skill).

1. **Prose minimale**, sans perte de sens : économie de tokens, fenêtre de contexte réduite.
2. **Structure** : paragraphes courts, puces ou numérotations, texte clair et simple.
3. **Aucune mention de génération** dans les fichiers.
4. **Agnostique de la plateforme** dans tout le texte. Un comportement propre à une plateforme (ex. Multica) va dans un protocole de plateforme dédié, référencé au besoin.
5. **Pas de doublons ni de redondances.** Garder une redondance seulement si sa suppression risque d'induire les agents en erreur.
6. **500 lignes au plus par fichier d'instruction** (hors code source). Au-delà, plusieurs concepts sont regroupés : les séparer et charger à la demande (lazy loading), le détail en fichiers référencés.
7. **Aucun lien d'ADR dans un fichier de workflow**, sauf les `README` (traçabilité). Les liens entre ADR (rétroliens) sont autorisés.
8. **Cloisonnement** : un fichier ne référence que son propre workflow.
