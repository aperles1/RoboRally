"""
Auteur : Perles Alexis
Date de dernière modification : 30/11/2026
Contenu : Niveaux de test progressifs (petits plateaux, un robot, un objectif) pour l'apprentissage du perceptron.
          Chaque niveau ajoute une difficulté : objectif seul, mur, tapis qui accélère, trous, tapis qui
          pousse dans un trou, puis tout combiné. Les départs sont fixes : aucun hasard n'intervient.
"""

from dataclasses import dataclass

from entites.case import Case
from entites.direction import Direction
from entites.drapeau import Drapeau
from entites.robot import Robot
from entites.type_case import TypeCase
from regles.jeu import Jeu

# Abréviations des directions, pour écrire les départs de façon compacte.
N = Direction.NORD
E = Direction.EST
S = Direction.SUD
O = Direction.OUEST
TAILLE_NIVEAU = 7
COULEUR_ROBOT = "bleu"


@dataclass(frozen=True)
class Niveau:
    """
    Role : niveau de test.
    Attributs : nom (str), ordre (int) : rang de difficulté, description (str), objectif (tuple) : case (x, y),
                departs (tuple) : départs (x, y, orientation), murs (tuple) : ((x, y), côté du mur),
                trous (tuple) : cases (x, y), tapis (tuple) : ((x, y), TypeCase du tapis), taille (int)
    """
    nom: str
    ordre: int
    description: str
    objectif: tuple
    departs: tuple
    murs: tuple = ()
    trous: tuple = ()
    tapis: tuple = ()
    taille: int = TAILLE_NIVEAU

    def creer_plateau(self):
        """
        Role : construit la grille du niveau : tapis, trous et murs.
        Entrees : aucune
        Sorties : list : grille de cases, cases[y][x]
        Pré-requis : les positions du niveau sont dans le plateau
        """
        cases = []
        for _ in range(self.taille):
            ligne = []
            for _ in range(self.taille):
                ligne.append(Case())
            cases.append(ligne)
        for (x, y), type_tapis in self.tapis:
            cases[y][x] = Case(type_tapis)
        for x, y in self.trous:
            cases[y][x] = Case(TypeCase.TROU)
        for (x, y), direction in self.murs:
            cases[y][x].ajouter_mur(direction)
        return cases

    def creer_jeu(self, depart):
        """
        Role : crée une partie du niveau avec le robot placé sur un départ et un drapeau sur l'objectif.
        Entrees : depart (tuple) : (x, y, orientation)
        Sorties : tuple : partie (Jeu) et robot (Robot)
        Pré-requis : aucun
        """
        x, y, orientation = depart
        robot = Robot("Robot test", x, y, orientation, COULEUR_ROBOT)
        jeu = Jeu([robot], self.taille, self.taille, self.creer_plateau(), graine=0)
        jeu.drapeaux = [(Drapeau("rouge"), self.objectif[0], self.objectif[1])]
        return jeu, robot


def tapis_vertical(x, y_debut, y_fin, type_tapis):
    """
    Role : décrit une colonne de tapis identiques.
    Entrees : x (int) : colonne ; y_debut, y_fin (int) : lignes de début (incluse) et de fin (exclue) ;
              type_tapis (TypeCase) : sens des tapis
    Sorties : tuple : couples ((x, y), type_tapis)
    Pré-requis : y_debut <= y_fin
    """
    tapis = []
    for y in range(y_debut, y_fin):
        tapis.append(((x, y), type_tapis))
    return tuple(tapis)


NIVEAUX = (
    Niveau(
        nom="1_objectif_seul",
        ordre=1,
        description="Plateau vide : aller jusqu'à l'objectif",
        objectif=(3, 1),
        departs=((3, 5, N), (3, 5, S), (0, 5, E), (6, 6, O),
                 (1, 2, S), (5, 3, N), (3, 4, E), (6, 0, S)),
    ),
    Niveau(
        nom="2_mur",
        ordre=2,
        description="Un mur entre le robot et l'objectif : il faut le contourner",
        objectif=(3, 1),
        departs=((3, 5, N), (3, 4, N), (2, 6, E), (4, 5, O),
                 (3, 6, S), (2, 4, N), (4, 4, N), (3, 3, O)),
        murs=(((2, 3), N), ((3, 3), N), ((4, 3), N)),
    ),
    Niveau(
        nom="3_tapis",
        ordre=3,
        description="Un tapis roulant qui emmène plus vite vers l'objectif",
        objectif=(3, 0),
        departs=((3, 6, N), (1, 6, N), (5, 5, O), (0, 4, E),
                 (6, 3, O), (2, 6, E), (4, 6, N), (1, 3, E)),
        tapis=tapis_vertical(3, 2, 6, TypeCase.TAPIS_NORD),
    ),
    Niveau(
        nom="4_trous",
        ordre=4,
        description="Une rangée de trous entre le robot et l'objectif",
        objectif=(3, 1),
        departs=((3, 5, N), (3, 4, N), (2, 6, N), (5, 4, O),
                 (0, 6, E), (4, 5, N), (2, 4, E), (6, 6, N)),
        trous=((2, 3), (3, 3), (4, 3), (1, 5)),
    ),
    Niveau(
        nom="5_tapis_piege",
        ordre=5,
        description="Un tapis qui pousse dans un trou au milieu du chemin",
        objectif=(3, 1),
        departs=((3, 5, N), (3, 6, N), (2, 5, E), (5, 5, N),
                 (1, 6, N), (4, 4, N), (3, 4, N), (0, 5, E)),
        trous=((2, 3), (4, 3)),
        tapis=(((3, 3), TypeCase.TAPIS_OUEST),),
    ),
    Niveau(
        nom="6_complet",
        ordre=6,
        description="Mur, tapis et trous réunis",
        objectif=(5, 0),
        departs=((1, 6, N), (3, 6, E), (0, 4, E), (6, 6, O),
                 (2, 5, N), (4, 6, N), (0, 2, S), (6, 4, N)),
        murs=(((1, 3), N), ((2, 3), N), ((3, 3), N)),
        trous=((4, 3), (4, 2), (2, 1)),
        tapis=tapis_vertical(5, 2, 6, TypeCase.TAPIS_NORD),
    ),
)


def trouver_niveau(nom):
    """
    Role : retrouve un niveau à partir de son nom.
    Entrees : nom (str) : nom du niveau, par exemple "2_mur"
    Sorties : Niveau ou None : niveau trouvé, None si le nom est inconnu
    Pré-requis : aucun
    """
    for niveau in NIVEAUX:
        if niveau.nom == nom:
            return niveau
    return None
