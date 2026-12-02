"""
Auteur : Perles Alexis
Date de dernière modification : 30/11/2026
Contenu : Définit les types de cases du plateau et reconnaît les tapis roulants.
"""

from enum import Enum


class TypeCase(Enum):
    """
    Role : nature du terrain d'une case ; la valeur est le nom affiché.
    Pré-requis : aucun
    """
    VIDE = "Vide"
    TROU = "Trou"
    REPARATION = "Réparation"
    BONUS = "Bonus"
    TAPIS_NORD = "Tapis nord"
    TAPIS_EST = "Tapis est"
    TAPIS_SUD = "Tapis sud"
    TAPIS_OUEST = "Tapis ouest"


TYPES_TAPIS = (TypeCase.TAPIS_NORD, TypeCase.TAPIS_EST, TypeCase.TAPIS_SUD, TypeCase.TAPIS_OUEST)


def est_tapis(type_case):
    """
    Role : indique si un type de case est un tapis roulant.
    Entrees : type_case (TypeCase) : type de terrain
    Sorties : bool : vrai pour un tapis
    Pré-requis : aucun
    """
    return type_case in TYPES_TAPIS
