"""
Auteur : Perles Alexis
Date de dernière modification : 18/11/2026
Contenu : Caractéristiques locales et normalisées dans [-1, 1] que le perceptron utilise pour juger une action (plateau et adversaires).

Ce sont des perceptions locales : le robot sait s'il se rapproche à vol d'oiseau,
s'il bute, s'il tombe, si le tapis l'emporte vers l'objectif et ce qu'il a devant
lui ; il voit aussi les ennemis qui pourraient lui tirer dessus, celui qu'il peut
viser et le robot qu'il va pousser. Il ne connaît pas le plus court chemin : c'est au perceptron d'apprendre,
coup après coup, quel poids donner à chaque perception.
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


def extraire_caracteristiques(
    jeu, robot, action, vitesse=50, cartes_precedentes=(), contexte=None, etat_initial=None,
):
    """
    Role : calcule les valeurs normalisées qui décrivent une action dans la situation du robot.
    Entrees : `jeu` (partie en cours), `robot` (robot évalué), `action` (action à évaluer), `vitesse` (vitesse de la carte, 50 = neutre), `cartes_precedentes` (actions jouées juste avant), `contexte` (objectif précalculé ou `None`), `etat_initial` (x, y, orientation simulés, ou `None` pour l'état réel du robot).
    Sorties : liste de caractéristiques normalisées (`list[float]`), dans l'ordre de NOMS_CARACTERISTIQUES.
    Pré-requis : `jeu`, `robot` et `action` doivent représenter une situation de jeu valide.
    """
    contexte = contexte or preparer_contexte(jeu, robot)
    objectif = contexte["objectif"]
    if etat_initial is None:
        etat_initial = (robot.x, robot.y, robot.orientation)
    x, y, orientation_depart = etat_initial
    x_apres, y_apres, orientation, issue = simuler_action(jeu, x, y, orientation_depart, action)
    position = (x_apres, y_apres)

    # rapprochement = (distance à vol d'oiseau avant - après) / 2 : 0.5 pour un pas, 1 avec l'aide d'un tapis.
    rapprochement = (_distance(x, y, objectif) - _distance(x_apres, y_apres, objectif)) / 2
    valeurs = (
        rapprochement,
        _alignement(orientation, position, objectif),
        float(action == ActionCarte.AVANCER),
        _normaliser(vitesse, 100),
        float(issue == ISSUE_BLOQUE),
        float(issue == ISSUE_CHUTE),
        0.0 if issue == ISSUE_CHUTE else _tapis_favorable(jeu, position, objectif),
        0.0 if issue == ISSUE_CHUTE else _obstacle_devant(jeu, position, orientation),
        _rotation_opposee(cartes_precedentes, action),
        _position_deja_visee(robot, action, etat_initial),
        _action_repetee(robot, action),
        float(action in ROTATIONS and _rotation_sans_avancer(robot)),
        *_perceptions_ennemis(jeu, robot, action, contexte["ennemis"], etat_initial,
                              (x_apres, y_apres, orientation), issue),
    )
    return [max(-1.0, min(1.0, float(valeur))) for valeur in valeurs]


def premier_robot_vise(jeu, x, y, orientation, robot, position):
    """
    Role : suit une ligne de tir et renvoie le premier robot rencontré, le robot évalué étant supposé en `position`.
    Entrees : `jeu` (partie), `x`, `y` (case du tireur), `orientation` (direction du tir),
              `robot` (robot évalué), `position` (case simulée du robot évalué)
    Sorties : Robot ou None (mur, bord ou aucun robot)
    Pré-requis : les coordonnées sont dans le plateau
    """
    while jeu.dans_plateau(x + orientation.value[0], y + orientation.value[1]):
        if not jeu.passage_possible(x, y, orientation):
            return None
        x += orientation.value[0]
        y += orientation.value[1]
        if (x, y) == position:
            return robot
        for autre in jeu.robots:
            if autre is not robot and not autre.est_detruit and (autre.x, autre.y) == (x, y):
                return autre
    return None


def tireurs_sur(jeu, robot, position, ennemis):
    """
    Role : compte les ennemis dont le premier robot visible serait le robot placé en `position`.
    Entrees : `jeu` (partie), `robot` (robot évalué), `position` (case simulée), `ennemis` (robots adverses actifs)
    Sorties : int
    Pré-requis : les ennemis sont sur le plateau
    """
    return sum(
        premier_robot_vise(jeu, ennemi.x, ennemi.y, ennemi.orientation, robot, position) is robot
        for ennemi in ennemis
        if (ennemi.x, ennemi.y) != position
    )


def vise_un_ennemi(jeu, robot, position, orientation):
    """
    Role : indique si le premier robot dans la ligne de tir du robot (placé en `position`) est un ennemi.
    Entrees : `jeu` (partie), `robot` (robot évalué), `position` (case simulée), `orientation` (orientation simulée)
    Sorties : bool
    Pré-requis : `position` est dans le plateau
    """
    cible = premier_robot_vise(jeu, position[0], position[1], orientation, robot, position)
    return cible is not None and cible is not robot and cible.couleur != robot.couleur


def _perceptions_ennemis(jeu, robot, action, ennemis, etat_initial, etat_final, issue):
    """
    Role : calcule les quatre perceptions liées aux autres robots (exposition, tir mortel, cible, poussée).
    Entrees : `jeu`, `robot`, `action`, `ennemis` (robots adverses actifs), `etat_initial` et `etat_final`
              (x, y, orientation avant et après l'action simulée), `issue` (issue de la simulation)
    Sorties : tuple de 4 floats, dans l'ordre de NOMS_CARACTERISTIQUES
    Pré-requis : la simulation a été faite sans tenir compte des robots
    """
    x, y, orientation_depart = etat_initial
    occupee = 0.0
    if action == ActionCarte.AVANCER:
        devant = (x + orientation_depart.value[0], y + orientation_depart.value[1])
        occupee = float(any(
            autre is not robot and not autre.est_detruit and (autre.x, autre.y) == devant
            for autre in jeu.robots
        ))
    if issue == ISSUE_CHUTE or not ennemis:
        return 0.0, 0.0, 0.0, occupee
    position, orientation = etat_final[:2], etat_final[2]
    tireurs = tireurs_sur(jeu, robot, position, ennemis)
    resistance = robot.pv + robot.bouclier
    return (
        tireurs / 2,
        float(tireurs > 0 and tireurs >= resistance),
        float(vise_un_ennemi(jeu, robot, position, orientation)),
        occupee,
    )


def _tapis_favorable(jeu, position, objectif):
    """
    Role : indique si le tapis sous le robot le pousse vers l'objectif (+1), à l'opposé (-1) ou de côté (0).
    Entrees : `jeu` (partie), `position` (case du robot après l'action), `objectif` (coordonnées)
    Sorties : float dans [-1, 1], 0 hors tapis
    Pré-requis : `position` est dans le plateau
    """
    case = jeu.cases[position[1]][position[0]]
    if not est_tapis(case.type_case):
        return 0.0
    return _alignement(case.direction_tapis(), position, objectif)


def _obstacle_devant(jeu, position, orientation):
    """
    Role : indique si la case devant le robot est inaccessible (bord, mur) ou dangereuse (trou).
    Entrees : `jeu` (partie), `position` (case du robot), `orientation` (orientation du robot)
    Sorties : float : 1.0 si obstacle, sinon 0.0
    Pré-requis : `position` est dans le plateau
    """
    x, y = position
    devant_x, devant_y = x + orientation.value[0], y + orientation.value[1]
    if not jeu.dans_plateau(devant_x, devant_y) or not jeu.passage_possible(x, y, orientation):
        return 1.0
    return float(jeu.cases[devant_y][devant_x].type_case == TypeCase.TROU)


def preparer_contexte(jeu, robot):
    """
    Role : rassemble les ennemis, les drapeaux et l'objectif du robot.
    Entrees : `jeu` (partie en cours), `robot` (robot évalué).
    Sorties : contexte de décision (`dict`).
    Pré-requis : `jeu` et `robot` doivent appartenir à la partie en cours.
    """
    ennemis = [
        autre for autre in jeu.robots
        if autre is not robot
        and autre.couleur != robot.couleur
        and not autre.est_detruit
    ]
    drapeaux = [
        (x, y) for drapeau, x, y in jeu.drapeaux
        if drapeau.couleur_origine != robot.couleur
        and drapeau.equipe_capture != robot.couleur
    ]
    objectif, objectif_drapeau = _objectif(robot, drapeaux, ennemis)
    return {
        "ennemis": ennemis,
        "drapeaux": drapeaux,
        "objectif": objectif,
        "objectif_drapeau": objectif_drapeau,
    }


def _objectif(robot, drapeaux, ennemis):
    """
    Role : choisit le drapeau adverse, puis l'ennemi le plus proche.
    Entrees : `robot` (robot évalué), `drapeaux` (positions des drapeaux disponibles), `ennemis` (robots adverses).
    Sorties : cible et indicateur de cible-drapeau (`tuple`).
    Pré-requis : `robot` doit fournir ses coordonnées.
    """
    if drapeaux:
        cible = min(drapeaux, key=lambda p: _distance(robot.x, robot.y, p))
        return cible, True
    if ennemis:
        positions = [(ennemi.x, ennemi.y) for ennemi in ennemis]
        return min(positions, key=lambda p: _distance(robot.x, robot.y, p)), False
    return (robot.x, robot.y), False


def _distance(x, y, position):
    """
    Role : additionne les écarts horizontaux et verticaux.
    Entrees : `x` (`int` ou `float`), `y` (`int` ou `float`), `position` (coordonnées de destination).
    Sorties : distance de Manhattan (`int` ou `float`).
    Pré-requis : `position` doit contenir deux coordonnées numériques.
    """
    return abs(position[0] - x) + abs(position[1] - y)


def _normaliser(valeur, maximum):
    """
    Role : applique une normalisation centrée puis borne le résultat.
    Entrees : `valeur` (valeur à normaliser), `maximum` (borne de référence).
    Sorties : valeur normalisée (`float`). Formule : valeur normalisée = 2 * valeur / maximum - 1.
    Pré-requis : `maximum` doit être positif ou nul.
    """
    if maximum == 0:
        return 0.0
    return max(-1.0, min(1.0, 2 * valeur / maximum - 1))


def _alignement(orientation, position, objectif):
    """
    Role : mesure le produit scalaire de la direction du robot et du vecteur vers l'objectif.
    Entrees : `orientation` (orientation du robot), `position` (position après l'action), `objectif` (coordonnées de la cible).
    Sorties : score d'alignement borné dans [-1, 1] (`float`).
    Pré-requis : `orientation.value` doit contenir deux composantes.
    """
    dx = objectif[0] - position[0]
    dy = objectif[1] - position[1]
    longueur = abs(dx) + abs(dy)
    if longueur == 0:
        return 1.0
    # u = direction du robot après l'action, v = direction de l'objectif.
    # alignement = u . v = (u_x * v_x + u_y * v_y) / ||v||_1.
    return max(-1.0, min(1.0, (
        orientation.value[0] * dx + orientation.value[1] * dy
    ) / longueur))




def _position_deja_visee(robot, action, etat_initial):
    """
    Role : compare la case d'avance aux positions récentes du robot.
    Entrees : `robot` (robot évalué), `action` (action à vérifier), `etat_initial` (x, y, orientation).
    Sorties : indicateur numérique (`float`).
    Pré-requis : `robot` doit fournir son historique de positions.
    """
    if action != ActionCarte.AVANCER:
        return 0.0
    x, y, orientation = etat_initial
    position = (x + orientation.value[0], y + orientation.value[1])
    return float(position in robot.positions_recentes)


def _action_repetee(robot, action):
    """
    Role : compare l'action aux deux dernières actions du robot.
    Entrees : `robot` (robot évalué), `action` (action à vérifier).
    Sorties : indicateur numérique (`float`).
    Pré-requis : `robot.actions_recentes` doit être un historique indexable.
    """
    return float(
        len(robot.actions_recentes) >= 2
        and robot.actions_recentes[-1] == action
        and robot.actions_recentes[-2] == action
    )


def _rotation_sans_avancer(robot):
    """
    Role : détecte une succession de rotations sans déplacement.
    Entrees : `robot` (robot évalué).
    Sorties : `True` si les deux actions sont des rotations, sinon `False`.
    Pré-requis : `robot.actions_recentes` doit être un historique indexable.
    """
    return len(robot.actions_recentes) >= 2 and all(
        ancienne in ROTATIONS for ancienne in robot.actions_recentes[-2:]
    )


def _rotation_opposee(cartes_precedentes, action):
    """
    Role : compare l'action à la dernière action jouée juste avant.
    Entrees : `cartes_precedentes` (actions déjà jouées), `action` (action à vérifier).
    Sorties : indicateur numérique (`float`).
    Pré-requis : `cartes_precedentes` doit être une séquence d'actions.
    """
    if not cartes_precedentes:
        return 0.0
    derniere = cartes_precedentes[-1]
    return float(
        (derniere == ActionCarte.TOURNER_DROITE
         and action == ActionCarte.TOURNER_GAUCHE)
        or (derniere == ActionCarte.TOURNER_GAUCHE
            and action == ActionCarte.TOURNER_DROITE)
    )
