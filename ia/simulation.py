"""
Auteur : Perles Alexis
Date de dernière modification : 18/11/2026
Contenu : Simule les actions comme le moteur de jeu et calcule les plus courts chemins (distance en actions).
"""

from collections import deque

from entites.direction import ActionCarte, tourner_droite, tourner_gauche
from entites.type_case import TypeCase, est_tapis


ACTIONS = (
    ActionCarte.AVANCER,
    ActionCarte.TOURNER_DROITE,
    ActionCarte.TOURNER_GAUCHE,
)


class Oracle:
    def __init__(self):
        """
        Role : initialise le cache de l’oracle.
        Entrees : aucune
        Sorties : aucune
        Pré-requis : aucun
        """
        self.memoire = {}
        self.calculs = 0
        self.reutilisations = 0

    def combinaison(self, jeu, robot, maximum=40):
        """
        Role : calcule une combinaison d’actions vers l’objectif.
        Entrees : jeu (Jeu), robot (Robot), maximum (int)
        Sorties : liste d’actions
        Pré-requis : le robot doit appartenir au jeu
        """
        cible = objectif(jeu, robot)
        if cible is None:
            return []

        cle = (
            _signature_carte(jeu),
            robot.couleur,
            robot.x,
            robot.y,
            robot.orientation,
            cible,
            maximum,
        )
        if cle in self.memoire:
            self.reutilisations += 1
            return list(self.memoire[cle])

        self.calculs += 1
        chemin = _chercher_combinaison(jeu, robot, cible, maximum)
        self.memoire[cle] = tuple(chemin)
        return list(chemin)

    def vider(self):
        """
        Role : vide le cache et réinitialise les statistiques.
        Entrees : aucune
        Sorties : aucune
        Pré-requis : aucun
        """
        self.memoire.clear()
        self.calculs = 0
        self.reutilisations = 0

    def statistiques(self):
        """
        Role : retourne les statistiques du cache.
        Entrees : aucune
        Sorties : dictionnaire de statistiques
        Pré-requis : aucun
        """
        return {
            "chemins_calcules": self.calculs,
            "chemins_reutilises": self.reutilisations,
            "chemins_memorises": len(self.memoire),
        }


ORACLE = Oracle()


def objectif(jeu, robot):
    """
    Role : détermine le drapeau adverse le plus proche.
    Entrees : jeu (Jeu), robot (Robot)
    Sorties : position ou aucune
    Pré-requis : le jeu doit fournir ses drapeaux
    """
    drapeaux_adverses = [
        (x, y)
        for drapeau, x, y in jeu.drapeaux
        if drapeau.couleur_origine != robot.couleur
        and drapeau.equipe_capture != robot.couleur
    ]
    if not drapeaux_adverses:
        return None
    return min(drapeaux_adverses, key=lambda position: distance(robot, position))


def combinaison(jeu, robot, maximum=40):
    """
    Role : calcule une combinaison d’actions vers l’objectif.
    Entrees : jeu (Jeu), robot (Robot), maximum (int)
    Sorties : liste d’actions
    Pré-requis : le robot doit appartenir au jeu
    """
    cible = objectif(jeu, robot)
    if cible is None:
        return []
    return ORACLE.combinaison(jeu, robot, maximum)


def _chercher_combinaison(jeu, robot, cible, maximum):
    """
    Role : recherche une combinaison d’actions.
    Entrees : jeu (Jeu), robot (Robot), cible (position), maximum (int)
    Sorties : liste d’actions
    Pré-requis : la cible doit être une position du plateau
    """
    resultat = _chercher_bfs(
        jeu, (robot.x, robot.y, robot.orientation), cible, maximum, True
    )
    return resultat or []


def prochaine_action(jeu, robot):
    """
    Role : retourne la première action vers l’objectif.
    Entrees : jeu (Jeu), robot (Robot)
    Sorties : action ou aucune
    Pré-requis : le robot doit appartenir au jeu
    """
    actions = combinaison(jeu, robot)
    return actions[0] if actions else None


def distance(robot, position):
    """
    Role : calcule la distance de Manhattan.
    Entrees : robot (Robot), position (tuple)
    Sorties : entier
    Pré-requis : la position doit contenir deux coordonnées
    """
    return abs(robot.x - position[0]) + abs(robot.y - position[1])


def distance_actions(jeu, robot, cible, position=None, orientation=None):
    """
    Role : calcule le nombre minimal d’actions vers une cible.
    Entrees : jeu (Jeu), robot (Robot), cible (position), position (tuple) ou aucune, orientation (Direction) ou aucune
    Sorties : entier ou infini
    Pré-requis : la cible doit être accessible au moteur de recherche
    """
    depart_position = (robot.x, robot.y) if position is None else position
    depart = (
        depart_position[0],
        depart_position[1],
        robot.orientation if orientation is None else orientation,
    )
    if jeu.signature_plateau is None:
        jeu.signature_plateau = _signature_carte(jeu)
    cle = (jeu.signature_plateau, depart[0], depart[1], depart[2], cible)
    if cle in jeu.distance_actions_cache:
        return jeu.distance_actions_cache[cle]
    resultat = _chercher_bfs(jeu, depart, cible, 1000, False)
    distance = len(resultat) if resultat is not None else float("inf")
    jeu.distance_actions_cache[cle] = distance
    return distance


def _chercher_bfs(jeu, depart, cible, maximum, retourner_actions):
    """
    Role : cherche un chemin minimal dans les etats du robot.
    Entrees : jeu (Jeu) : partie ; depart (tuple) : etat initial ; cible (tuple) : position cible ; maximum (int) : profondeur maximale ; retourner_actions (bool) : format de sortie
    Sorties : list ou None : chemin trouve
    Pré-requis : depart contient x, y et orientation
    """
    # Chaque état mémorise la position, l'orientation et le chemin parcouru.
    # BFS garantit le plus petit nombre d'actions lorsque chaque action coûte 1.
    file = deque([(depart, [])])
    visites = {depart}
    while file:
        etat, actions = file.popleft()
        if etat[:2] == cible:
            return actions
        if len(actions) == maximum:
            continue
        for action in ACTIONS:
            # On simule avant d'ajouter l'état : un trou, un mur ou une sortie
            # du plateau ne doit jamais entrer dans les candidats.
            suivant = _simuler(jeu, etat[0], etat[1], etat[2], action)
            if suivant is None or suivant in visites:
                continue
            visites.add(suivant)
            file.append((suivant, actions + [action]))
    return None


ISSUE_OK = "ok"
ISSUE_BLOQUE = "bloque"   # mur ou bord : la carte ne déplace pas le robot
ISSUE_CHUTE = "chute"     # le robot tombe dans un trou


def simuler_action(jeu, x, y, orientation, action):
    """
    Role : simule une carte comme le moteur de jeu : l'action, puis la poussée du tapis en fin de manche.
    Entrees : jeu (Jeu), x (int), y (int), orientation (Direction), action (ActionCarte)
    Sorties : tuple (x, y, orientation, issue) avec issue parmi ISSUE_OK, ISSUE_BLOQUE, ISSUE_CHUTE
    Pré-requis : la position doit appartenir au plateau

    Comme dans regles.deplacements.faire_avancer_les_tapis, un robot posé sur un
    tapis à la fin de la manche avance d'une seule case (et non jusqu'au bout du
    tapis), qu'il ait avancé ou tourné.
    """
    issue = ISSUE_OK
    if action == ActionCarte.TOURNER_DROITE:
        orientation = tourner_droite(orientation)
    elif action == ActionCarte.TOURNER_GAUCHE:
        orientation = tourner_gauche(orientation)
    elif (
        not jeu.dans_plateau(x + orientation.value[0], y + orientation.value[1])
        or not jeu.passage_possible(x, y, orientation)
    ):
        issue = ISSUE_BLOQUE
    else:
        x += orientation.value[0]
        y += orientation.value[1]
        if jeu.cases[y][x].type_case == TypeCase.TROU:
            return x, y, orientation, ISSUE_CHUTE

    case = jeu.cases[y][x]
    if est_tapis(case.type_case):
        direction = case.direction_tapis()
        if case.rotation is not None:
            orientation = jeu._orientation_apres_rotation(orientation)
        if jeu.passage_possible(x, y, direction):
            x += direction.value[0]
            y += direction.value[1]
            if jeu.cases[y][x].type_case == TypeCase.TROU:
                return x, y, orientation, ISSUE_CHUTE
    return x, y, orientation, issue


def _simuler(jeu, x, y, orientation, action):
    """
    Role : simule une action du robot et ne garde que les issues sans risque.
    Entrees : jeu (Jeu), x (int), y (int), orientation (Direction), action (ActionCarte)
    Sorties : état (x, y, orientation) ou None si la carte est bloquée ou fait tomber le robot
    Pré-requis : la position et l’action doivent être valides
    """
    x, y, orientation, issue = simuler_action(jeu, x, y, orientation, action)
    if issue != ISSUE_OK:
        return None
    return x, y, orientation


def _signature_carte(jeu):
    """
    Role : résume le plateau (types de cases, murs, rotations) en un tuple servant de clé de cache.
    Entrees : jeu (Jeu)
    Sorties : tuple : signature du plateau
    Pré-requis : jeu.cases est un plateau valide
    """
    return tuple(
        (
            case.type_case.value,
            tuple(direction.name for direction in case.murs),
            case.rotation,
        )
        for ligne in jeu.cases
        for case in ligne
    )
