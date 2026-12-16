# Notebooks pour l'enseignement des mathématiques

Ce glossaire rassemble des notebooks interactifs destinés à l'enseignement des mathématiques. Le glossaire précise le vocabulaire des probabilités utilisé dans les notebooks sur les couples de variables aléatoires et leurs transformations.

## Variables aléatoires

**Couple de variables aléatoires** :
Deux variables aléatoires considérées ensemble, que l'on peut aussi voir comme un vecteur aléatoire à deux composantes.

**Transformation d'un vecteur aléatoire** :
Application d'une fonction à un vecteur aléatoire pour obtenir un nouveau vecteur aléatoire.

## Lois et densités

**Loi jointe** :
Loi de la valeur prise par un **Couple de variables aléatoires** ; elle décrit leur comportement probabiliste conjoint.
_À éviter_ : Loi conjointe

**Densité jointe** :
Fonction qui représente la **Loi jointe** lorsqu'elle admet une densité ; son intégrale sur un domaine donne la probabilité que le couple appartienne à ce domaine.
_À éviter_ : Densité conjointe

**Loi marginale** :
Loi de l'une des composantes d'un **Couple de variables aléatoires**, considérée séparément.

**Densité marginale** :
Densité d'une **Loi marginale** ; lorsqu'une **Densité jointe** existe, elle s'obtient en intégrant celle-ci par rapport à l'autre composante.

**Loi conditionnelle** :
Loi d'une composante sachant une valeur de l'autre ; elle est déterminée à égalité presque partout par rapport à la loi de la variable conditionnante.

**Densité conditionnelle** :
Lorsqu'elles existent, densité d'une **Loi conditionnelle**, obtenue en divisant la **Densité jointe** par la densité marginale de la variable conditionnante là où cette dernière est positive ; cette expression vaut presque partout.

**Indépendance** :
Propriété selon laquelle la **Loi jointe** est le produit des **Lois marginales** ; lorsque les densités existent, cela équivaut à ce que la **Densité jointe** soit le produit des **Densités marginales**, presque partout.

**Support** :
Ensemble des points dont tout voisinage a une probabilité positive selon la loi considérée. Le support décrit la loi, et ne se confond pas avec la fenêtre finie éventuellement montrée dans un graphique.

**Loi normale** :
Famille de lois, univariées ou multivariées, dont toute combinaison linéaire des composantes suit une loi normale univariée ; la loi normale bivariée en est le cas à deux dimensions.
_À éviter_ : Loi gaussienne, gaussienne bivariée

## Transformations

**Changement de variables** :
Méthode de calcul de la densité d'un vecteur aléatoire transformé, faisant intervenir le **Déterminant jacobien** ; pour une transformation non injective, les contributions de tous les antécédents sont prises en compte.

**Matrice jacobienne** :
Matrice des dérivées partielles d'une transformation entre vecteurs.

**Déterminant jacobien** :
Déterminant de la **Matrice jacobienne** ; sa valeur absolue mesure le facteur local de changement d'aire ou de volume et intervient dans un **Changement de variables**.
_À éviter_ : Jacobien seul
