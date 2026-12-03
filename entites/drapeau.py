"""
Auteur : Perles Alexis
Date de dernière modification : 30/11/2026
Contenu : Modélise un drapeau, son équipe d'origine et l'équipe qui l'a capturé.
"""

from dataclasses import dataclass, field


@dataclass
class Drapeau:
    """
    Role : drapeau posé sur le plateau.
    Attributs : couleur (str) : équipe qui le tient actuellement ; couleur_origine (str) : équipe
                de départ ; equipe_capture (str ou None) : dernière équipe qui l'a capturé
    """
    couleur: str
    couleur_origine: str = field(init=False)
    equipe_capture: str = None

    def __post_init__(self):
        """
        Role : retient la couleur de départ du drapeau.
        Entrees : aucune
        Sorties : aucune
        Pré-requis : couleur est le nom d'une équipe
        """
        self.couleur_origine = self.couleur
