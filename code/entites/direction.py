"""
Auteur : Perles Alexis, Maelys Rameau
Date de dernière modification : 30/11/2026
Contenu : Définit les quatre directions du plateau, les actions des cartes et les rotations.
"""

from enum import Enum


class Direction(Enum):
    """
    Role : direction cardinale ; la valeur est le vecteur (écart en x, écart en y) d'un pas.
    Pré-requis : l'axe y est orienté vers le bas (le nord diminue y).
    """
    NORD = (0, -1)
    EST = (1, 0)
    SUD = (0, 1)
    OUEST = (-1, 0)


class ActionCarte(Enum):
    """
    Role : action inscrite sur une carte ; la valeur est le texte affiché.
    Pré-requis : aucun
    """
    AVANCER = "Avancer"
    TOURNER_DROITE = "Tourner à droite"
    TOURNER_GAUCHE = "Tourner à gauche"


# Les directions dans le sens des aiguilles d'une montre.
ORDRE_HORAIRE = (Direction.NORD, Direction.EST, Direction.SUD, Direction.OUEST)


def tourner_droite(direction):
    """
    Role : tourne une direction d'un quart de tour vers la droite.
    Entrees : direction (Direction) : direction initiale
    Sorties : Direction : direction obtenue
    Pré-requis : aucun
    """
    position = ORDRE_HORAIRE.index(direction)
    return ORDRE_HORAIRE[(position + 1) % 4]


def tourner_gauche(direction):
    """
    Role : tourne une direction d'un quart de tour vers la gauche.
    Entrees : direction (Direction) : direction initiale
    Sorties : Direction : direction obtenue
    Pré-requis : aucun
    """
    position = ORDRE_HORAIRE.index(direction)
    # + 3 plutôt que - 1 : on reste positif avant le modulo.
    return ORDRE_HORAIRE[(position + 3) % 4]


def direction_opposee(direction):
    """
    Role : donne la direction opposée (demi-tour).
    Entrees : direction (Direction) : direction initiale
    Sorties : Direction : direction opposée
    Pré-requis : aucun
    """
    return tourner_droite(tourner_droite(direction))
