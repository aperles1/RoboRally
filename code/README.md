# RoboRally

Auteur : Perles Alexis
Date de dernière modification : 30/11/2026
Contenu : Présente l'architecture et les commandes du projet.

Jeu Python (`pygame`) sur un plateau de 12 × 12 cases, où les robots sont joués par un
perceptron à une couche et 16 caractéristiques (12 sur le plateau, 4 sur les adversaires).
L'optimalité du perceptron est mesurée par rapport à mes coups : sur une décision, il est
optimal s'il garde les mêmes 3 cartes que moi.

## Arborescence

```text
entites/            directions, cartes, cases, drapeaux et robots
regles/             moteur du jeu, déplacements, tirs, plateau de base et niveaux de test
affichage/          dessin pygame (fenêtre de jeu et images du dashboard)
ia/                 perceptron, caractéristiques, simulation, contrôleur, entraînement, parties humaines
scripts/            apprentissage sur les niveaux, entraînement sur le plateau, coups humains
modeles/            modèles : niveaux, oracle et humain (ces deux derniers partent des poids initiaux)
parties_humaines/   parties jouées à la main (coups de référence)
donnees_dashboard/  CSV lus par le dashboard
dashboard/          dashboard Streamlit
images/             images utilisées par pygame
main.py             partie jouée par le perceptron
jouer_humain.py     partie où le joueur choisit les cartes
```

## Installation

```bash
pip install -r requirements-dashboard.txt
```

## Commandes

Toutes les commandes se lancent depuis la racine du projet.

1. Apprentissage sur les 6 niveaux de test (crée `modele_niveaux.json` et les CSV des niveaux) :

   ```bash
   python3 scripts/apprentissage.py
   ```

2. Entraînement sur le plateau de base, corrigé par l'oracle, en parties complètes à 4 robots
   (part des poids initiaux, tous nuls (crée `modele_oracle.json`) :

   ```bash
   python3 scripts/entrainer_plateau.py --parties 500
   ```

3. Jouer des parties en choisissant 3 cartes parmi 5 pour chaque robot (clic sur les cartes,
   Entrée pour jouer le tour). Chaque tour est enregistré dans `parties_humaines/` :

   ```bash
   python3 jouer_humain.py              # options : --graine 1234, --plein-ecran
   ```

4. Mesurer l'optimalité du modèle de l'oracle par rapport aux coups humains (écrit `accord_humain.csv`) :

   ```bash
   python3 scripts/evaluer_humain.py
   ```

5. Corriger le perceptron avec les coups humains au lieu de l'oracle, en partant aussi des poids
   initiaux, puis comparer ce modèle humain au modèle de l'oracle (crée `modele_humain.json`) :

   ```bash
   python3 scripts/entrainer_humain.py
   ```

6. Afficher le dashboard (niveaux de test rejoués comme dans le jeu, résultats sur le plateau,
   optimalité, comparaison oracle / humain) :

   ```bash
   streamlit run dashboard/app.py
   ```

7. Regarder une partie jouée par le perceptron (modèle de l'oracle ; `--modele` pour un autre) :

   ```bash
   python3 main.py
   ```

Après un nouvel entraînement ou de nouvelles parties jouées, relancer
`scripts/evaluer_humain.py` et `scripts/entrainer_humain.py`, puis recharger le dashboard.
