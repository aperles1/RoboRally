"""
Auteur : Perles Alexis
Date de dernière modification : 30/11/2026
Contenu : Moteur de RoboRally : distribution des cartes, ordre de jeu, effets des cases, drapeaux et victoire.
"""

import random
from dataclasses import dataclass, field

from entites.carte import CARTES_GARDEES, CARTES_TIREES, ordre_par_vitesse, tirer_main, trier_par_vitesse
from entites.direction import ActionCarte, direction_opposee
from entites.type_case import TypeCase
from regles.deplacements import avancer, faire_avancer_les_tapis
from regles.tir import tirer


@dataclass
class Jeu:
    """
    Role : partie en cours (le moteur ne dépend pas de pygame).
    Attributs : robots (list), largeur et hauteur (int) : taille du plateau, cases (list) : grille
                cases[y][x], graine (int ou None) : graine du hasard, aleatoire (random.Random),
                mains (dict) : cartes de chaque robot (clé id(robot)), cartes_du_tour (list) : couples
                (robot, carte) restant à jouer, fins_de_manche (list) : vrai pour la dernière carte d'une
                manche, drapeaux (list) : triplets (Drapeau, x, y), equipe_gagnante (str ou None),
                fonction_animation et fonction_tir : fonctions d'affichage appelées par le moteur (ou None),
                controleur (ControleurRobot ou None) : affiché par le panneau pygame,
                distances_connues (dict) : distances déjà calculées par ia.simulation
    """
    robots: list
    largeur: int
    hauteur: int
    cases: list
    graine: int = None
    aleatoire: object = field(init=False)
    mains: dict = field(default_factory=dict)
    cartes_du_tour: list = field(default_factory=list)
    fins_de_manche: list = field(default_factory=list)
    drapeaux: list = field(default_factory=list)
    equipe_gagnante: str = None
    fonction_animation: object = None
    fonction_tir: object = None
    controleur: object = None
    distances_connues: dict = field(default_factory=dict)

    def __post_init__(self):
        """
        Role : copie les listes reçues, crée le hasard de la partie et distribue les premières cartes.
        Entrees : aucune
        Sorties : aucune
        Pré-requis : cases est une grille de hauteur lignes et largeur colonnes
        """
        self.robots = list(self.robots)
        lignes = []
        for ligne in self.cases:
            lignes.append(list(ligne))
        self.cases = lignes
        self.aleatoire = random.Random(self.graine)
        self.distribuer_cartes_au_hasard()

    def robots_actifs(self):
        """
        Role : liste les robots qui ne sont pas détruits, dans l'ordre de la partie.
        Entrees : aucune
        Sorties : list : robots actifs
        Pré-requis : aucun
        """
        actifs = []
        for robot in self.robots:
            if not robot.est_detruit:
                actifs.append(robot)
        return actifs

    def distribuer_cartes_au_hasard(self):
        """
        Role : tire 5 cartes par robot actif et en garde 3 au hasard. Seul le premier tour d'une partie
               est joué avec ces cartes : ensuite, les contrôleurs installent leurs propres choix.
        Entrees : aucune
        Sorties : aucune
        Pré-requis : aucun
        """
        mains = {}
        for robot in self.robots_actifs():
            cartes = tirer_main(self.aleatoire, CARTES_TIREES)
            mains[id(robot)] = self.aleatoire.sample(cartes, CARTES_GARDEES)
        self.installer_cartes(mains)

    def installer_cartes(self, cartes_par_robot):
        """
        Role : donne leurs cartes aux robots actifs puis prépare l'ordre de jeu du tour.
        Entrees : cartes_par_robot (dict) : liste de cartes de chaque robot, clé id(robot)
        Sorties : aucune
        Pré-requis : aucun (un robot absent du dictionnaire ne reçoit aucune carte)
        """
        self.mains = {}
        for robot in self.robots_actifs():
            self.mains[id(robot)] = list(cartes_par_robot.get(id(robot), []))
        self.cartes_du_tour = []
        self.fins_de_manche = []
        self.organiser_cartes_par_manches()

    def organiser_cartes_par_manches(self):
        """
        Role : range les cartes du tour en manches : à la manche k, chaque robot joue sa k-ième carte la
               plus rapide, et dans une manche les cartes sont jouées de la plus rapide à la plus lente.
        Entrees : aucune
        Sorties : aucune
        Pré-requis : chaque robot actif a une entrée dans mains
        """
        mains_triees = {}
        nombre_de_manches = 0
        for robot in self.robots_actifs():
            mains_triees[id(robot)] = trier_par_vitesse(self.mains[id(robot)])
            nombre_de_manches = max(nombre_de_manches, len(mains_triees[id(robot)]))

        for numero_manche in range(nombre_de_manches):
            robots_de_la_manche = []
            cartes_de_la_manche = []
            for robot in self.robots_actifs():
                if numero_manche < len(mains_triees[id(robot)]):
                    robots_de_la_manche.append(robot)
                    cartes_de_la_manche.append(mains_triees[id(robot)][numero_manche])
            vitesses = []
            for carte in cartes_de_la_manche:
                vitesses.append(carte.vitesse)
            ordre = ordre_par_vitesse(vitesses)
            for rang in range(len(ordre)):
                position = ordre[rang]
                self.cartes_du_tour.append((robots_de_la_manche[position], cartes_de_la_manche[position]))
                self.fins_de_manche.append(rang == len(ordre) - 1)

    def carte_actuelle(self):
        """
        Role : donne la prochaine carte à jouer.
        Entrees : aucune
        Sorties : tuple ou None : couple (robot, carte), None si le tour est fini
        Pré-requis : aucun
        """
        if len(self.cartes_du_tour) == 0:
            return None
        return self.cartes_du_tour[0]

    def jouer_carte_actuelle(self):
        """
        Role : joue la prochaine carte (déplacement ou rotation, puis tir du robot), fait avancer les tapis
               en fin de manche, puis vérifie la victoire. La carte d'un robot détruit est seulement retirée.
        Entrees : aucune
        Sorties : Robot ou None : robot dont la carte a été jouée, None si le tour est fini
        Pré-requis : aucun
        """
        actuelle = self.carte_actuelle()
        if actuelle is None:
            return None
        robot, carte = actuelle
        self.cartes_du_tour.pop(0)
        fin_de_manche = self.fins_de_manche.pop(0)
        self.mains[id(robot)].remove(carte)
        if not robot.est_detruit:
            robot.actions_recentes.append(carte.action)
            # On ne garde que les 4 dernières actions.
            del robot.actions_recentes[:-4]
            if carte.action == ActionCarte.AVANCER:
                avancer(self, robot, robot.orientation)
            else:
                robot.tourner(carte.action)
            tirer(self, robot)
        if fin_de_manche and self.equipe_gagnante is None:
            faire_avancer_les_tapis(self)
        self.actualiser_victoire()
        return robot

    def actualiser_victoire(self):
        """
        Role : désigne l'équipe gagnante si elle tient tous les drapeaux ou si les autres équipes sont détruites.
        Entrees : aucune
        Sorties : aucune
        Pré-requis : aucun
        """
        equipes = []
        for robot in self.robots:
            if robot.couleur not in equipes:
                equipes.append(robot.couleur)
        for equipe in equipes:
            tient_tous_les_drapeaux = len(self.drapeaux) > 0
            for drapeau, _, _ in self.drapeaux:
                if drapeau.couleur != equipe:
                    tient_tous_les_drapeaux = False
            if tient_tous_les_drapeaux:
                self.equipe_gagnante = equipe
                return
            seule_equipe_restante = True
            for robot in self.robots:
                if not robot.est_detruit and robot.couleur != equipe:
                    seule_equipe_restante = False
            if seule_equipe_restante:
                self.equipe_gagnante = equipe
                return

    def appliquer_effet_case(self, robot):
        """
        Role : applique la case où le robot vient d'arriver : chute dans un trou, réparation, bonus
               (consommés une seule fois), puis capture d'un drapeau.
        Entrees : robot (Robot) : robot qui vient d'arriver
        Sorties : aucune
        Pré-requis : le robot est sur le plateau
        """
        case = self.cases[robot.y][robot.x]
        if case.type_case == TypeCase.TROU:
            robot.est_detruit = True
            return
        if case.type_case == TypeCase.REPARATION:
            robot.utiliser_case_bonus("reparation", self.aleatoire)
            case.type_case = TypeCase.VIDE
        elif case.type_case == TypeCase.BONUS:
            robot.utiliser_case_bonus("bonus", self.aleatoire)
            case.type_case = TypeCase.VIDE
        self.capturer_drapeau(robot)

    def capturer_drapeau(self, robot):
        """
        Role : donne à l'équipe du robot le drapeau de sa case, s'il y en a un.
        Entrees : robot (Robot)
        Sorties : aucune
        Pré-requis : aucun
        """
        for drapeau, x, y in self.drapeaux:
            if robot.x == x and robot.y == y:
                drapeau.couleur = robot.couleur
                drapeau.equipe_capture = robot.couleur

    def dans_plateau(self, x, y):
        """
        Role : teste si une case appartient au plateau.
        Entrees : x (int) : colonne ; y (int) : ligne
        Sorties : bool : vrai si la case existe
        Pré-requis : aucun
        """
        return 0 <= x < self.largeur and 0 <= y < self.hauteur

    def passage_possible(self, x, y, direction):
        """
        Role : teste si l'on peut passer de la case (x, y) à sa voisine : la voisine existe et aucun mur
               ne les sépare (mur sur le côté de départ ou sur le côté opposé de l'arrivée).
        Entrees : x (int), y (int) : case de départ ; direction (Direction) : sens du passage
        Sorties : bool : vrai si le passage est libre
        Pré-requis : (x, y) est dans le plateau
        """
        x_voisin = x + direction.value[0]
        y_voisin = y + direction.value[1]
        if not self.dans_plateau(x_voisin, y_voisin):
            return False
        if self.cases[y][x].a_un_mur(direction):
            return False
        return not self.cases[y_voisin][x_voisin].a_un_mur(direction_opposee(direction))

    def robot_en(self, x, y):
        """
        Role : cherche le robot actif placé sur une case.
        Entrees : x (int), y (int) : case
        Sorties : Robot ou None : robot trouvé, None si la case est libre
        Pré-requis : aucun
        """
        for robot in self.robots:
            if not robot.est_detruit and robot.x == x and robot.y == y:
                return robot
        return None
