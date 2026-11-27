# Introduction au Machine Learning — Notes de cours (document d'exemple)

> Document fictif fourni avec Academic Copilot pour la démonstration.

## Chapitre 1 — Qu'est-ce que l'apprentissage automatique ?

L'apprentissage automatique (machine learning) est une branche de l'intelligence artificielle dans laquelle un programme apprend à partir d'exemples plutôt que d'être programmé règle par règle. On fournit à un algorithme un jeu de données d'entraînement ; il en extrait un modèle capable de faire des prédictions sur de nouvelles données.

On distingue trois grandes familles :
- l'apprentissage supervisé : chaque exemple possède une étiquette (la bonne réponse) ;
- l'apprentissage non supervisé : les données n'ont pas d'étiquette, on cherche une structure (groupes, anomalies) ;
- l'apprentissage par renforcement : un agent apprend par essais et erreurs grâce à des récompenses.

## Chapitre 2 — Apprentissage supervisé

En apprentissage supervisé, on distingue la classification (prédire une catégorie, par exemple « spam » ou « non spam ») et la régression (prédire une valeur numérique, par exemple le prix d'un appartement).

Les algorithmes classiques sont la régression linéaire, la régression logistique, les arbres de décision, les forêts aléatoires et les machines à vecteurs de support (SVM). Les réseaux de neurones sont utilisés lorsque les données sont nombreuses et complexes (images, texte, son).

## Chapitre 3 — Évaluer un modèle

On sépare les données en trois ensembles : entraînement (environ 70 %), validation (environ 15 %) et test (environ 15 %). Le jeu de test ne doit jamais servir à régler le modèle : il mesure la performance réelle sur des données inédites.

Les métriques courantes en classification sont l'exactitude (accuracy), la précision, le rappel et le score F1. En régression, on utilise l'erreur quadratique moyenne (MSE) ou l'erreur absolue moyenne (MAE).

La validation croisée (k-fold) découpe les données en k parties : le modèle est entraîné k fois, chaque partie servant une fois de validation. Elle donne une estimation plus fiable quand les données sont peu nombreuses.

## Chapitre 4 — Surapprentissage et sous-apprentissage

Le surapprentissage (overfitting) se produit lorsqu'un modèle apprend « par cœur » les données d'entraînement, y compris leur bruit : il obtient d'excellents résultats en entraînement mais de mauvais résultats sur de nouvelles données. Le sous-apprentissage (underfitting) est l'inverse : le modèle est trop simple pour capter la structure des données.

Pour limiter le surapprentissage, on peut : collecter plus de données, simplifier le modèle, utiliser la régularisation (L1, L2), appliquer le dropout dans les réseaux de neurones, ou arrêter l'entraînement plus tôt (early stopping) lorsque l'erreur de validation remonte.

## Chapitre 5 — Les grands modèles de langage

Les grands modèles de langage (LLM) sont des réseaux de neurones de type Transformer entraînés sur d'immenses corpus de texte pour prédire le mot suivant. Ils peuvent répondre à des questions, résumer ou traduire, mais peuvent aussi « halluciner », c'est-à-dire produire des informations fausses présentées avec assurance.

La génération augmentée par la recherche (RAG) réduit ce risque : avant de répondre, le système recherche les passages pertinents dans une base documentaire et les fournit au modèle, qui doit citer ses sources.
