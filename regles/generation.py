"""
Auteur : Perles Alexis
Date de dernière modification : 30/11/2026
Contenu : Construit le plateau fixe de 12 x 12 cases et la partie de base à 4 robots.
"""

from entites.case import Case
from entites.direction import Direction
from entites.drapeau import Drapeau
from entites.robot import Robot
from entites.type_case import TypeCase
from regles.jeu import Jeu

TAILLE_PLATEAU = 12

# Tapis roulants : ((x, y), type, angle de l'image de rotation ou None pour un tapis droit).
TAPIS = (
    ((3, 2), TypeCase.TAPIS_EST, None), ((4, 2), TypeCase.TAPIS_EST, None),
    ((5, 2), TypeCase.TAPIS_NORD, 180), ((5, 1), TypeCase.TAPIS_NORD, None),
    ((5, 0), TypeCase.TAPIS_NORD, None), ((6, 9), TypeCase.TAPIS_OUEST, None),
    ((5, 9), TypeCase.TAPIS_OUEST, None), ((4, 9), TypeCase.TAPIS_SUD, 0),
    ((4, 10), TypeCase.TAPIS_SUD, None), ((4, 11), TypeCase.TAPIS_SUD, None),
    ((2, 4), TypeCase.TAPIS_SUD, None), ((2, 5), TypeCase.TAPIS_SUD, None),
    ((2, 6), TypeCase.TAPIS_EST, 90), ((3, 6), TypeCase.TAPIS_EST, None),
    ((4, 6), TypeCase.TAPIS_EST, None), ((9, 4), TypeCase.TAPIS_NORD, None),
    ((9, 5), TypeCase.TAPIS_NORD, None), ((9, 6), TypeCase.TAPIS_NORD, 180),
    ((8, 6), TypeCase.TAPIS_EST, None), ((7, 6), TypeCase.TAPIS_EST, None),
)
TROUS = ((1, 4), (5, 5), (8, 3), (3, 9), (10, 6))
BONUS = ((2, 1), (5, 4), (9, 8))
REPARATIONS = ((4, 7), (7, 4), (10, 8))
# Murs : ((x, y), côté de la case). Un mur n'est posé que sur une case vide.
MURS = (
    ((0, 2), Direction.NORD), ((3, 3), Direction.EST),
    ((6, 3), Direction.SUD), ((9, 3), Direction.OUEST),
    ((4, 5), Direction.NORD), ((6, 6), Direction.EST),
    ((8, 6), Direction.SUD), ((3, 7), Direction.OUEST),
    ((6, 9), Direction.NORD), ((11, 8), Direction.EST),
    ((4, 11), Direction.SUD), ((10, 10), Direction.OUEST),
)


def creer_plateau():
    """
    Role : construit la grille fixe du plateau de base : tapis, trous, bonus, réparations et murs.
    Entrees : aucune
    Sorties : list : grille de cases, cases[y][x]
    Pré-requis : aucun
    """
    cases = []
    for _ in range(TAILLE_PLATEAU):
        ligne = []
        for _ in range(TAILLE_PLATEAU):
            ligne.append(Case())
        cases.append(ligne)
    for (x, y), type_tapis, rotation in TAPIS:
        cases[y][x] = Case(type_tapis, rotation=rotation)
    for x, y in TROUS:
        cases[y][x] = Case(TypeCase.TROU)
    for x, y in BONUS:
        cases[y][x] = Case(TypeCase.BONUS)
    for x, y in REPARATIONS:
        cases[y][x] = Case(TypeCase.REPARATION)
    for (x, y), direction in MURS:
        if cases[y][x].type_case == TypeCase.VIDE:
            cases[y][x].ajouter_mur(direction)
    return cases


def creer_partie(graine=None):
    """
    Role : crée une partie sur le plateau de base : 2 équipes de 2 robots et 4 drapeaux.
    Entrees : graine (int ou None) : graine du hasard (cartes et bonus), None pour une partie au hasard
    Sorties : Jeu : partie prête à jouer
    Pré-requis : aucun
    """
    robots = [
        Robot("Robot Bleu 1", 0, 0, Direction.EST, "bleu"),
        Robot("Robot Bleu 2", 1, 0, Direction.EST, "bleu"),
        Robot("Robot Rouge 1", 10, 11, Direction.OUEST, "rouge"),
        Robot("Robot Rouge 2", 11, 11, Direction.OUEST, "rouge"),
    ]
    jeu = Jeu(robots, TAILLE_PLATEAU, TAILLE_PLATEAU, creer_plateau(), graine)
    jeu.drapeaux = [
        (Drapeau("bleu"), 3, 1),
        (Drapeau("bleu"), 4, 4),
        (Drapeau("rouge"), 8, 10),
        (Drapeau("rouge"), 10, 9),
    ]
    return jeu
