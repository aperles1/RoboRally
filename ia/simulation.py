"""
Auteur : Perles Alexis
Date de dernière modification : 25/11/2026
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
    resultat = _chercher_bfs(jeu, depart, cible, 1000)
    distance = len(resultat) if resultat is not None else float("inf")
    jeu.distance_actions_cache[cle] = distance
    return distance


def _chercher_bfs(jeu, depart, cible, maximum):
    """
    Role : cherche un chemin minimal dans les etats du robot.
    Entrees : jeu (Jeu) : partie ; depart (tuple) : etat initial ; cible (tuple) : position cible ; maximum (int) : profondeur maximale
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
