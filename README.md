# RoboRally

Auteur : Perles Alexis
Date de dernière modification : 18/11/2026
Contenu : Présente l'architecture et les commandes du projet.

Jeu Python avec affichage `pygame`, sur un plateau de 12 x 12 cases. Les robots sont
joués par un perceptron classique à une couche, entraîné à part sur des niveaux de test.

## Arborescence

```text
entites/            directions, cartes, cases, drapeaux et robots
regles/             jeu, déplacements, tirs, plateau de jeu et niveaux de test
affichage/          dessin pygame
ia/                 perceptron, caractéristiques, simulation, contrôleur et entraînement
scripts/            tests sur les niveaux et entraînement sur le plateau de base
modeles/            modèle JSON du perceptron entraîné
donnees_dashboard/  fichiers CSV pour le dashboard Tableau (voir son LISEZMOI.md)
tests/              tests automatiques (pytest)
images/             images utilisées par pygame
main.py             lancement du jeu
```

Les dépendances suivent un seul sens : `entites <- regles <- ia <- scripts`.

## Le perceptron

- **Modèle** : perceptron de Rosenblatt à une couche. L'activation vaut
  a = b + Σ wᵢ·xᵢ, et la prédiction vaut +1 (bon coup) si a ≥ 0, sinon −1.
  Le robot joue l'action de plus grande activation.
- **Apprentissage par ses propres coups**, sans exploration aléatoire. Chaque coup joué
  reçoit une étiquette selon sa conséquence : +1 si le robot se rapproche de l'objectif ou
  l'atteint, −1 s'il tombe, bute ou s'éloigne. Le perceptron ne corrige ses poids que s'il
  s'était trompé : wᵢ ← wᵢ + η·t·xᵢ.
- **Décision** avec la moyenne des poids rencontrés pendant l'apprentissage (perceptron
  moyenné), qui reste stable même quand les exemples ne sont pas parfaitement séparables.
- **Caractéristiques** : 16 perceptions locales : 12 sur le plateau (rapprochement,
  alignement, blocage, chute, tapis favorable, obstacle devant…) et 4 sur les adversaires
  (exposition aux tirs, tir mortel, ennemi en ligne de mire, case occupée). Le robot ne connaît pas le plus court chemin : c'est au
  perceptron d'apprendre quel poids donner à chacune.

## Commandes

Entraîner et tester le perceptron sur les niveaux, sans affichage. Cette commande produit
`modeles/modele_perceptron.json` et les CSV de `donnees_dashboard/` :

```bash
python3 scripts/tests_apprentissage.py
```

Entraîner le perceptron sur le plateau de base (parties complètes à 4 robots, sans
affichage) pendant un nombre de parties choisi. Par défaut, le script poursuit le modèle
existant et le réécrit :

```bash
python3 scripts/entrainer_plateau.py --parties 200
python3 scripts/entrainer_plateau.py --parties 500 --depart zeros --sortie modeles/modele_plateau.json
```

Le script évalue le modèle sur 50 parties avant et après l'entraînement (option
`--evaluation`), affiche la comparaison et écrit `plateau_parties.csv`,
`plateau_poids.csv` et `plateau_evaluation.csv` dans `donnees_dashboard/`.

Deux règles d'apprentissage sont disponibles (option `--regle`) :

- `main` (par défaut) : à chaque tour, la main de 3 cartes choisie est comparée aux 9 autres
  mains possibles, simulées sur le plateau avec les tirs des ennemis (supposés immobiles).
  Coût d'une main : distance restante + 2 par dégât reçu - 1 par tir réussi, une chute ou
  une destruction étant la pire issue. Si une autre main coûtait moins, le perceptron corrige
  `w <- w + eta * (Phi(meilleure main) - Phi(main choisie))`, où `Phi` est la somme des
  caractéristiques des 3 cartes (perceptron de classement, Collins 2002). Une carte mauvaise
  seule, comme tourner, n'est donc plus punie si elle prépare la suite de la main.
- `carte` : chaque carte est jugée seule (+1 si elle rapproche, -1 sinon), règle de Rosenblatt.

```bash
python3 scripts/entrainer_plateau.py --parties 300 --regle main
python3 scripts/entrainer_plateau.py --parties 300 --regle carte
```

Comparer deux modèles en duel (une équipe par modèle, couleurs échangées à chaque graine) :

```bash
python3 scripts/duel.py modeles/modele_perceptron.json autre_modele.json --graines 200
```

Le modèle livré a été entraîné sur les niveaux (`tests_apprentissage.py`) puis sur 500
parties du plateau de base avec la règle `main` (`--cout-degat 2 --gain-touche 1`).

Afficher le dashboard interactif (4 pages, chaque graphique expliqué) dans le navigateur :

```bash
pip install -r requirements-dashboard.txt
streamlit run dashboard/app.py
```

Il lit les CSV de `donnees_dashboard/` : relancez les scripts ci-dessus puis rechargez la
page pour voir de nouveaux résultats.

Mesurer l'optimalité par rapport à des choix humains :

1. Jouez des parties en choisissant 3 cartes parmi 5 pour chacun des 4 robots, au choix :
   - dans la fenêtre pygame de `main.py` (clic sur les cartes, Entrée pour jouer le tour) :

     ```bash
     python3 jouer_humain.py              # graine au hasard ; --graine 1234, --plein-ecran
     ```

   - ou dans le dashboard, page « 5. Jouer ».

   Chaque tour est enregistré dans `parties_humaines/` (graine de la partie + cartes tirées
   + cartes choisies), au même format dans les deux cas.
2. Comparez le perceptron à vos choix :

   ```bash
   python3 scripts/evaluer_humain.py
   ```

   Chaque partie est rejouée à l'identique ; à chaque décision, le perceptron choisit sa
   main parmi les mêmes 5 cartes, dans le même état de jeu. Le résultat
   (`donnees_dashboard/accord_humain.csv`) s'affiche à la page 4 : part de mains identiques,
   de séquences d'actions identiques et rang de votre main dans le classement du perceptron.

Jouer une partie avec le perceptron entraîné :

```bash
python3 main.py
python3 main.py --modele modeles/modele_perceptron.json
```

Lancer les tests automatiques :

```bash
python3 -m pytest
```

## Niveaux de test

Les plateaux font 7 x 7 cases, avec un robot, un objectif et 8 départs fixes chacun. Il n'y
a aucun hasard : le robot dispose toujours des trois actions.

1. `1_objectif_seul` : plateau vide
2. `2_mur` : un mur entre le robot et l'objectif
3. `3_tapis` : un tapis qui emmène plus vite vers l'objectif
4. `4_trous` : une rangée de trous à contourner
5. `5_tapis_piege` : un tapis qui pousse dans un trou
6. `6_complet` : mur, tapis et trous réunis
