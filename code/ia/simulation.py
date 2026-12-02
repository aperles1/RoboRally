"""
Auteur : Perles Alexis
Date de dernière modification : 30/11/2026
Contenu : Simule une carte comme le moteur de jeu (sans les autres robots) et calcule la distance en
          actions jusqu'à une case (parcours en largeur).
"""

from entites.carte import ACTIONS
from entites.direction import ActionCarte, tourner_droite, tourner_gauche
from entites.type_case import TypeCase, est_tapis

ISSUE_OK = "ok"
ISSUE_BLOQUE = "bloque"   # mur ou bord : la carte ne déplace pas le robot
ISSUE_CHUTE = "chute"     # le robot tombe dans un trou


def simuler_action(jeu, x, y, orientation, action):
    """
    Role : simule une carte comme le moteur de jeu : l'action, puis la poussée du tapis en fin de manche
           (un robot posé sur un tapis avance d'une seule case, qu'il ait avancé ou tourné).
    Entrees : jeu (Jeu) : partie ; x, y (int) : case du robot ; orientation (Direction) ; action (ActionCarte)
    Sorties : tuple : (x, y, orientation, issue) avec issue parmi ISSUE_OK, ISSUE_BLOQUE, ISSUE_CHUTE
    Pré-requis : (x, y) est dans le plateau
    """
    issue = ISSUE_OK
    if action == ActionCarte.TOURNER_DROITE:
        orientation = tourner_droite(orientation)
    elif action == ActionCarte.TOURNER_GAUCHE:
        orientation = tourner_gauche(orientation)
    elif not jeu.passage_possible(x, y, orientation):
        issue = ISSUE_BLOQUE
    else:
        x = x + orientation.value[0]
        y = y + orientation.value[1]
        if jeu.cases[y][x].type_case == TypeCase.TROU:
            return x, y, orientation, ISSUE_CHUTE

    case = jeu.cases[y][x]
    if est_tapis(case.type_case):
        direction = case.direction_tapis()
        if case.rotation is not None:
            orientation = tourner_gauche(orientation)
        if jeu.passage_possible(x, y, direction):
            x = x + direction.value[0]
            y = y + direction.value[1]
            if jeu.cases[y][x].type_case == TypeCase.TROU:
                return x, y, orientation, ISSUE_CHUTE
    return x, y, orientation, issue


def simuler_sans_risque(jeu, x, y, orientation, action):
    """
    Role : simule une carte et ne garde que les issues sans risque.
    Entrees : jeu (Jeu) : partie ; x, y (int) : case ; orientation (Direction) ; action (ActionCarte)
    Sorties : tuple ou None : nouvel état (x, y, orientation), None si la carte bute ou fait tomber le robot
    Pré-requis : (x, y) est dans le plateau
    """
    x, y, orientation, issue = simuler_action(jeu, x, y, orientation, action)
    if issue != ISSUE_OK:
        return None
    return x, y, orientation


def distance_actions(jeu, depart, cible):
    """
    Role : calcule le nombre minimal d'actions sûres pour aller d'un état à une case. Le résultat est
           mémorisé dans jeu.distances_connues pour ne pas refaire le calcul.
    Entrees : jeu (Jeu) : partie ; depart (tuple) : état (x, y, orientation) ; cible (tuple) : case (x, y)
    Sorties : int ou float : nombre d'actions, float("inf") si la case est inaccessible
    Pré-requis : depart est dans le plateau
    """
    cle = (depart[0], depart[1], depart[2], cible[0], cible[1])
    if cle not in jeu.distances_connues:
        jeu.distances_connues[cle] = parcours_en_largeur(jeu, depart, cible)
    return jeu.distances_connues[cle]


def parcours_en_largeur(jeu, depart, cible):
    """
    Role : parcours en largeur des états (x, y, orientation) : comme chaque action coûte 1, le premier
           état trouvé sur la cible l'est avec le plus petit nombre d'actions.
    Entrees : jeu (Jeu) : partie ; depart (tuple) : état de départ ; cible (tuple) : case (x, y)
    Sorties : int ou float : nombre d'actions, float("inf") si la case est inaccessible
    Pré-requis : depart est dans le plateau
    """
    # deja_vus[y][x] contient les orientations déjà rencontrées sur la case (x, y).
    deja_vus = []
    for _ in range(jeu.hauteur):
        ligne = []
        for _ in range(jeu.largeur):
            ligne.append([])
        deja_vus.append(ligne)
    deja_vus[depart[1]][depart[0]].append(depart[2])
    # La file contient des couples (état, distance) ; « debut » indique le prochain élément à traiter.
    file_attente = [(depart, 0)]
    debut = 0
    while debut < len(file_attente):
        etat, distance = file_attente[debut]
        debut = debut + 1
        if etat[0] == cible[0] and etat[1] == cible[1]:
            return distance
        for action in ACTIONS:
            suivant = simuler_sans_risque(jeu, etat[0], etat[1], etat[2], action)
            if suivant is None or suivant[2] in deja_vus[suivant[1]][suivant[0]]:
                continue
            deja_vus[suivant[1]][suivant[0]].append(suivant[2])
            file_attente.append((suivant, distance + 1))
    return float("inf")

