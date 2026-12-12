# Pièges de Laya et règles d'usage

Source : guide d'usage Laya, section « Common mistakes ». Chaque piège a une règle ; les mesures citées viennent d'un essai sur une cinquantaine de documentations réelles (checkpoint `multilingual`, questions en français).

| Piège | Règle |
| --- | --- |
| Plus de 20 options dans une question | Une question `choice` garde 20 options au plus. Au-delà : `head_max_len`, ou réduire d'abord les candidats (`predict_shortlist`). `laya_measure` ne gère que `noul`. |
| Texte coupé | Le serveur lit 512 jetons par défaut sur le checkpoint anglais. Cibler l'extrait (une fenêtre autour des termes de chaque question, quelques milliers de caractères : la mémoire du service croît avec la taille, de 2,3 Go à 3 000 caractères à 3,4 Go à 20 000 sur un hôte de 8 Go) et fournir `max_len` dans le contrat. `usage.truncated`, `state_tokens_dropped` ou `truncated_questions` renseignés : **échec fermé**, jamais de décision sur un texte partiel. |
| Texte ou questions non anglais sur le checkpoint anglais | Imposer `model: multilingual` (champ `model` du contrat) quand les questions sont en français. Sans lui, le serveur route selon la langue du document : l'anglais, donc le mauvais checkpoint, avec des abstentions en excès. |
| `score` sur le checkpoint multilingue | Interdit sans mesure : biais de position (le premier niveau est rarement choisi). Mesuré aussi sur `choice` : l'ordre des options change le résultat (même question, `oidc` en premier ou en second). Un `choice` s'accepte seulement lu dans les deux ordres, concordant au seuil. |
| Seuil sur `confidence` | Seuil sur `answer_confidence` (probabilité de la réponse rendue : pour un `noul`, `max(p, 1 − p)`). `confidence` mesure la concentration de la distribution et n'est pas calibrée. |

## Règles complémentaires (mesurées)

- **Seuil à calibrer** : les checkpoints sont sur-confiants ; `multilingual` n'a pas de températures ajustées (avertissement `invalid temperatures` du serveur). Le seuil se choisit sur des exemples étiquetés du workflow appelant, pas par défaut.
- **Un « oui » confirme un thème, pas une fonctionnalité** : Laya répond « oui » à `OIDC` sur un texte qui parle d'authentification par proxy. La mesure l'exige via le champ `preuve` du contrat : avant de retenir un « oui », le terme propre à la question doit figurer dans l'extrait lu par Laya, sinon la réponse vaut « non ».
- **Libellés** : courts, un seul concept, en français. Une consigne de négation (« répondre non si… ») ou un libellé en anglais augmente les scores sur des textes sans rapport.
- **Contrôles à chaque nouveau libellé** : document vide, texte sans rapport, cas sans la fonctionnalité. Un libellé qui répond haut sur ces trois-là est rejeté.
- **Édition payante** : Laya ne distingue pas « gratuit » de « payant » (« disponible gratuitement » et « réservé au payant » obtiennent tous deux plus de 0,9). Le critère se lit par règle lexicale ou par l'humain.
