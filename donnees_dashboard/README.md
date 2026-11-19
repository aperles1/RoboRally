# Données du dashboard Tableau : apprentissage du perceptron

Auteur : Perles Alexis
Date de dernière modification : 18/11/2026
Contenu : Définit les métriques, décrit chaque fichier CSV et propose la construction du dashboard Tableau.

Les fichiers sont produits par `python3 scripts/tests_apprentissage.py`. Le résultat est
déterministe : relancer le script redonne exactement les mêmes chiffres.

## 1. Le protocole en bref

- **6 niveaux** de 7 × 7 cases, de difficulté croissante : objectif seul, mur, tapis qui
  accélère, trous, tapis qui pousse dans un trou, tout combiné. Chaque niveau a **8 départs
  fixes** (position et orientation). Il n'y a aucun hasard, car le robot dispose toujours
  des trois actions.
- **Époque** : un passage sur tous les départs du ou des niveaux entraînés.
- **Époque 0** : le perceptron vierge (poids nuls).
- **Phase `niveaux`** (époques 1 à 48) : 8 époques sur chaque niveau, l'un après l'autre.
- **Phase `revision`** (époques 49 à 56) : les 6 niveaux à la suite, à chaque époque.
- Après **chaque** époque, le perceptron est évalué sans apprendre sur **tous** les niveaux,
  y compris ceux qu'il n'a pas encore vus. Cela montre le transfert et l'oubli.

## 2. Les métriques retenues et pourquoi

| Métrique | Définition | Ce qu'elle montre |
|---|---|---|
| **Taux de réussite** | départs où l'objectif est atteint ÷ départs du niveau (8) | Le résultat visible : le robot sait-il faire le niveau ? |
| **Précision des décisions** | états où l'action de plus forte activation est optimale ÷ états atteignables | La qualité du perceptron lui-même, case par case, au-delà de la simple réussite |
| **Taux d'erreur de classement** | coups où la prédiction (signe de l'activation) ≠ l'étiquette ÷ coups joués | La courbe classique d'un perceptron : il se trompe de moins en moins |
| **Efficacité** | actions minimales ÷ actions jouées (0 si échec) | Il réussit, mais par le plus court chemin ou en tournant en rond ? |
| **Poids par caractéristique** | poids de décision après chaque époque | Ce qu'il a appris : chaque obstacle fait bouger « son » poids |
| **Variation des poids** | ‖w(t) − w(t−1)‖ | La convergence : plus elle est faible, plus le modèle se stabilise |
| **Échecs silencieux** | épisodes ratés sans aucune correction | La limite de l'apprentissage sans exploration (voir §4) |
| **Causes d'échec** | chutes, temps dépassé, blocages contre un mur | Pourquoi il échoue, et comment ça évolue |

### Calcul détaillé des grandeurs

**Activation et prédiction.** Pour une action décrite par ses caractéristiques
x = (x₁, …, x₁₂), l'activation et la prédiction valent :

    a = b + w₁·x₁ + w₂·x₂ + … + w₁₂·x₁₂
    prédiction = +1 si a ≥ 0, sinon −1

Le robot joue l'action de plus grande activation `a` parmi les trois.

**Étiquette d'un coup**, d'après sa conséquence réelle. On note d la distance en nombre
d'actions jusqu'à l'objectif, murs, trous et tapis compris :

    étiquette = +1 si l'objectif est atteint, ou si d(après) < d(avant) sans chute
    étiquette = −1 sinon (chute, blocage contre un mur, ou éloignement)

**Correction (règle de Rosenblatt).** Seulement si prédiction ≠ étiquette (noté t) :

    w_i ← w_i + η · t · x_i        b ← b + η · t        avec η = 0,1

Exemple : le robot avance vers un trou avec a = 0,2, donc prédiction +1. L'étiquette est
−1 et la caractéristique `chute` vaut x = 1. Le poids devient
w_chute ← w_chute + 0,1 × (−1) × 1 = w_chute − 0,1. Le poids de la chute baisse.

**Poids de décision (perceptron moyenné).** On décide avec la moyenne des poids courants
w⁽¹⁾, …, w⁽ⁿ⁾ observés après chacun des n exemples :

    w_moyen = (w⁽¹⁾ + w⁽²⁾ + … + w⁽ⁿ⁾) / n

**Efficacité.** Si le chemin le plus court fait 6 actions et que le robot en a joué 8,
efficacité = 6 / 8 = 0,75. Elle vaut 1 pour un trajet parfait.

**Variation des poids.** Avec v(t) = (w₁, …, w₁₂, b) à la fin de l'époque t :

    variation(t) = √( Σ_i (v_i(t) − v_i(t−1))² )

## 3. Les fichiers

Les fichiers sont encodés en UTF-8, avec la virgule comme séparateur et le point comme
séparateur décimal. Une ligne d'en-tête nomme les colonnes.

| Fichier | Une ligne = | Colonnes principales |
|---|---|---|
| `epoques.csv` | une époque (57 lignes) | `epoque`, `phase`, `niveau_entraine`, `taux_erreur_entrainement`, `reussite_moyenne_evaluation`, `precision_moyenne`, `echecs_silencieux`, `variation_poids`, `erreurs_cumulees` |
| `evaluations.csv` | une époque × un niveau évalué | `epoque`, `niveau_evalue`, `niveau_deja_vu`, `taux_reussite`, `efficacite`, `precision_decisions`, `chutes`, `temps_depasse`, `blocages` |
| `poids.csv` | une époque × une caractéristique | `epoque`, `caracteristique` (16 + `biais`), `poids` |
| `episodes_entrainement.csv` | un épisode d'entraînement | `epoque`, `niveau`, `depart`, `reussite`, `cause`, `actions_jouees`, `actions_minimum`, `erreurs`, `echec_silencieux` |
| `precision_cases.csv` | une époque × un niveau × un état (x, y, orientation) | `action_choisie`, `optimale` (0/1) |
| `trajectoires.csv` | un coup d'un épisode d'évaluation | `epoque`, `niveau`, `depart_id`, `etape`, `x`, `y`, `action`, `activation`, `etiquette`, `erreur`, `issue` |
| `plateaux.csv` | une case d'un niveau | `niveau`, `x`, `y`, `type_case` (vide/trou/tapis), `direction_tapis`, `mur_nord`…`mur_ouest`, `objectif`, `depart` |
| `niveaux.csv` | un niveau | `niveau`, `ordre`, `description`, nombre de murs, trous et tapis, `actions_minimum_moyennes` |
| `comparaison.csv` | un niveau × une stratégie | `strategie` (`optimale`, `gloutonne`, `perceptron_initial`, `perceptron_final`), `taux_reussite`, `efficacite`, `chutes` |

Les caractéristiques du perceptron sont les suivantes :

| Caractéristique | Valeur |
|---|---|
| `rapprochement` | ½ × (distance à vol d'oiseau avant − après) |
| `alignement` | orientation · direction de l'objectif |
| `avance` | 1 si l'action est Avancer |
| `vitesse` | vitesse de la carte, normalisée |
| `bloque` | 1 si Avancer bute contre un mur ou un bord |
| `chute` | 1 si l'action fait tomber dans un trou |
| `tapis_favorable` | +1 si le tapis pousse vers l'objectif, −1 s'il pousse à l'opposé |
| `obstacle_devant` | 1 si la case devant est un mur, un bord ou un trou |
| `rotation_opposee` | 1 si la rotation annule la précédente |
| `position_deja_visee` | 1 si la case visée a été visitée récemment |
| `action_repetee` | 1 si la même action est jouée trois fois de suite |
| `rotation_sans_avancer` | 1 pour une troisième rotation consécutive |
| `expose_tir` | 0,5 par ennemi qui aurait le robot en ligne de mire sur la case d'arrivée |
| `tir_mortel` | 1 si ces tirs suffisent à détruire le robot (points de vie + bouclier) |
| `cible_en_ligne` | 1 si le premier robot dans la ligne de tir du robot est un ennemi |
| `case_occupee` | 1 si la carte fait avancer vers une case occupée (poussée) |

Les quatre dernières caractéristiques valent 0 dans les niveaux de test, où le robot est
seul : leurs poids ne s'apprennent que sur le plateau de base (section 5).

## 4. Ce que montrent les données

- **Époque 0** : 4 % de réussite. Avec des poids nuls, toutes les activations valent 0,
  donc le robot avance toujours tout droit.
- **Fin du niveau 1** : 46 % de réussite moyenne. Il a appris à viser l'objectif, et
  réussit aussi le niveau tapis par transfert.
- **Fin du niveau 2 (mur)** : le mur passe de 0 % à 100 %. Le poids `bloque` devient
  nettement négatif.
- **Niveaux 4 à 6** : un plateau. C'est la limite d'un apprentissage sans exploration. Le
  robot tombe dans un trou alors que le perceptron *prédisait déjà* que ce coup était
  mauvais : la prédiction est juste, donc il n'y a aucune correction. Il ne teste jamais les
  autres actions, et il ne peut donc pas découvrir qu'elles étaient meilleures. Ce sont les
  **échecs silencieux**, visibles dans `epoques.csv` aux époques 25 à 40 (trous et tapis
  piégé), et déjà un peu aux époques 9 à 14 (mur).
- **Révision** : en rejouant tous les niveaux, les erreurs commises ailleurs font bouger les
  poids, et le piège se débloque. La réussite atteint 100 % sur les six niveaux dès
  l'époque 50.
- **Poids finaux** : `chute` (−0,33) et `bloque` (−0,26) sont les plus négatifs ;
  `rapprochement`, `tapis_favorable` et `avance` sont positifs.

## 5. Entraînement sur le plateau de base (optionnel)

`python3 scripts/entrainer_plateau.py --parties N` entraîne le perceptron sur des parties
complètes : 4 robots, 5 cartes tirées et 3 gardées. L'option `--regle` choisit ce qui est
jugé : `main` (par défaut) compare la main de 3 cartes choisie aux autres mains possibles,
`carte` juge chaque carte seule. Il produit trois fichiers :

| Fichier | Une ligne = | Colonnes principales |
|---|---|---|
| `plateau_parties.csv` | une partie d'entraînement | `partie`, `gagnant`, `victoire` (drapeaux/elimination/aucune), `cartes_jouees`, `drapeaux_captures`, `morts_chute`, `morts_tir`, `regle`, `decisions` (mains jugées ou cartes jugées), `erreurs`, `taux_erreur` (= `erreurs` / `decisions`), `rang_moyen_main` (rang de la main jouée parmi les 10 possibles, 1 = la meilleure), `mains_dangereuses` (mains qui font tomber ou détruire le robot alors qu'une main sûre existait), `erreurs_cumulees` |
| `plateau_poids.csv` | un relevé (toutes les `--bloc` parties) × une caractéristique | `partie`, `caracteristique`, `poids` |
| `plateau_evaluation.csv` | une partie d'évaluation, avant ou après | `moment` (avant/apres), mêmes colonnes que `plateau_parties.csv` |
| `duels.csv` | une partie de duel (modèle livré contre `modele_reference_12.json`) | `graine`, `couleur_modele_1`, `gagnant`, `victoire`, `victoire_modele_1`, `drapeaux_modele_1`, `drapeaux_modele_2`, `robots_perdus_modele_1`, `robots_perdus_modele_2` |
| `experiences_plateau.csv` | une expérience comparée (résultats mesurés, voir ci-dessous) | `experience`, `type` (duel / evaluation_meme_modele), `modele_teste`, `adversaire`, `parties`, `part_victoires`, `ic95_bas`, `ic95_haut`, `z`, `chutes_par_partie`, `mains_non_optimales` |

`duels.csv` est produit par
`python3 scripts/duel.py modeles/modele_perceptron.json modeles/modele_reference_12.json --graines 400 --csv donnees_dashboard/duels.csv`.
`experiences_plateau.csv` résume les comparaisons faites pendant la mise au point (règle
`main` contre `carte`, 12 contre 16 caractéristiques, coûts des tirs). Pour le type
`evaluation_meme_modele`, `part_victoires` est la part de parties gagnées aux drapeaux quand les
deux équipes jouent avec le même modèle.

Avec la règle `carte`, le taux d'erreur reste élevé (environ 0,4) : les cartes tirées
imposent parfois un mauvais coup, et les adversaires interviennent. Avec la règle `main`,
le taux d'erreur est la part des tours où la main choisie n'était pas la meilleure des
10 possibles (environ 0,3 après entraînement) : le hasard du tirage n'y entre plus. La mesure fiable est la
comparaison `avant` / `apres` de `plateau_evaluation.csv`, faite sur les mêmes parties.
Pour la visualiser : barres de `AVG([victoire] = "drapeaux")`, `AVG([morts_chute])` et
`AVG([cartes_jouees])` par `moment`. Les poids se suivent par `partie` dans
`plateau_poids.csv`, et on peut lisser les parties d'entraînement avec une moyenne mobile
(*Calcul de table rapide* > *Moyenne mobile*).

Résultats du modèle livré (16 caractéristiques, règle `main`), mesurés en duel sur
800 parties contre le modèle à 12 caractéristiques sans perception des ennemis :
50,6 % de victoires (z = 0,35, écart non significatif). Les morts par tir baissent
(2,10 → 1,64 par partie en évaluation). Mais l'avantage ne se traduit pas en victoires :
le perceptron ne voit qu'une main d'avance et suppose les ennemis immobiles. Sans le coût
des tirs dans la qualité d'une main (`--cout-degat 0 --gain-touche 0`), les nouvelles
caractéristiques font même perdre : 44,8 % (z = -2,1).

## 6. Construire le dashboard dans Tableau

**Connexion.** Créez une source de données « Fichier texte » par CSV. Si les nombres
apparaissent comme du texte ou multipliés par 10, ouvrez *Propriétés du fichier texte* et
choisissez *Paramètres régionaux : anglais (États-Unis)*, car le séparateur décimal est le
point.

**Plateaux.** Tableau fait monter l'axe Y vers le haut. Faites un clic droit sur l'axe
`y`, puis *Modifier l'axe* et *Inversé*, pour retrouver l'orientation du jeu (nord en haut).

Les feuilles proposées :

1. **Indicateurs clés** (`epoques.csv`, filtre `epoque` = max) : réussite finale, précision
   finale, erreurs cumulées, nombre d'époques.
2. **Courbe d'apprentissage** (`epoques.csv`) : `epoque` en colonnes ;
   `reussite_moyenne_evaluation` et `precision_moyenne` en lignes, en axe double synchronisé.
   Ajoutez des lignes de référence aux époques 8, 16, 24, 32, 40 et 48 pour marquer chaque
   nouveau niveau. C'est la feuille principale.
3. **Erreurs du perceptron** (`epoques.csv`) : `taux_erreur_entrainement` en ligne et
   `echecs_silencieux` en barres, en axe double. Montre la convergence et le piège sans
   exploration.
4. **Matrice niveaux × époques** (`evaluations.csv`) : `epoque` en colonnes,
   `niveau_evalue` en lignes, carré coloré par `taux_reussite` (dégradé rouge-vert). On y voit
   quand chaque niveau est maîtrisé, le transfert vers les niveaux pas encore vus (filtre
   `niveau_deja_vu`) et l'effet de la révision.
5. **Évolution des poids** (`poids.csv`) : `epoque` en colonnes, `poids` en lignes,
   `caracteristique` en couleur. Mettez en avant `chute`, `bloque`, `tapis_favorable` et
   `rapprochement` : chaque obstacle fait bouger « son » poids pendant « son » niveau.
6. **Carte des décisions** (`precision_cases.csv`) : `x` en colonnes, `y` (inversé) en
   lignes, carré coloré par `AVG(optimale)`, filtre `niveau`. Mettez `epoque` dans *Pages*
   pour animer l'apprentissage case par case.
7. **Trajectoires** (`trajectoires.csv`) : type de repère *Ligne*, `x` / `y` (inversé),
   *Chemin* = `etape`, filtres `niveau`, `depart_id`, `epoque` ; couleur `issue`. Comparez
   l'époque 0 et la dernière époque. Pour le fond du plateau, ajoutez une feuille
   `plateaux.csv` colorée par `type_case` et superposez les deux dans le tableau de bord.
8. **Comparaison des stratégies** (`comparaison.csv`) : barres groupées, `niveau` en
   colonnes, `taux_reussite` en lignes, `strategie` en couleur.

Disposition conseillée : les indicateurs en bandeau, la courbe d'apprentissage en grand,
puis la matrice et les poids côte à côte, et la carte et les trajectoires en bas avec un
filtre `niveau` commun (*Actions du tableau de bord* > *Filtre*).

Champs calculés utiles :

- Taux d'erreur par niveau (`episodes_entrainement.csv`) :
  `SUM([erreurs]) / SUM([actions_jouees])`
- Part des chutes (`evaluations.csv`) : `SUM([chutes]) / (8 * COUNTD([niveau_evalue]))`
- Phase lisible : `IF [phase] = "niveaux" THEN "Niveau " + LEFT([niveau_entraine], 1) ELSE [phase] END`

## 7. Optimalité mesurée par rapport à des choix humains

`accord_humain.csv` est produit par `python3 scripts/evaluer_humain.py` à partir des parties
jouées à la main dans la page « 5. Jouer » du dashboard (dossier `parties_humaines/`). Une ligne
= une décision humaine (3 cartes gardées parmi 5 pour un robot) et un modèle évalué.

| Colonne | Signification |
|---|---|
| `modele`, `fichier`, `graine`, `tour`, `robot`, `equipe` | Modèle évalué, partie et décision |
| `cartes_tirees` | Les 5 cartes proposées (action et vitesse) |
| `main_humaine`, `main_perceptron` | Les 3 cartes gardées, dans l'ordre où elles sont jouées |
| `meme_main` | 1 si le perceptron garde exactement les mêmes 3 cartes (hasard : 10 %) |
| `meme_sequence` | 1 si les 3 actions jouées sont les mêmes, dans le même ordre (les vitesses peuvent différer) |
| `cartes_communes` | Nombre de cartes en commun, de 0 à 3 (au moins 2 par hasard : 70 %) |
| `rang_main_humaine` | Place de la main humaine dans le classement des 10 mains par le perceptron (1 = son premier choix ; hasard : 5,5 en moyenne) |
| `ecart_score` | Score de la main du perceptron − score de la main humaine (0 = même main) |
| `humain_optimal_oracle`, `perceptron_optimal_oracle` | 1 si l'oracle de simulation juge la main optimale |

Format d'une partie enregistrée (`parties_humaines/partie_<date>_graine<n>.json`) : la graine,
puis pour chaque tour et chaque robot actif les 5 cartes tirées et les indices des 3 cartes
choisies. Le moteur étant déterministe pour une graine et des choix donnés, cela suffit à
reconstituer exactement chaque état de jeu ; le rejeu vérifie que les cartes retirées sont
identiques à celles enregistrées.
