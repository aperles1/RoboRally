"""
Auteur : Perles Alexis
Date de dernière modification : 18/11/2026
Contenu : Contrôleur qui fait décider le perceptron, sans exploration aléatoire.

Deux façons de décider :
- mode test : le robot dispose de toutes les actions ; le perceptron choisit celle
  dont l'activation est la plus grande (choisir_action) ;
- mode jeu : le robot tire 5 cartes et en garde 3 ; le perceptron note chaque main
  en additionnant ses activations le long de la séquence simulée (tirer_et_choisir_cartes).
"""

from itertools import combinations

from entites.carte import tirer_main
from entites.direction import ActionCarte
from ia.caracteristiques import (
    NOMS_CARACTERISTIQUES,
    extraire_caracteristiques,
    preparer_contexte,
)
from ia.perceptron import Perceptron
from ia.simulation import _simuler

ACTIONS = (
    ActionCarte.AVANCER,
    ActionCarte.TOURNER_DROITE,
    ActionCarte.TOURNER_GAUCHE,
)
VITESSE_NEUTRE = 50  # en mode test toutes les actions ont la même vitesse


def trier_par_vitesse(cartes):
    """
    Role : trie des cartes par vitesse décroissante (ordre dans lequel elles seront jouées).
    Entrees : cartes (iterable) : cartes à trier
    Sorties : list : cartes triées
    Pré-requis : chaque carte possède une vitesse
    """
    return sorted(cartes, key=lambda carte: carte.vitesse, reverse=True)


class ControleurRobot:
    """Contrôleur dont toutes les décisions viennent du perceptron."""

    def __init__(self, perceptron=None):
        """
        Role : initialise un contrôleur avec un perceptron (poids nuls par défaut).
        Entrees : perceptron (Perceptron) ou aucun
        Sorties : aucune
        Pré-requis : le perceptron doit avoir un poids par caractéristique
        """
        self.perceptron = perceptron or Perceptron([0.0] * len(NOMS_CARACTERISTIQUES))
        if len(self.perceptron.poids) != len(NOMS_CARACTERISTIQUES):
            raise ValueError(
                f"Le modèle a {len(self.perceptron.poids)} poids, "
                f"il en faut {len(NOMS_CARACTERISTIQUES)} (un par caractéristique)."
            )
        self._contextes_tour = {}
        # Fonction appelée après chaque choix de main (utilisée par l'entraînement par main) :
        # observateur(jeu, robot, candidats, indice_choisi).
        self.observateur = None

    # ----- mode test : toutes les actions disponibles -----

    def scores_actions(self, jeu, robot, actions_precedentes=()):
        """
        Role : calcule les caractéristiques et l'activation de chacune des trois actions.
        Entrees : jeu (Jeu), robot (Robot), actions_precedentes (séquence d'ActionCarte)
        Sorties : liste de triplets (action, activation, caractéristiques)
        Pré-requis : le robot est actif
        """
        contexte = preparer_contexte(jeu, robot)
        resultat = []
        for action in ACTIONS:
            caracteristiques = extraire_caracteristiques(
                jeu, robot, action, VITESSE_NEUTRE, actions_precedentes, contexte,
            )
            resultat.append((action, self.perceptron.calculer(caracteristiques), caracteristiques))
        return resultat

    def choisir_action(self, jeu, robot, actions_precedentes=()):
        """
        Role : choisit l'action de plus grande activation (égalité : Avancer, puis Droite, puis Gauche).
        Entrees : jeu (Jeu), robot (Robot), actions_precedentes (séquence d'ActionCarte)
        Sorties : triplet (action, activation, caractéristiques)
        Pré-requis : le robot est actif
        """
        meilleur = None
        for candidat in self.scores_actions(jeu, robot, actions_precedentes):
            if meilleur is None or candidat[1] > meilleur[1]:
                meilleur = candidat
        return meilleur

    # ----- mode jeu : 5 cartes tirées, 3 gardées -----

    def score_carte(self, jeu, robot, carte, cartes_precedentes=(), etat_initial=None):
        """
        Role : calcule l'activation du perceptron pour une carte.
        Entrees : jeu (Jeu), robot (Robot), carte (Carte), cartes_precedentes (itérable de Carte), etat_initial (x, y, orientation) ou aucun
        Sorties : flottant
        Pré-requis : la carte doit être compatible avec le contrôleur
        """
        actions = [precedente.action for precedente in cartes_precedentes]
        return self.perceptron.calculer(extraire_caracteristiques(
            jeu, robot, carte.action, carte.vitesse, actions,
            self._contextes_tour.get(id(robot)), etat_initial,
        ))

    def caracteristiques_sequence(self, jeu, robot, cartes):
        """
        Role : calcule les caractéristiques de chaque carte d'une main dans l'état simulé où elle sera jouée.
        Entrees : jeu (Jeu), robot (Robot), cartes (itérable de Carte)
        Sorties : liste de couples (carte, caractéristiques) dans l'ordre de jeu
        Pré-requis : le robot est actif
        """
        resultat = []
        precedentes = []
        etat = (robot.x, robot.y, robot.orientation)
        for carte in trier_par_vitesse(cartes):
            resultat.append((carte, extraire_caracteristiques(
                jeu, robot, carte.action, carte.vitesse,
                [precedente.action for precedente in precedentes],
                self._contextes_tour.get(id(robot)), etat,
            )))
            suivant = _simuler(jeu, etat[0], etat[1], etat[2], carte.action)
            if suivant is not None:
                etat = suivant
            precedentes.append(carte)
        return resultat

    def _scores_sequence(self, jeu, robot, cartes):
        """
        Role : note chaque carte d'une main dans l'état simulé où elle sera jouée.
        Entrees : jeu (Jeu), robot (Robot), cartes (itérable de Carte)
        Sorties : liste de couples (carte, activation) dans l'ordre de jeu
        Pré-requis : le robot est actif
        """
        return [
            (carte, self.perceptron.calculer(caracteristiques))
            for carte, caracteristiques in self.caracteristiques_sequence(jeu, robot, cartes)
        ]

    def cartes_avec_scores(self, jeu, robot):
        """
        Role : associe un score à chaque carte de la main du robot (affichage).
        Entrees : jeu (Jeu), robot (Robot)
        Sorties : liste de couples carte-score
        Pré-requis : le robot doit avoir une main
        """
        return self._scores_sequence(jeu, robot, jeu.mains.get(id(robot), []))

    def _score_main(self, jeu, robot, cartes):
        """
        Role : additionne les activations des cartes d'une main.
        Entrees : jeu (Jeu), robot (Robot), cartes (itérable)
        Sorties : flottant
        Pré-requis : les cartes doivent être valides
        """
        return sum(score for _, score in self._scores_sequence(jeu, robot, cartes))

    def mains_candidates(self, jeu, robot, cartes):
        """
        Role : décrit chaque main possible (combinaison de 3 cartes parmi celles tirées).
        Entrees : jeu (Jeu), robot (Robot), cartes (list de Carte) : cartes tirées
        Sorties : liste de couples (main triée par vitesse, Phi) où Phi est la somme des
                  caractéristiques des cartes de la main, chacune dans son état simulé
        Pré-requis : le robot est actif
        """
        choix = min(jeu.CARTES_PAR_ROBOT, len(cartes))
        candidats = []
        for combinaison in combinations(cartes, choix):
            sequence = self.caracteristiques_sequence(jeu, robot, combinaison)
            phi = [sum(valeurs) for valeurs in zip(*(x for _, x in sequence))]
            candidats.append(([carte for carte, _ in sequence], phi))
        return candidats

    def tirer_et_choisir_cartes(self, jeu, robot):
        """
        Role : tire 5 cartes et garde la combinaison de 3 que le perceptron note le mieux.
               Score d'une main = somme des activations de ses cartes = n * b + w . Phi(main).
        Entrees : jeu (Jeu), robot (Robot)
        Sorties : liste de cartes triées par vitesse
        Pré-requis : le jeu doit fournir une source aléatoire
        """
        cartes = tirer_main(jeu.aleatoire, jeu.CARTES_A_TIRER)
        candidats = self.mains_candidates(jeu, robot, cartes)
        if not candidats:
            return []
        poids, biais = self.perceptron.poids_decision()
        nombre = len(candidats[0][0])
        scores = [nombre * biais + sum(w * x for w, x in zip(poids, phi)) for _, phi in candidats]
        choisie = max(range(len(candidats)), key=scores.__getitem__)
        if self.observateur is not None:
            self.observateur(jeu, robot, candidats, choisie)
        return candidats[choisie][0]

    def preparer_cartes(self, jeu, robots=None):
        """
        Role : prépare les cartes des robots actifs demandés (tous si robots vaut None).
        Entrees : jeu (Jeu), robots (itérable) ou aucune
        Sorties : dictionnaire de cartes
        Pré-requis : le contrôleur doit être initialisé
        """
        if robots is None:
            robots = jeu.robots
        actifs = [robot for robot in robots if not robot.est_detruit]
        self._contextes_tour = {
            id(robot): preparer_contexte(jeu, robot) for robot in actifs
        }
        return {id(robot): self.tirer_et_choisir_cartes(jeu, robot) for robot in actifs}

    def preparer_tour(self, jeu):
        """
        Role : prépare les cartes du tour.
        Entrees : jeu (Jeu)
        Sorties : dictionnaire de cartes
        Pré-requis : le jeu doit fournir ses robots
        """
        cartes = self.preparer_cartes(jeu)
        jeu.installer_cartes(cartes)
        return cartes

    def doit_jouer_carte(self, jeu, robot, carte):
        """
        Role : indique si une carte doit être jouée.
        Entrees : jeu (Jeu), robot (Robot), carte (Carte)
        Sorties : booléen
        Pré-requis : les objets doivent être valides
        """
        return True
