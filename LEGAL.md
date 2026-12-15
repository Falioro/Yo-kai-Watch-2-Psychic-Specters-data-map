# Avertissement légal

## Absence d'affiliation

Ce projet est un travail de recherche indépendant (rétro-ingénierie,
datamining et documentation). Il n'est en aucun cas affilié, associé, autorisé,
approuvé par Nintendo, Level-5 ou l'une de leurs filiales. Toutes les marques,
logos et noms de jeux cités appartiennent à leurs propriétaires respectifs.

## Ce que ce dépôt contient

Ce dépôt contient uniquement des créations originales : des notes d'analyse, de
la documentation technique (adresses, structures de données, cartographie des
mécanismes) et des scripts Python autonomes (bibliothèque standard uniquement).
Les valeurs numériques citées — offsets, tailles, compteurs, hashes — sont des
**mesures**, pas des assets.

## Ce que ce dépôt ne contient pas

De façon explicite et vérifiable dans l'arborescence comme dans l'historique :

- **aucun fichier du jeu** : ni ROM `.3ds`/`.cia`, ni binaire `.code`, ni
  archive `.fa`, ni `.cfg.bin`, ni `.xq`, ni modèle, texture, son ou vidéo ;
- **aucune sauvegarde** : ni `game1.yw`, ni `head.yw`, ni dump RAM ;
- **aucune clé** : ni `boot9.bin`, ni `movable.sed`, ni clé de chiffrement ;
- **aucun code décompilé recopié** : les scripts sont écrits à partir des
  formats observés, pas extraits du binaire.

Le fichier `.gitignore` bloque ces extensions.

## Aucune distribution de matériel protégé

Ce dépôt ne fournit aucun moyen d'obtenir une copie du jeu. Pour utiliser ces
outils et reproduire les mesures, vous devez disposer de votre propre dump
réalisé à partir d'un exemplaire que vous possédez légalement.
