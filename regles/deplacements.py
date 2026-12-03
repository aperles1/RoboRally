"""
Auteur : Perles Alexis
Date de dernière modification : 30/11/2026
Contenu : Déplacements des robots : avancer, pousser une file de robots et avancer sur les tapis roulants.
"""

from entites.direction import tourner_gauche
from entites.type_case import est_tapis
from regles.tir import faire_tirer_ennemis_sur


def avancer(jeu, robot, direction):
    """
    Role : fait avancer un robot d'une case en poussant les robots placés devant lui, puis applique
           l'effet de la case d'arrivée.
    Entrees : jeu (Jeu) : partie ; robot (Robot) : robot qui avance ; direction (Direction) : sens
    Sorties : bool : vrai si le robot a bougé
    Pré-requis : le robot appartient à la partie
    """
    if robot.est_detruit or not jeu.passage_possible(robot.x, robot.y, direction):
        return False
    devant = jeu.robot_en(robot.x + direction.value[0], robot.y + direction.value[1])
    if devant is not None and not pousser(jeu, devant, direction):
        return False
    # La case peut rester occupée (poussée impossible) : on vérifie à nouveau.
    if jeu.robot_en(robot.x + direction.value[0], robot.y + direction.value[1]) is not None:
        return False
    deplacer(jeu, robot, direction)
    jeu.appliquer_effet_case(robot)
    return True


def pousser(jeu, robot, direction):
    """
    Role : pousse d'une case une file de robots alignés, en commençant par le robot le plus loin.
           La poussée échoue (personne ne bouge) si un mur ou le bord bloque l'un d'eux.
    Entrees : jeu (Jeu) : partie ; robot (Robot) : premier robot poussé ; direction (Direction) : sens
    Sorties : bool : vrai si toute la file a bougé
    Pré-requis : robot est actif
    """
    # 1. On repère toute la file de robots, du premier poussé au dernier.
    file_de_robots = []
    courant = robot
    while courant is not None:
        if not jeu.passage_possible(courant.x, courant.y, direction):
            return False
        file_de_robots.append(courant)
        courant = jeu.robot_en(courant.x + direction.value[0], courant.y + direction.value[1])

    # 2. On les déplace en partant du dernier, pour toujours avancer vers une case libérée.
    for position in range(len(file_de_robots) - 1, -1, -1):
        pousse = file_de_robots[position]
        if jeu.robot_en(pousse.x + direction.value[0], pousse.y + direction.value[1]) is not None:
            return False
        deplacer(jeu, pousse, direction)
        jeu.appliquer_effet_case(pousse)
    return True


def deplacer(jeu, robot, direction):
    """
    Role : déplace un robot d'une case, met à jour son historique, anime le pas, puis laisse les
           ennemis qui le voient lui tirer dessus.
    Entrees : jeu (Jeu) : partie ; robot (Robot) : robot déplacé ; direction (Direction) : sens
    Sorties : aucune
    Pré-requis : la case d'arrivée est libre et accessible
    """
    robot.deplacer(direction)
    robot.positions_recentes.append((robot.x, robot.y))
    # On ne garde que les 6 dernières positions.
    del robot.positions_recentes[:-6]
    if jeu.fonction_animation is not None:
        jeu.fonction_animation()
    faire_tirer_ennemis_sur(jeu, robot)


def faire_avancer_les_tapis(jeu):
    """
    Role : en fin de manche, chaque robot posé sur un tapis avance d'une case dans le sens du tapis
           (un tapis rotateur le tourne d'abord d'un quart de tour vers la gauche).
    Entrees : jeu (Jeu) : partie
    Sorties : aucune
    Pré-requis : aucun
    """
    # On note d'abord qui est sur un tapis : un robot poussé sur un tapis pendant cette étape
    # ne doit pas avancer une seconde fois.
    sur_un_tapis = []
    for robot in jeu.robots_actifs():
        case = jeu.cases[robot.y][robot.x]
        if est_tapis(case.type_case):
            sur_un_tapis.append((robot, robot.x, robot.y, case.direction_tapis(), case.rotation))
    for robot, x, y, direction, rotation in sur_un_tapis:
        if robot.est_detruit or robot.x != x or robot.y != y:
            continue
        if rotation is not None:
            robot.orientation = tourner_gauche(robot.orientation)
        avancer(jeu, robot, direction)
