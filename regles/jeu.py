"""
Auteur : Perles Alexis
Date de dernière modification : 25/11/2026
Contenu : Contient les règles, les déplacements et les combats de RoboRally.

Ce module ne connaît pas pygame : il peut donc être testé sans dépendre de
l'interface graphique.
"""

import random

from entites.carte import tirer_main
from entites.direction import Direction, ActionCarte
from entites.robot import Robot
from entites.type_case import TypeCase
from regles.deplacements import avancer, faire_avancer_les_tapis
from regles.tir import faire_tirer_ennemis_sur, tirer


class Jeu:
    CARTES_PAR_ROBOT = 3
    CARTES_A_TIRER = 5

    def __init__(
        self,
        robots,
        largeur,
        hauteur,
        cases,
        graine=None,
    ):
        """
        Role : copie le plateau, configure le hasard et les collections de jeu.
        Entrees : `robots` (`list[Robot]`), `largeur` (`int`), `hauteur` (`int`), `cases` (`list[list[Case]]`), `graine` (`int` ou `None`).
        Sorties : rien (`None`).
        Pré-requis : `cases` doit représenter un plateau rectangulaire.
        """
        self.robots = list(robots)
        self.largeur = largeur
        self.hauteur = hauteur
        self.cases = [list(ligne) for ligne in cases]
        self.aleatoire = random.Random(graine)
        self.mains = {}
        self.cartes_du_tour = []
        self._fins_de_manche = []
        self.drapeaux = []
        self.equipe_gagnante = None
        self.animation_callback = None
        self.tir_callback = None
        self.signature_plateau = None
        self.distance_actions_cache = {}
        self.nouvelle_pioche()

    def nouvelle_pioche(self, cartes_par_robot=None):
        """
        Role : tire cinq cartes aléatoires ou utilise les cartes fournies, puis organise les cartes en manches, une carte par robot et par manche.
        Entrees : `cartes_par_robot` (`dict[int, list[Carte]]` ou `None`).
        Sorties : rien (`None`).
        Pré-requis : les robots doivent posséder l'attribut `est_detruit`.
        """
        # Chaque robot reçoit cinq cartes possibles, puis n'en conserve que trois.
        self.mains = cartes_par_robot or {
            id(robot): self.aleatoire.sample(
                tirer_main(self.aleatoire, self.CARTES_A_TIRER),
                self.CARTES_PAR_ROBOT,
            )
            for robot in self.robots if not robot.est_detruit
        }
        self.cartes_du_tour = []
        self._fins_de_manche = []
        self._organiser_cartes_par_manches()

    def installer_cartes(self, cartes_par_robot):
        """
        Role : associe les cartes aux robots actifs et les organise en manches, une carte par robot et par manche, selon la vitesse.
        Entrees : `cartes_par_robot` (`dict[int, list[Carte]]`).
        Sorties : rien (`None`).
        Pré-requis : les clés du dictionnaire doivent être des identifiants de robots.
        """
        self.mains = {
            id(robot): list(cartes_par_robot.get(id(robot), []))
            for robot in self.robots
            if not robot.est_detruit
        }
        self.cartes_du_tour = []
        self._fins_de_manche = []
        self._organiser_cartes_par_manches()

    def _organiser_cartes_par_manches(self):
        """
        Role : aucun
        Entrees : aucune
        Sorties : aucune
        Pré-requis : aucun
        """
        mains_triees = {
            id(robot): sorted(
                self.mains[id(robot)],
                key=lambda carte: carte.vitesse,
                reverse=True,
            )
            for robot in self.robots
            if not robot.est_detruit
        }
        nombre_de_manches = max(
            (len(cartes) for cartes in mains_triees.values()),
            default=0,
        )
        for index_manche in range(nombre_de_manches):
            manche = [
                (robot, mains_triees[id(robot)][index_manche])
                for robot in self.robots
                if (
                    not robot.est_detruit
                    and index_manche < len(mains_triees[id(robot)])
                )
            ]
            manche.sort(key=lambda element: element[1].vitesse, reverse=True)
            self.cartes_du_tour.extend(manche)
            self._fins_de_manche.extend(
                index == len(manche) - 1 for index in range(len(manche))
            )

    def carte_actuelle(self):
        """
        Role : lit le premier élément de la file des cartes du tour.
        Entrees : aucun.
        Sorties : couple robot-carte (`tuple[Robot, Carte]`) ou `None`.
        Pré-requis : aucun.
        """
        return self.cartes_du_tour[0] if self.cartes_du_tour else None

    def dans_plateau(self, x, y):
        """
        Role : teste si une position appartient au plateau.
        Entrees : x (int) : abscisse ; y (int) : ordonnee
        Sorties : bool : position valide
        Pré-requis : aucun
        """
        return self._dans_plateau(x, y)

    def passage_possible(self, x, y, direction):
        """
        Role : teste si un passage est libre entre deux cases.
        Entrees : x (int) : abscisse ; y (int) : ordonnee ; direction (Direction) : direction
        Sorties : bool : passage libre
        Pré-requis : x et y sont dans le plateau
        """
        return self._passage_possible(x, y, direction)

    def jouer_carte_actuelle(self, jouer):
        """
        Role : retire la carte, déplace et fait tirer le robot si demandé, puis actualise la victoire.
        Entrees : `jouer` (`bool`).
        Sorties : robot concerné (`Robot`) ou `None`.
        Pré-requis : la file des cartes doit contenir des cartes valides.
        """
        actuelle = self.carte_actuelle()
        if actuelle is None:
            return None
        robot, carte = actuelle
        self.cartes_du_tour.pop(0)
        fin_de_manche = self._fins_de_manche.pop(0)
        self.mains[id(robot)].remove(carte)
        if jouer and not robot.est_detruit:
            robot.actions_recentes.append(carte.action)
            del robot.actions_recentes[:-4]
            if carte.action == ActionCarte.AVANCER:
                avancer(self, robot, robot.orientation, set())
            elif carte.action in (
                ActionCarte.TOURNER_DROITE,
                ActionCarte.TOURNER_GAUCHE,
            ):
                robot.executer_action(carte.action)
            tirer(self, robot)
        if fin_de_manche and self.equipe_gagnante is None:
            faire_avancer_les_tapis(self)
        self._actualiser_victoire()
        if not self.cartes_du_tour:
            self._actualiser_victoire()
        return robot

    def _actualiser_victoire(self) -> None:
        """
        Role : vérifie si tous les drapeaux ont la même couleur ou si les adversaires sont éliminés.
        Entrees : aucun.
        Sorties : rien (`None`).
        Pré-requis : les robots et drapeaux doivent être cohérents.
        """
        equipes = dict.fromkeys(robot.couleur for robot in self.robots)
        for equipe in equipes:
            if self.drapeaux and all(
                drapeau.couleur == equipe for drapeau, _, _ in self.drapeaux
            ):
                self.equipe_gagnante = equipe
                return
            if all(robot.est_detruit or robot.couleur == equipe for robot in self.robots):
                self.equipe_gagnante = equipe
                return

    def _effet_case(self, robot, tapis_visites):
        """
        Role : gère les trous, bonus, réparations, drapeaux, tapis et changements d'orientation des tapis rotateurs.
        Entrees : `robot` (`Robot`), `tapis_visites` (`set[tuple[int, int]]`).
        Sorties : rien (`None`).
        Pré-requis : `robot` doit être positionné dans les limites du plateau.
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
        self._capturer_drapeau(robot)

    def _faire_tirer_ennemis_sur(self, cible):
        """
        Role : fait tirer chaque ennemi actif dont la cible est le premier robot visible dans son orientation.
        Entrees : `cible` (`Robot`).
        Sorties : rien (`None`).
        Pré-requis : `cible` doit être un robot actif présent sur le plateau.
        """
        faire_tirer_ennemis_sur(self, cible)

    def _orientation_apres_rotation(self, orientation):
        """
        Role : applique le sens de rotation indiqué par la flèche du tapis rotateur.
        Entrees : `orientation` (`Direction`).
        Sorties : nouvelle orientation (`Direction`).
        Pré-requis : `orientation` doit être une valeur de `Direction`.
        """
        from entites.direction import tourner_gauche
        return tourner_gauche(orientation)

    def _capturer_drapeau(self, robot: Robot) -> None:
        """
        Role : attribue le drapeau à l'équipe du robot.
        Entrees : `robot` (`Robot`).
        Sorties : rien (`None`).
        Pré-requis : les coordonnées des drapeaux doivent être valides.
        """
        for drapeau, x, y in self.drapeaux:
            if (robot.x, robot.y) == (x, y):
                drapeau.couleur = robot.couleur
                drapeau.equipe_capture = robot.couleur

    def _passage_possible(self, x: int, y: int, direction: Direction) -> bool:
        """
        Role : contrôle les murs de la case de départ et de la case cible.
        Entrees : `x` (`int`), `y` (`int`), `direction` (`Direction`).
        Sorties : passage libre ou non (`bool`).
        Pré-requis : `(x, y)` doit être une position du plateau.
        """
        nx, ny = x + direction.value[0], y + direction.value[1]
        if not self._dans_plateau(nx, ny):
            return False
        opposee = {
            Direction.NORD: Direction.SUD, Direction.EST: Direction.OUEST,
            Direction.SUD: Direction.NORD, Direction.OUEST: Direction.EST,
        }[direction]
        return not (
            self.cases[y][x].a_un_mur(direction)
            or self.cases[ny][nx].a_un_mur(opposee)
        )

    def _dans_plateau(self, x: int, y: int) -> bool:
        """
        Role : compare les coordonnées aux dimensions de la partie.
        Entrees : `x` (`int`), `y` (`int`).
        Sorties : position valide ou non (`bool`).
        Pré-requis : les dimensions doivent être positives.
        """
        return 0 <= x < self.largeur and 0 <= y < self.hauteur

    def _robot_a(self, x, y):
        """
        Role : parcourt les robots et ignore ceux qui sont détruits.
        Entrees : `x` (`int`), `y` (`int`).
        Sorties : robot trouvé (`Robot`) ou `None`.
        Pré-requis : aucun.
        """
        return next((r for r in self.robots if not r.est_detruit and (r.x, r.y) == (x, y)), None)
