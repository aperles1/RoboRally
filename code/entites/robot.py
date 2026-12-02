"""
Auteur : Perles Alexis, Maelys Rameau
Date de dernière modification : 30/11/2026
Contenu : Modélise un robot : position, orientation, points de vie, bonus et historique récent.
"""

from dataclasses import dataclass, field

from entites.direction import ActionCarte, tourner_droite, tourner_gauche


# eq=False : deux robots aux mêmes valeurs restent deux robots différents
# (ils sont comparés par identité, comme des objets distincts).
@dataclass(eq=False)
class Robot:
    """
    Role : robot d'une équipe.
    Attributs : nom (str), x et y (int) : case, orientation (Direction), couleur (str) : équipe,
                pv (int) : points de vie, est_detruit (bool), bonus_degats (int) : dégâts ajoutés au
                prochain tir, bouclier (int) : tirs encore absorbés, positions_recentes (list) : dernières
                cases occupées, actions_recentes (list) : dernières actions jouées
    """
    nom: str
    x: int
    y: int
    orientation: object
    couleur: str
    pv: int = 3
    est_detruit: bool = False
    bonus_degats: int = 0
    bouclier: int = 0
    positions_recentes: list = field(default_factory=list)
    actions_recentes: list = field(default_factory=list)

    def __post_init__(self):
        """
        Role : place la case de départ dans l'historique des positions.
        Entrees : aucune
        Sorties : aucune
        Pré-requis : x et y sont les coordonnées de départ
        """
        if len(self.positions_recentes) == 0:
            self.positions_recentes.append((self.x, self.y))

    def deplacer(self, direction):
        """
        Role : déplace le robot d'une case, sans vérifier les règles.
        Entrees : direction (Direction) : sens du déplacement
        Sorties : aucune
        Pré-requis : la case d'arrivée a été vérifiée par les règles du jeu
        """
        self.x = self.x + direction.value[0]
        self.y = self.y + direction.value[1]

    def recevoir_degats(self, degats):
        """
        Role : applique un tir : le bouclier l'absorbe s'il est actif, sinon le robot perd des points de vie.
        Entrees : degats (int) : nombre de points de vie retirés
        Sorties : aucune
        Pré-requis : degats est positif
        """
        if self.bouclier > 0:
            self.bouclier = self.bouclier - 1
            return
        self.pv = max(0, self.pv - degats)
        self.est_detruit = self.pv == 0

    def utiliser_case_bonus(self, type_bonus, aleatoire):
        """
        Role : applique l'effet d'une case de réparation ou de bonus.
        Entrees : type_bonus (str) : "reparation" ou "bonus" ; aleatoire (random.Random) : hasard de la partie
        Sorties : aucune
        Pré-requis : aucun
        """
        if type_bonus == "reparation":
            self.pv = min(3, self.pv + 1)
        elif type_bonus == "bonus":
            # Le bonus est tiré au hasard : tir renforcé ou bouclier.
            if aleatoire.choice(["degats", "bouclier"]) == "degats":
                self.bonus_degats = 2
            else:
                self.bouclier = 2

    def tourner(self, action):
        """
        Role : tourne le robot d'un quart de tour selon une carte de rotation.
        Entrees : action (ActionCarte) : TOURNER_DROITE ou TOURNER_GAUCHE
        Sorties : aucune
        Pré-requis : aucun
        """
        if action == ActionCarte.TOURNER_GAUCHE:
            self.orientation = tourner_gauche(self.orientation)
        elif action == ActionCarte.TOURNER_DROITE:
            self.orientation = tourner_droite(self.orientation)
