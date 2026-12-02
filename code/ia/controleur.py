"""
Auteur : Perles Alexis
Date de dernière modification : 30/11/2026
Contenu : Contrôleur qui fait décider le perceptron, sans exploration aléatoire.

Deux façons de décider :
- niveaux de test : le robot dispose des trois actions ; le perceptron choisit celle dont l'activation
  est la plus grande (choisir_action) ;
- partie : le robot tire 5 cartes et en garde 3 ; le perceptron note chacune des 10 mains possibles en
  additionnant les activations de ses cartes le long de la séquence simulée (tirer_et_choisir_cartes).
"""

from dataclasses import dataclass, field

from entites.carte import ACTIONS, CARTES_TIREES, combinaisons_de_trois, tirer_main, trier_par_vitesse
from ia.caracteristiques import NOMS_CARACTERISTIQUES, extraire_caracteristiques, preparer_contexte
from ia.perceptron import Perceptron, indice_du_maximum
from ia.simulation import simuler_sans_risque

VITESSE_NEUTRE = 50  # dans les niveaux de test, toutes les actions ont la même vitesse


@dataclass
class ControleurRobot:
    """
    Role : contrôleur dont toutes les décisions viennent du perceptron.
    Attributs : perceptron (Perceptron ou None) : modèle, poids nuls s'il vaut None ;
                contextes_tour (dict) : contexte de décision de chaque robot pour le tour (clé id(robot)) ;
                observateur (fonction ou None) : appelée après chaque choix de main avec
                (jeu, robot, candidats, indice_choisi), utilisée par l'entraînement sur le plateau
    """
    perceptron: Perceptron = None
    contextes_tour: dict = field(default_factory=dict)
    observateur: object = None

    def __post_init__(self):
        """
        Role : crée un perceptron à poids nuls si besoin et vérifie qu'il a un poids par caractéristique.
        Entrees : aucune
        Sorties : aucune
        Pré-requis : aucun
        """
        if self.perceptron is None:
            self.perceptron = Perceptron([0.0] * len(NOMS_CARACTERISTIQUES))
        if len(self.perceptron.poids) != len(NOMS_CARACTERISTIQUES):
            raise ValueError(
                "Le modèle a " + str(len(self.perceptron.poids)) + " poids, il en faut "
                + str(len(NOMS_CARACTERISTIQUES)) + " (un par caractéristique)."
            )

    def choisir_action(self, jeu, robot, actions_precedentes):
        """
        Role : (niveaux de test) choisit l'action de plus grande activation ;
               en cas d'égalité : Avancer, puis Tourner à droite, puis Tourner à gauche.
        Entrees : jeu (Jeu) ; robot (Robot) ; actions_precedentes (list) : actions jouées juste avant
        Sorties : tuple : (action, activation, caractéristiques) de l'action choisie
        Pré-requis : le robot est actif
        """
        contexte = preparer_contexte(jeu, robot)
        meilleur = None
        for action in ACTIONS:
            caracteristiques = extraire_caracteristiques(
                jeu, robot, action, VITESSE_NEUTRE, actions_precedentes, contexte,
            )
            activation = self.perceptron.calculer(caracteristiques)
            if meilleur is None or activation > meilleur[1]:
                meilleur = (action, activation, caracteristiques)
        return meilleur

    def caracteristiques_sequence(self, jeu, robot, cartes):
        """
        Role : calcule les caractéristiques de chaque carte d'une main, chacune dans l'état simulé
               où elle sera jouée (après les cartes plus rapides).
        Entrees : jeu (Jeu) ; robot (Robot) ; cartes (list ou tuple) : cartes de la main
        Sorties : list : couples (carte, caractéristiques) dans l'ordre de jeu
        Pré-requis : le robot est actif
        """
        resultat = []
        actions_precedentes = []
        etat = (robot.x, robot.y, robot.orientation)
        contexte = self.contextes_tour.get(id(robot))
        for carte in trier_par_vitesse(cartes):
            caracteristiques = extraire_caracteristiques(
                jeu, robot, carte.action, carte.vitesse, list(actions_precedentes), contexte, etat,
            )
            resultat.append((carte, caracteristiques))
            suivant = simuler_sans_risque(jeu, etat[0], etat[1], etat[2], carte.action)
            if suivant is not None:
                etat = suivant
            actions_precedentes.append(carte.action)
        return resultat

    def cartes_avec_scores(self, jeu, robot):
        """
        Role : associe son activation à chaque carte de la main du robot (affichage du panneau pygame).
        Entrees : jeu (Jeu) ; robot (Robot)
        Sorties : list : couples (carte, activation) dans l'ordre de jeu
        Pré-requis : aucun
        """
        resultat = []
        cartes = jeu.mains.get(id(robot), [])
        for carte, caracteristiques in self.caracteristiques_sequence(jeu, robot, cartes):
            resultat.append((carte, self.perceptron.calculer(caracteristiques)))
        return resultat

    def mains_candidates(self, jeu, robot, cartes):
        """
        Role : décrit les 10 mains possibles (3 cartes parmi les 5 tirées) par leur vecteur Phi,
               la somme des caractéristiques de leurs cartes.
        Entrees : jeu (Jeu) ; robot (Robot) ; cartes (list) : les 5 cartes tirées
        Sorties : list : couples (main triée par vitesse, Phi), dans l'ordre de combinaisons_de_trois
        Pré-requis : le robot est actif ; cartes contient 5 cartes
        """
        candidats = []
        for i, j, k in combinaisons_de_trois(len(cartes)):
            sequence = self.caracteristiques_sequence(jeu, robot, [cartes[i], cartes[j], cartes[k]])
            main = []
            for carte, _ in sequence:
                main.append(carte)
            phi = []
            for numero in range(len(NOMS_CARACTERISTIQUES)):
                valeurs = []
                for _, caracteristiques in sequence:
                    valeurs.append(caracteristiques[numero])
                phi.append(sum(valeurs))
            candidats.append((main, phi))
        return candidats

    def tirer_et_choisir_cartes(self, jeu, robot):
        """
        Role : tire 5 cartes et garde la main de 3 cartes que le perceptron note le mieux.
               Score d'une main = somme des activations de ses cartes = 3 * b + w . Phi(main).
        Entrees : jeu (Jeu) ; robot (Robot)
        Sorties : list : cartes gardées, triées par vitesse
        Pré-requis : le robot est actif
        """
        cartes = tirer_main(jeu.aleatoire, CARTES_TIREES)
        candidats = self.mains_candidates(jeu, robot, cartes)
        poids, biais = self.perceptron.poids_decision()
        scores = []
        for main, phi in candidats:
            scores.append(score_main(poids, biais, phi, len(main)))
        choisie = indice_du_maximum(scores)
        if self.observateur is not None:
            self.observateur(jeu, robot, candidats, choisie)
        return candidats[choisie][0]

    def preparer_cartes(self, jeu, robots):
        """
        Role : prépare le contexte de décision puis choisit les cartes de chaque robot actif de la liste.
        Entrees : jeu (Jeu) ; robots (list) : robots dont le contrôleur choisit les cartes
        Sorties : dict : cartes choisies de chaque robot (clé id(robot))
        Pré-requis : aucun
        """
        actifs = []
        for robot in robots:
            if not robot.est_detruit:
                actifs.append(robot)
        # Les contextes sont tous calculés avant le premier tirage, sur le même état du plateau.
        self.contextes_tour = {}
        for robot in actifs:
            self.contextes_tour[id(robot)] = preparer_contexte(jeu, robot)
        cartes = {}
        for robot in actifs:
            cartes[id(robot)] = self.tirer_et_choisir_cartes(jeu, robot)
        return cartes

    def preparer_tour(self, jeu):
        """
        Role : choisit les cartes de tous les robots et les installe dans la partie.
        Entrees : jeu (Jeu)
        Sorties : aucune
        Pré-requis : aucun
        """
        jeu.installer_cartes(self.preparer_cartes(jeu, jeu.robots))


def score_main(poids, biais, phi, nombre_cartes):
    """
    Role : calcule le score d'une main : nombre_cartes * b + w . Phi.
    Entrees : poids (list) : w ; biais (float) : b ; phi (list) : Phi de la main ; nombre_cartes (int)
    Sorties : float : score de la main
    Pré-requis : poids et phi ont la même longueur
    """
    produits = []
    for i in range(len(poids)):
        produits.append(poids[i] * phi[i])
    return nombre_cartes * biais + sum(produits)
