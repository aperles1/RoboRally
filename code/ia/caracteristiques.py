"""
Auteur : Perles Alexis
Date de dernière modification : 30/11/2026
Contenu : Caractéristiques locales, ramenées dans [-1, 1], que le perceptron utilise pour juger une action.

Ce sont des perceptions locales : le robot sait s'il se rapproche à vol d'oiseau, s'il bute, s'il tombe,
si le tapis l'emporte vers l'objectif et ce qu'il a devant lui ; il voit aussi les ennemis qui pourraient
lui tirer dessus, celui qu'il peut viser et le robot qu'il va pousser. Il ne connaît pas le plus court
chemin : c'est au perceptron d'apprendre, coup après coup, quel poids donner à chaque perception.
"""

from entites.direction import ActionCarte
from entites.type_case import TypeCase, est_tapis
from ia.simulation import ISSUE_BLOQUE, ISSUE_CHUTE, simuler_action

NOMS_CARACTERISTIQUES = (
    "rapprochement",
    "alignement",
    "avance",
    "vitesse",
    "bloque",
    "chute",
    "tapis_favorable",
    "obstacle_devant",
    "rotation_opposee",
    "position_deja_visee",
    "action_repetee",
    "rotation_sans_avancer",
    # Perceptions des adversaires (nulles dans les niveaux de test, où le robot est seul) :
    "expose_tir",       # nombre d'ennemis qui tireraient sur la case d'arrivée (0.5 par tireur)
    "tir_mortel",       # 1 si ces tirs suffisent à détruire le robot (points de vie + bouclier)
    "cible_en_ligne",   # 1 si, après l'action, le premier robot dans la ligne de tir est un ennemi
    "case_occupee",     # 1 si la carte fait avancer vers une case occupée par un robot (poussée)
)

ROTATIONS = (ActionCarte.TOURNER_DROITE, ActionCarte.TOURNER_GAUCHE)


def extraire_caracteristiques(jeu, robot, action, vitesse, actions_precedentes, contexte=None, etat_initial=None):
    """
    Role : calcule les 16 valeurs qui décrivent une action dans la situation du robot.
    Entrees : jeu (Jeu) : partie ; robot (Robot) : robot évalué ; action (ActionCarte) : action jugée ;
              vitesse (int) : vitesse de la carte (50 = neutre) ; actions_precedentes (list) : actions jouées
              juste avant dans le tour ; contexte (dict ou None) : ennemis et objectif (voir preparer_contexte),
              calculé ici s'il vaut None ;
              etat_initial (tuple ou None) : état simulé (x, y, orientation), None pour l'état réel du robot
    Sorties : list : 16 réels dans [-1, 1], dans l'ordre de NOMS_CARACTERISTIQUES
    Pré-requis : le robot est actif
    """
    if contexte is None:
        contexte = preparer_contexte(jeu, robot)
    objectif = contexte["objectif"]
    if etat_initial is None:
        etat_initial = (robot.x, robot.y, robot.orientation)
    x, y, orientation_depart = etat_initial
    x_apres, y_apres, orientation, issue = simuler_action(jeu, x, y, orientation_depart, action)
    position = (x_apres, y_apres)

    # rapprochement = (distance avant - distance après) / 2 : 0.5 pour un pas, 1 avec l'aide d'un tapis.
    rapprochement = (distance_manhattan(x, y, objectif) - distance_manhattan(x_apres, y_apres, objectif)) / 2
    if issue == ISSUE_CHUTE:
        tapis = 0.0
        obstacle = 0.0
    else:
        tapis = tapis_favorable(jeu, position, objectif)
        obstacle = obstacle_devant(jeu, position, orientation)
    valeurs = [
        rapprochement,
        alignement(orientation, position, objectif),
        float(action == ActionCarte.AVANCER),
        normaliser(vitesse, 100),
        float(issue == ISSUE_BLOQUE),
        float(issue == ISSUE_CHUTE),
        tapis,
        obstacle,
        rotation_opposee(actions_precedentes, action),
        position_deja_visee(robot, action, etat_initial),
        action_repetee(robot, action),
        float(action in ROTATIONS and rotation_sans_avancer(robot)),
    ]
    etat_final = (x_apres, y_apres, orientation)
    for valeur in perceptions_ennemis(jeu, robot, action, contexte["ennemis"], etat_initial, etat_final, issue):
        valeurs.append(valeur)

    caracteristiques = []
    for valeur in valeurs:
        caracteristiques.append(borner(float(valeur)))
    return caracteristiques


def preparer_contexte(jeu, robot):
    """
    Role : rassemble ce qui ne dépend pas de l'action jugée : les ennemis actifs et l'objectif du robot.
    Entrees : jeu (Jeu) : partie ; robot (Robot) : robot évalué
    Sorties : dict : {"ennemis": list de Robot, "objectif": tuple (x, y)}
    Pré-requis : le robot appartient à la partie
    """
    ennemis = []
    for autre in jeu.robots:
        if autre is not robot and autre.couleur != robot.couleur and not autre.est_detruit:
            ennemis.append(autre)
    # Drapeaux encore à prendre : ni à l'équipe du robot au départ, ni déjà capturés par elle.
    drapeaux = []
    for drapeau, x, y in jeu.drapeaux:
        if drapeau.couleur_origine != robot.couleur and drapeau.equipe_capture != robot.couleur:
            drapeaux.append((x, y))
    return {"ennemis": ennemis, "objectif": choisir_objectif(robot, drapeaux, ennemis)}


def choisir_objectif(robot, drapeaux, ennemis):
    """
    Role : choisit le drapeau à prendre le plus proche, sinon l'ennemi le plus proche, sinon la case du robot.
    Entrees : robot (Robot) ; drapeaux (list) : cases (x, y) des drapeaux à prendre ; ennemis (list) : robots adverses
    Sorties : tuple : case (x, y) visée
    Pré-requis : aucun
    """
    candidats = drapeaux
    if len(candidats) == 0:
        candidats = []
        for ennemi in ennemis:
            candidats.append((ennemi.x, ennemi.y))
    if len(candidats) == 0:
        return robot.x, robot.y
    plus_proche = candidats[0]
    for candidat in candidats:
        if distance_manhattan(robot.x, robot.y, candidat) < distance_manhattan(robot.x, robot.y, plus_proche):
            plus_proche = candidat
    return plus_proche


def premier_robot_vise(jeu, x, y, orientation, robot, position):
    """
    Role : suit une ligne de tir et renvoie le premier robot rencontré, en supposant le robot évalué
           placé en `position` (et non à sa vraie place).
    Entrees : jeu (Jeu) ; x, y (int) : case du tireur ; orientation (Direction) : sens du tir ;
              robot (Robot) : robot évalué ; position (tuple) : case simulée du robot évalué
    Sorties : Robot ou None : premier robot rencontré, None si un mur ou le bord arrête la ligne
    Pré-requis : (x, y) est dans le plateau
    """
    while jeu.passage_possible(x, y, orientation):
        x = x + orientation.value[0]
        y = y + orientation.value[1]
        if x == position[0] and y == position[1]:
            return robot
        for autre in jeu.robots:
            if autre is not robot and not autre.est_detruit and autre.x == x and autre.y == y:
                return autre
    return None


def compter_tireurs(jeu, robot, position, ennemis):
    """
    Role : compte les ennemis qui tireraient sur le robot s'il était placé en `position`.
    Entrees : jeu (Jeu) ; robot (Robot) : robot évalué ; position (tuple) : case simulée ; ennemis (list) : robots adverses actifs
    Sorties : int : nombre de tireurs
    Pré-requis : aucun
    """
    nombre = 0
    for ennemi in ennemis:
        if ennemi.x == position[0] and ennemi.y == position[1]:
            continue
        if premier_robot_vise(jeu, ennemi.x, ennemi.y, ennemi.orientation, robot, position) is robot:
            nombre = nombre + 1
    return nombre


def vise_un_ennemi(jeu, robot, position, orientation):
    """
    Role : indique si le premier robot dans la ligne de tir du robot (placé en `position`) est un ennemi.
    Entrees : jeu (Jeu) ; robot (Robot) ; position (tuple) : case simulée ; orientation (Direction) : orientation simulée
    Sorties : bool : vrai si un ennemi est visé
    Pré-requis : position est dans le plateau
    """
    cible = premier_robot_vise(jeu, position[0], position[1], orientation, robot, position)
    return cible is not None and cible is not robot and cible.couleur != robot.couleur


def perceptions_ennemis(jeu, robot, action, ennemis, etat_initial, etat_final, issue):
    """
    Role : calcule les quatre perceptions liées aux autres robots : exposition aux tirs, tir mortel,
           ennemi visé et robot poussé.
    Entrees : jeu (Jeu) ; robot (Robot) ; action (ActionCarte) ; ennemis (list) : robots adverses actifs ;
              etat_initial, etat_final (tuple) : (x, y, orientation) avant et après l'action simulée ;
              issue (str) : issue de la simulation
    Sorties : list : 4 réels, dans l'ordre de NOMS_CARACTERISTIQUES
    Pré-requis : aucun
    """
    x, y, orientation_depart = etat_initial
    occupee = 0.0
    if action == ActionCarte.AVANCER:
        x_devant = x + orientation_depart.value[0]
        y_devant = y + orientation_depart.value[1]
        for autre in jeu.robots:
            if autre is not robot and not autre.est_detruit and autre.x == x_devant and autre.y == y_devant:
                occupee = 1.0
    if issue == ISSUE_CHUTE or len(ennemis) == 0:
        return [0.0, 0.0, 0.0, occupee]
    position = (etat_final[0], etat_final[1])
    tireurs = compter_tireurs(jeu, robot, position, ennemis)
    resistance = robot.pv + robot.bouclier
    return [
        tireurs / 2,
        float(tireurs > 0 and tireurs >= resistance),
        float(vise_un_ennemi(jeu, robot, position, etat_final[2])),
        occupee,
    ]


def tapis_favorable(jeu, position, objectif):
    """
    Role : indique si le tapis sous le robot le pousse vers l'objectif (+1), à l'opposé (-1) ou de côté (0).
    Entrees : jeu (Jeu) ; position (tuple) : case du robot après l'action ; objectif (tuple) : case visée
    Sorties : float : dans [-1, 1], 0 hors d'un tapis
    Pré-requis : position est dans le plateau
    """
    case = jeu.cases[position[1]][position[0]]
    if not est_tapis(case.type_case):
        return 0.0
    return alignement(case.direction_tapis(), position, objectif)


def obstacle_devant(jeu, position, orientation):
    """
    Role : indique si la case devant le robot est inaccessible (bord, mur) ou dangereuse (trou).
    Entrees : jeu (Jeu) ; position (tuple) : case du robot ; orientation (Direction) : orientation du robot
    Sorties : float : 1.0 s'il y a un obstacle, sinon 0.0
    Pré-requis : position est dans le plateau
    """
    x, y = position
    if not jeu.passage_possible(x, y, orientation):
        return 1.0
    case_devant = jeu.cases[y + orientation.value[1]][x + orientation.value[0]]
    return float(case_devant.type_case == TypeCase.TROU)


def distance_manhattan(x, y, position):
    """
    Role : additionne les écarts horizontal et vertical entre deux cases.
    Entrees : x, y (int) : première case ; position (tuple) : seconde case (x, y)
    Sorties : int : distance de Manhattan
    Pré-requis : aucun
    """
    return abs(position[0] - x) + abs(position[1] - y)


def borner(valeur):
    """
    Role : ramène une valeur dans l'intervalle [-1, 1].
    Entrees : valeur (float)
    Sorties : float : valeur bornée
    Pré-requis : aucun
    """
    return max(-1.0, min(1.0, valeur))


def normaliser(valeur, maximum):
    """
    Role : ramène une valeur de [0, maximum] dans [-1, 1] : 2 * valeur / maximum - 1, puis borne le résultat.
    Entrees : valeur (float) ; maximum (float) : borne haute de la valeur
    Sorties : float : valeur normalisée
    Pré-requis : maximum est positif ou nul
    """
    if maximum == 0:
        return 0.0
    return borner(2 * valeur / maximum - 1)


def alignement(orientation, position, objectif):
    """
    Role : mesure si une direction pointe vers l'objectif : produit scalaire u . v / ||v||_1, où u est la
           direction et v le vecteur de la position vers l'objectif (1 = droit dessus, -1 = à l'opposé).
    Entrees : orientation (Direction) : direction u ; position (tuple) : case de départ ; objectif (tuple) : case visée
    Sorties : float : dans [-1, 1], 1 si la position est déjà l'objectif
    Pré-requis : aucun
    """
    ecart_x = objectif[0] - position[0]
    ecart_y = objectif[1] - position[1]
    longueur = abs(ecart_x) + abs(ecart_y)
    if longueur == 0:
        return 1.0
    produit_scalaire = orientation.value[0] * ecart_x + orientation.value[1] * ecart_y
    return borner(produit_scalaire / longueur)


def position_deja_visee(robot, action, etat_initial):
    """
    Role : indique si la carte fait avancer vers une case que le robot a occupée récemment.
    Entrees : robot (Robot) ; action (ActionCarte) ; etat_initial (tuple) : (x, y, orientation)
    Sorties : float : 1.0 si oui, sinon 0.0
    Pré-requis : aucun
    """
    if action != ActionCarte.AVANCER:
        return 0.0
    x, y, orientation = etat_initial
    case_visee = (x + orientation.value[0], y + orientation.value[1])
    return float(case_visee in robot.positions_recentes)


def action_repetee(robot, action):
    """
    Role : indique si l'action est la même que les deux dernières actions jouées par le robot.
    Entrees : robot (Robot) ; action (ActionCarte)
    Sorties : float : 1.0 si oui, sinon 0.0
    Pré-requis : aucun
    """
    actions = robot.actions_recentes
    return float(len(actions) >= 2 and actions[-1] == action and actions[-2] == action)


def rotation_sans_avancer(robot):
    """
    Role : indique si les deux dernières actions du robot sont des rotations (il tourne sur place).
    Entrees : robot (Robot)
    Sorties : bool : vrai si les deux dernières actions sont des rotations
    Pré-requis : aucun
    """
    actions = robot.actions_recentes
    return len(actions) >= 2 and actions[-1] in ROTATIONS and actions[-2] in ROTATIONS


def rotation_opposee(actions_precedentes, action):
    """
    Role : indique si l'action annule la rotation jouée juste avant (droite puis gauche, ou l'inverse).
    Entrees : actions_precedentes (list) : actions déjà jouées dans le tour ; action (ActionCarte)
    Sorties : float : 1.0 si oui, sinon 0.0
    Pré-requis : aucun
    """
    if len(actions_precedentes) == 0:
        return 0.0
    derniere = actions_precedentes[-1]
    droite_puis_gauche = derniere == ActionCarte.TOURNER_DROITE and action == ActionCarte.TOURNER_GAUCHE
    gauche_puis_droite = derniere == ActionCarte.TOURNER_GAUCHE and action == ActionCarte.TOURNER_DROITE
    return float(droite_puis_gauche or gauche_puis_droite)
