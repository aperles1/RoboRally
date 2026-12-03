"""
Auteur : Perles Alexis
Date de dernière modification : 30/11/2026
Contenu : Modélise une case du plateau : son terrain, ses murs et sa flèche de rotation.
"""

from dataclasses import dataclass, field

from entites.direction import Direction
from entites.type_case import TypeCase


@dataclass
class Case:
    """
    Role : case du plateau.
    Attributs : type_case (TypeCase) : terrain ; murs (list) : directions des côtés murés ;
                rotation (int ou None) : angle de l'image d'un tapis qui tourne le robot, None sinon
    """
    type_case: TypeCase = TypeCase.VIDE
    murs: list = field(default_factory=list)
    rotation: int = None

    def ajouter_mur(self, direction):
        """
        Role : ajoute un mur sur un côté de la case, s'il n'y est pas déjà.
        Entrees : direction (Direction) : côté du mur
        Sorties : aucune
        Pré-requis : aucun
        """
        if direction not in self.murs:
            self.murs.append(direction)

    def a_un_mur(self, direction):
        """
        Role : teste la présence d'un mur sur un côté de la case.
        Entrees : direction (Direction) : côté à tester
        Sorties : bool : vrai s'il y a un mur
        Pré-requis : aucun
        """
        return direction in self.murs

    def direction_tapis(self):
        """
        Role : donne la direction dans laquelle le tapis de la case pousse le robot.
        Entrees : aucune
        Sorties : Direction ou None : direction du tapis, None si la case n'est pas un tapis
        Pré-requis : aucun
        """
        if self.type_case == TypeCase.TAPIS_NORD:
            return Direction.NORD
        if self.type_case == TypeCase.TAPIS_EST:
            return Direction.EST
        if self.type_case == TypeCase.TAPIS_SUD:
            return Direction.SUD
        if self.type_case == TypeCase.TAPIS_OUEST:
            return Direction.OUEST
        return None
