"""
Auteur : Perles Alexis
Date de dernière modification : 30/11/2026
Contenu : Tirs des robots : ligne de tir, dégâts et riposte des ennemis.
"""


def premier_robot_visible(jeu, tireur):
    """
    Role : suit la ligne de tir d'un robot jusqu'au premier robot rencontré (un mur arrête le tir).
    Entrees : jeu (Jeu) : partie ; tireur (Robot) : robot qui regarde devant lui
    Sorties : Robot ou None : premier robot visible, None si un mur ou le bord arrête la ligne
    Pré-requis : aucun
    """
    x = tireur.x
    y = tireur.y
    while jeu.passage_possible(x, y, tireur.orientation):
        x = x + tireur.orientation.value[0]
        y = y + tireur.orientation.value[1]
        robot = jeu.robot_en(x, y)
        if robot is not None:
            return robot
    return None


def tirer(jeu, tireur):
    """
    Role : le robot tire devant lui ; si le premier robot visible est un ennemi, il perd 1 point de vie
           (plus le bonus de dégâts du tireur, qui est alors consommé).
    Entrees : jeu (Jeu) : partie ; tireur (Robot) : robot qui tire
    Sorties : aucune
    Pré-requis : le tireur est actif
    """
    cible = premier_robot_visible(jeu, tireur)
    if cible is None or cible.couleur == tireur.couleur:
        return
    if jeu.fonction_tir is not None:
        jeu.fonction_tir(tireur, cible)
    cible.recevoir_degats(1 + tireur.bonus_degats)
    tireur.bonus_degats = 0


def faire_tirer_ennemis_sur(jeu, cible):
    """
    Role : chaque ennemi actif dont le premier robot visible est la cible lui tire dessus.
    Entrees : jeu (Jeu) : partie ; cible (Robot) : robot qui vient de bouger
    Sorties : aucune
    Pré-requis : la cible appartient à la partie
    """
    for tireur in jeu.robots:
        if tireur is cible or tireur.est_detruit or tireur.couleur == cible.couleur:
            continue
        if premier_robot_visible(jeu, tireur) is cible:
            tirer(jeu, tireur)
