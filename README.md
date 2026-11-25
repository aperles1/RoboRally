# RoboRally

Auteur : Perles Alexis
Date de dernière modification : 25/11/2026
Contenu : Présente l'architecture et les commandes du projet.

Jeu Python (`pygame`) sur un plateau de 12 × 12 cases, où les robots sont joués par un
perceptron à une couche et 16 caractéristiques (12 sur le plateau, 4 sur les adversaires).
L'optimalité du perceptron est mesurée par rapport à des coups humains : sur une décision,
il est optimal s'il garde les mêmes 3 cartes que le joueur.

## Arborescence

```text
entites/            directions, cartes, cases, drapeaux et robots
regles/             jeu, déplacements, tirs, plateau et niveaux de test
affichage/          dessin pygame
ia/                 perceptron, caractéristiques, simulation, contrôleur, entraînement, parties humaines
scripts/            apprentissage sur les niveaux, entraînement sur le plateau, évaluation de l'optimalité
modeles/            modèle entraîné (modele_perceptron.json)
parties_humaines/   parties jouées à la main (coups de référence)
donnees_dashboard/  CSV lus par le dashboard
dashboard/          dashboard Streamlit
images/             images utilisées par pygame
main.py             partie jouée par le perceptron
jouer_humain.py     partie où vous choisissez les cartes
```

## Installation

```bash
pip install -r requirements-dashboard.txt
```

## Commandes

Toutes les commandes se lancent depuis la racine du projet.

1. Apprentissage sur les 6 niveaux de test (crée le modèle et les CSV des niveaux) :

   ```bash
   python3 scripts/apprentissage.py
   ```

2. Entraînement sur le plateau de base, en parties complètes à 4 robots (poursuit le modèle) :

   ```bash
   python3 scripts/entrainer_plateau.py --parties 500
   ```

3. Jouer des parties en choisissant 3 cartes parmi 5 pour chaque robot (clic sur les cartes,
   Entrée pour jouer le tour). Chaque tour est enregistré dans `parties_humaines/` :

   ```bash
   python3 jouer_humain.py              # options : --graine 1234, --plein-ecran
   ```

4. Mesurer l'optimalité du perceptron par rapport à vos coups (écrit `accord_humain.csv`) :

   ```bash
   python3 scripts/evaluer_humain.py
   ```

5. Afficher le dashboard (niveaux de test rejoués comme dans le jeu, résultats sur le plateau,
   optimalité) :

   ```bash
   streamlit run dashboard/app.py
   ```

6. Regarder une partie jouée par le perceptron :

   ```bash
   python3 main.py
   ```

Après un nouvel entraînement ou de nouvelles parties jouées, relancez
`scripts/evaluer_humain.py` puis rechargez le dashboard.
