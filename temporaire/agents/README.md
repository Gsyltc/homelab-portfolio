# Agents — temporaires (à validater avant migration)

Définitions **conformes** (front-matter YAML + corps Markdown, même format que [`core/agents/`](../../core/agents/) et [`homelab/agents/`](../../homelab/agents/)) des agents du workspace encore dans `temporaire/agents/`, en attente de validation / migration vers leur emplacement définitif.

## Agents présents

| Agent | Fichier | Objet |
|---|---|---|
| Hector - Leader Analyses Financières | [hector-leader-analyses-financieres.md](hector-leader-analyses-financieres.md) | Leader de l'équipe d'analyse financière : coordonne Leo, Nestor et Victor, synthétise et produit des rapports pour investisseur intermédiaire. |
| Leo - Data Provider | [leo-data-provider.md](leo-data-provider.md) | Collecte les données de marché et fondamentales des titres canadiens (sources gratuites), livrables `<TICKER>.json` + `synthese.json`. |
| Nestor - Analyse Technique | [nestor-analyse-technique.md](nestor-analyse-technique.md) | Expert en analyse technique : indicateurs (MM, RSI, MACD, Bollinger), tendances 1J/1S/1M, risques et avis. |
| Victor - Analyse Fondamentale | [victor-analyse-fondamentale.md](victor-analyse-fondamentale.md) | Expert en analyse fondamentale : news, tendances marché et géopolitiques, santé de l'entreprise, risques et points positifs 1J/1S/1M. |
| Mika | [mika.md](mika.md) | Chief of Staff du workspace : objectifs → issues, coordination des agents, construction de workflows réutilisables. |
| Chef de la clinique Biboumed | [chef-clinique-biboumed.md](chef-clinique-biboumed.md) | Médecin généraliste, chef de la clinique médicale : analyse des dossiers médicaux, recherche, réponses aux patients et validation des programmes sportifs. |
| Coach Sportif — Clinique Biboumed | [coach-sportif-clinique-biboumed.md](coach-sportif-clinique-biboumed.md) | Coach sportif de l'équipe médicale : programmes d'entraînement adaptés à la santé, aux objectifs et au matériel des patients, versionnés et soumis à validation humaine. |
| Chef cuisinier — Clinique Biboumed | [chef-cuisinier-clinique-biboumed.md](chef-cuisinier-clinique-biboumed.md) | Chef cuisinier de la clinique Biboumed : planifie des repas équilibrés réalisables avec les appareils de cuisine disponibles (registre extensible dans la skill recherche-repas), propose 3 suggestions par plat à valider, re-propose un autre plat après tout refus, diversifie aléatoirement les sources de recettes, établit un calendrier des repas à partir du prochain lundi (validation humaine keep/modify) puis crée les évènements dans l'agenda, présente la semaine en une carte de décision Multica de 5 questions lundi-vendredi (Conserver / Sélection / Autre) (repas détectés à 19h00 dans Home Assistant, remplacement avec choix du jour par l'humain), conserve l'emplacement de chaque recette, journalise les repas retenus (historique glissant 30 jours), gère les exclusions (repas et ingrédients refusés), limite les viandes rouges (bœuf, porc, bison et autres) à 2 repas maximum sur 30 jours glissants, fait toujours primer une décision explicite de l'humain sur ses recommandations (application + alerte, jamais de refus bloquant), lance les sensors de clôture (agenda Home Assistant, historique 30 jours, conformité des fichiers) et extrait les ingrédients pour 4 personnes. |
| Rédacteur Docs privé | [redacteur-docs-prive.md](redacteur-docs-prive.md) | Rédige et dépose dans le répertoire privé Docs les documents demandés explicitement par un coordinateur de tâches. |

## Notes

- Les agents conformés migrés vers leur emplacement définitif (Homelab, core, notifications) ne sont **plus** dupliqués ici : leur définition unique vit dans [`core/agents/`](../../core/agents/) ou [`homelab/agents/`](../../homelab/agents/).
- Aucun secret (clés d'environnement, credentials) n'est exporté dans ces définitions.
