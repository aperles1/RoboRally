"""
Auteur : Perles Alexis, Maelys Rameau
Date de dernière modification : 30/11/2026
Contenu : Affichage pygame du plateau, des robots, du panneau d'informations et des tirs.
          Le dessin est séparé des règles : aucune décision de jeu n'est prise ici.
"""

import os
from dataclasses import dataclass

import pygame

from entites.direction import ActionCarte, Direction
from entites.type_case import TypeCase
from regles.generation import TAILLE_PLATEAU

TAILLE_CASE = 60
MARGE = 24
PANNEAU = 360
LARGEUR = TAILLE_PLATEAU * TAILLE_CASE + MARGE * 3 + PANNEAU
HAUTEUR = TAILLE_PLATEAU * TAILLE_CASE + MARGE * 2
FOND = (19, 24, 31)
PANNEAU_FOND = (35, 44, 56)
TEXTE = (235, 240, 245)
SECOND = (155, 170, 185)
ACCENT = (244, 180, 66)
POLICE = "DejaVu Sans"
BLEU = (64, 140, 235)
ROUGE = (224, 78, 78)
DOSSIER_IMAGES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "images")

FICHIERS_IMAGES = {
    "trou": "trou.png",
    "bonus": "bonus.png",
    "rotation": "rotation.png",
    "drapeau_bleu": "drapeau bleu.png",
    "drapeau_rouge": "drapeau rouge.png",
    "reparation": "reparation.png",
    "vide": "vide.png",
    "tapis_haut": "tapis haut.png",
    "tapis_droite": "tapis droite.png",
    "tapis_bas": "tapis bas.png",
    "tapis_gauche": "tapis gauche.png",
    "mur": "mur.png",
}
IMAGE_PAR_TYPE = {
    TypeCase.TROU: "trou",
    TypeCase.BONUS: "bonus",
    TypeCase.REPARATION: "reparation",
    TypeCase.TAPIS_NORD: "tapis_haut",
    TypeCase.TAPIS_EST: "tapis_droite",
    TypeCase.TAPIS_SUD: "tapis_bas",
    TypeCase.TAPIS_OUEST: "tapis_gauche",
}
# Couleurs de secours quand une image manque.
COULEURS_CASES = {
    TypeCase.VIDE: (76, 88, 101),
    TypeCase.TAPIS_NORD: (53, 112, 124), TypeCase.TAPIS_EST: (53, 112, 124),
    TypeCase.TAPIS_SUD: (53, 112, 124), TypeCase.TAPIS_OUEST: (53, 112, 124),
    TypeCase.BONUS: (101, 91, 49), TypeCase.REPARATION: (75, 86, 77),
}
LETTRES_ACTIONS = {
    ActionCarte.AVANCER: "A",
    ActionCarte.TOURNER_DROITE: "D",
    ActionCarte.TOURNER_GAUCHE: "G",
}


def couleur_equipe(equipe):
    """
    Role : donne la couleur d'affichage d'une équipe.
    Entrees : equipe (str) : "bleu" ou "rouge"
    Sorties : tuple : couleur (rouge, vert, bleu)
    Pré-requis : aucun
    """
    if equipe == "bleu":
        return BLEU
    return ROUGE


def origine_affichage(fenetre):
    """
    Role : calcule le coin haut gauche de la zone de jeu pour la centrer dans la fenêtre.
    Entrees : fenetre (pygame.Surface)
    Sorties : tuple : coordonnées (x, y) en pixels
    Pré-requis : aucun
    """
    largeur, hauteur = fenetre.get_size()
    return max(0, (largeur - LARGEUR) // 2), max(0, (hauteur - HAUTEUR) // 2)


def centre_case(origine, x, y):
    """
    Role : donne les coordonnées en pixels du centre d'une case.
    Entrees : origine (tuple) : coin haut gauche du plateau en pixels ; x, y (int) : case
    Sorties : tuple : coordonnées (x, y) en pixels
    Pré-requis : aucun
    """
    return origine[0] + x * TAILLE_CASE + TAILLE_CASE // 2, origine[1] + y * TAILLE_CASE + TAILLE_CASE // 2


def creer_images():
    """
    Role : charge les images présentes dans le dossier images/ et les met à la taille d'une case.
    Entrees : aucune
    Sorties : dict : images pygame, clé = nom logique (une image absente est remplacée par un dessin)
    Pré-requis : pygame est initialisé
    """
    images = {}
    for nom in FICHIERS_IMAGES:
        chemin = os.path.join(DOSSIER_IMAGES, FICHIERS_IMAGES[nom])
        if os.path.exists(chemin):
            image = pygame.image.load(chemin)
            images[nom] = pygame.transform.scale(image, (TAILLE_CASE, TAILLE_CASE))
    return images


def decouper_texte(texte, police, largeur):
    """
    Role : coupe un texte en lignes qui tiennent dans une largeur donnée.
    Entrees : texte (str) ; police (pygame.font.Font) ; largeur (int) : largeur maximale en pixels
    Sorties : list : lignes de texte
    Pré-requis : aucun
    """
    lignes = []
    ligne = ""
    for mot in texte.split():
        if ligne != "" and police.size(ligne + " " + mot)[0] > largeur:
            lignes.append(ligne)
            ligne = mot
        else:
            ligne = (ligne + " " + mot).strip()
    if ligne != "":
        lignes.append(ligne)
    return lignes


def dessiner(fenetre, jeu, images, panneau=True, victoire=True):
    """
    Role : dessine tout l'écran de jeu : plateau, panneau d'informations et écran de victoire.
    Entrees : fenetre (pygame.Surface) ; jeu (Jeu) ; images (dict) ; panneau (bool) : faux pour laisser la
              place à un autre panneau (mode humain) ; victoire (bool) : faux pour dessiner soi-même la victoire
    Sorties : aucune
    Pré-requis : pygame est initialisé
    """
    fenetre.fill(FOND)
    decalage_x, decalage_y = origine_affichage(fenetre)
    dessiner_plateau(fenetre, jeu, images, (decalage_x + MARGE, decalage_y + MARGE))
    if panneau:
        dessiner_panneau(fenetre, jeu)
    if victoire and jeu.equipe_gagnante is not None:
        dessiner_victoire(fenetre, jeu.equipe_gagnante)


def dessiner_plateau(fenetre, jeu, images, origine):
    """
    Role : dessine les cases, les murs, les drapeaux et les robots actifs à partir d'un coin du plateau.
    Entrees : fenetre (pygame.Surface) ; jeu (Jeu) ; images (dict) ; origine (tuple) : coin haut gauche en pixels
    Sorties : aucune
    Pré-requis : pygame.font est initialisé
    """
    for y in range(len(jeu.cases)):
        for x in range(len(jeu.cases[y])):
            case = jeu.cases[y][x]
            rectangle = pygame.Rect(origine[0] + x * TAILLE_CASE, origine[1] + y * TAILLE_CASE,
                                    TAILLE_CASE, TAILLE_CASE)
            dessiner_case(fenetre, rectangle, case.type_case, images, case.rotation)
            dessiner_murs(fenetre, rectangle, case.murs, images)
    for drapeau, x, y in jeu.drapeaux:
        dessiner_drapeau(fenetre, origine[0] + x * TAILLE_CASE, origine[1] + y * TAILLE_CASE, drapeau.couleur, images)
    for robot in jeu.robots_actifs():
        dessiner_robot(fenetre, origine[0] + robot.x * TAILLE_CASE, origine[1] + robot.y * TAILLE_CASE, robot)


def dessiner_case(fenetre, rectangle, type_case, images, rotation):
    """
    Role : dessine le terrain d'une case avec son image, ou une forme de secours si l'image manque.
    Entrees : fenetre (pygame.Surface) ; rectangle (pygame.Rect) : place de la case ; type_case (TypeCase) ;
              images (dict) ; rotation (int ou None) : angle de l'image d'un tapis rotateur
    Sorties : aucune
    Pré-requis : aucun
    """
    image = images.get(IMAGE_PAR_TYPE.get(type_case, "vide"))
    if rotation is not None and images.get("rotation") is not None:
        image = pygame.transform.rotate(images["rotation"], rotation)
    if image is not None:
        fenetre.blit(image, rectangle.topleft)
    else:
        pygame.draw.rect(fenetre, COULEURS_CASES.get(type_case, (30, 32, 38)), rectangle)
    pygame.draw.rect(fenetre, (42, 49, 58), rectangle, 1)
    if image is not None:
        return
    centre_x, centre_y = rectangle.center
    if type_case == TypeCase.TROU:
        pygame.draw.circle(fenetre, (8, 10, 14), (centre_x, centre_y), 24)
        pygame.draw.circle(fenetre, (105, 112, 122), (centre_x, centre_y), 24, 3)
        pygame.draw.ellipse(fenetre, (1, 2, 4), (centre_x - 17, centre_y - 10, 34, 20))
    elif type_case == TypeCase.BONUS:
        for decalage in (-8, 8):
            pygame.draw.circle(fenetre, ACCENT, (centre_x + decalage, centre_y), 11, 3)
            pygame.draw.circle(fenetre, ACCENT, (centre_x + decalage, centre_y), 3)
    elif type_case == TypeCase.REPARATION:
        gris_clair = (215, 220, 225)
        pygame.draw.line(fenetre, gris_clair, (centre_x - 15, centre_y + 13), (centre_x + 12, centre_y - 13), 6)
        pygame.draw.line(fenetre, gris_clair, (centre_x + 7, centre_y - 17), (centre_x + 17, centre_y - 7), 5)


def dessiner_murs(fenetre, rectangle, directions, images):
    """
    Role : dessine les murs d'une case avec la texture de mur, ou un trait épais si l'image manque.
    Entrees : fenetre (pygame.Surface) ; rectangle (pygame.Rect) : place de la case ; directions (list) :
              côtés murés ; images (dict)
    Sorties : aucune
    Pré-requis : aucun
    """
    image = images.get("mur")
    for direction in directions:
        if image is not None:
            dessiner_mur_sur_bord(fenetre, rectangle, image, direction)
        else:
            if direction == Direction.NORD:
                debut, fin = rectangle.topleft, rectangle.topright
            elif direction == Direction.EST:
                debut, fin = rectangle.topright, rectangle.bottomright
            elif direction == Direction.SUD:
                debut, fin = rectangle.bottomleft, rectangle.bottomright
            else:
                debut, fin = rectangle.topleft, rectangle.bottomleft
            pygame.draw.line(fenetre, (25, 27, 31), debut, fin, 7)


def dessiner_mur_sur_bord(fenetre, rectangle, image, direction):
    """
    Role : dessine une bande de texture de mur le long d'un côté de la case.
    Entrees : fenetre (pygame.Surface) ; rectangle (pygame.Rect) ; image (pygame.Surface) : texture ;
              direction (Direction) : côté du mur
    Sorties : aucune
    Pré-requis : aucun
    """
    epaisseur = 11
    bande = pygame.transform.scale(image, (rectangle.width, epaisseur))
    if direction == Direction.NORD:
        bande = pygame.transform.rotate(bande, 0)
        position = (rectangle.left, rectangle.top)
    elif direction == Direction.EST:
        bande = pygame.transform.rotate(bande, -90)
        position = (rectangle.right - epaisseur, rectangle.top)
    elif direction == Direction.SUD:
        bande = pygame.transform.rotate(bande, 180)
        position = (rectangle.left, rectangle.bottom - epaisseur)
    else:
        bande = pygame.transform.rotate(bande, 90)
        position = (rectangle.left, rectangle.top)
    fenetre.blit(bande, position)


def dessiner_robot(fenetre, x, y, robot):
    """
    Role : représente un robot par un disque de la couleur de son équipe, une flèche pour son orientation
           et son numéro.
    Entrees : fenetre (pygame.Surface) ; x, y (int) : coin haut gauche de sa case en pixels ; robot (Robot)
    Sorties : aucune
    Pré-requis : pygame.font est initialisé
    """
    centre = (x + TAILLE_CASE // 2, y + TAILLE_CASE // 2)
    pygame.draw.circle(fenetre, couleur_equipe(robot.couleur), centre, 21)
    pygame.draw.circle(fenetre, TEXTE, centre, 21, 2)
    vecteur_x, vecteur_y = robot.orientation.value
    pointe = (centre[0] + vecteur_x * 25, centre[1] + vecteur_y * 25)
    pygame.draw.line(fenetre, (25, 28, 33), centre, pointe, 7)
    dessiner_fleche(fenetre, pointe, robot.orientation, 9, (25, 28, 33))
    # Le numéro du robot est le dernier mot de son nom ("Robot Bleu 2" -> "2").
    numero = robot.nom.split()[-1]
    pygame.draw.circle(fenetre, TEXTE, centre, 10)
    texte = pygame.font.SysFont(POLICE, 16, bold=True).render(numero, True, (25, 28, 33))
    fenetre.blit(texte, texte.get_rect(center=centre))


def dessiner_drapeau(fenetre, x, y, couleur, images):
    """
    Role : dessine un drapeau de la couleur de l'équipe qui le tient.
    Entrees : fenetre (pygame.Surface) ; x, y (int) : coin haut gauche de sa case en pixels ; couleur (str) ; images (dict)
    Sorties : aucune
    Pré-requis : aucun
    """
    image = images.get("drapeau_" + couleur)
    if image is not None:
        fenetre.blit(image, (x, y))
        return
    if couleur == "bleu" or couleur == "rouge":
        teinte = couleur_equipe(couleur)
    else:
        teinte = (220, 220, 220)
    pygame.draw.line(fenetre, (45, 45, 50), (x + 18, y + 50), (x + 18, y + 10), 4)
    pygame.draw.polygon(fenetre, teinte, ((x + 20, y + 10), (x + 50, y + 20), (x + 20, y + 30)))


def dessiner_panneau(fenetre, jeu):
    """
    Role : dessine le panneau de droite : robots, cartes et scores, drapeaux et état du tour.
    Entrees : fenetre (pygame.Surface) ; jeu (Jeu)
    Sorties : aucune
    Pré-requis : pygame.font est initialisé
    """
    decalage_x, decalage_y = origine_affichage(fenetre)
    x = decalage_x + MARGE * 2 + TAILLE_PLATEAU * TAILLE_CASE
    pygame.draw.rect(fenetre, PANNEAU_FOND, (x, decalage_y + MARGE, PANNEAU, HAUTEUR - 2 * MARGE), border_radius=12)
    titre = pygame.font.SysFont(POLICE, 38, bold=True)
    petite = pygame.font.SysFont(POLICE, 21)
    section = pygame.font.SysFont(POLICE, 26, bold=True)
    fenetre.blit(titre.render("ROBO RALLY", True, ACCENT), (x + 22, decalage_y + 35))
    fenetre.blit(petite.render("MODE PRESENTATION", True, SECOND), (x + 23, decalage_y + 70))
    y = decalage_y + 108
    fenetre.blit(section.render("ÉQUIPES", True, ACCENT), (x + 22, y))
    y = y + 31
    for robot in jeu.robots:
        pygame.draw.circle(fenetre, couleur_equipe(robot.couleur), (x + 30, y + 9), 7)
        if robot.est_detruit:
            etat = "DÉTRUIT"
        else:
            etat = "PV " + str(robot.pv)
            if robot.bouclier:
                etat = etat + "  BOUCLIER " + str(robot.bouclier)
            elif robot.bonus_degats:
                etat = etat + "  ATTAQUE +2"
        fenetre.blit(petite.render(robot.nom + "   " + etat, True, TEXTE), (x + 45, y))
        y = y + 27
    y = y + 12
    dessiner_cartes(fenetre, jeu, x, y, petite, section)
    y = y + 126
    fenetre.blit(section.render("DRAPEAUX", True, ACCENT), (x + 22, y))
    y = y + 32
    for drapeau, _, _ in jeu.drapeaux:
        pygame.draw.circle(fenetre, couleur_equipe(drapeau.couleur), (x + 30, y + 9), 7)
        fenetre.blit(petite.render("Drapeau " + drapeau.couleur, True, TEXTE), (x + 45, y))
        y = y + 27
    y = y + 12
    fenetre.blit(section.render("ÉTAT DU TOUR", True, ACCENT), (x + 22, y))
    restantes = str(len(jeu.cartes_du_tour)) + " cartes restantes"
    fenetre.blit(petite.render(restantes, True, TEXTE), (x + 25, y + 32))
    fenetre.blit(petite.render("IA active", True, SECOND), (x + 25, y + 58))


def dessiner_cartes(fenetre, jeu, x, y, petite, section):
    """
    Role : écrit, pour chaque robot actif, ses cartes et le score que leur donne le perceptron.
    Entrees : fenetre (pygame.Surface) ; jeu (Jeu) ; x, y (int) : position en pixels ;
              petite, section (pygame.font.Font) : polices du texte et du titre
    Sorties : aucune
    Pré-requis : pygame.font est initialisé
    """
    fenetre.blit(section.render("CARTES ET SCORES", True, ACCENT), (x + 22, y))
    y = y + 30
    if jeu.controleur is None:
        fenetre.blit(petite.render("En attente de l'IA...", True, SECOND), (x + 25, y))
        return
    for robot in jeu.robots_actifs():
        textes = []
        for carte, score in jeu.controleur.cartes_avec_scores(jeu, robot):
            textes.append(f"{LETTRES_ACTIONS[carte.action]} {carte.vitesse} ({score:.1f})")
        fenetre.blit(petite.render(robot.nom + ": " + "  ".join(textes), True, TEXTE), (x + 25, y))
        y = y + 24


def dessiner_victoire(fenetre, equipe):
    """
    Role : assombrit l'écran et annonce l'équipe gagnante.
    Entrees : fenetre (pygame.Surface) ; equipe (str) : équipe gagnante
    Sorties : aucune
    Pré-requis : pygame.font est initialisé
    """
    voile = pygame.Surface(fenetre.get_size(), pygame.SRCALPHA)
    voile.fill((7, 10, 15, 205))
    fenetre.blit(voile, (0, 0))
    titre = pygame.font.SysFont(POLICE, 72, bold=True).render("VICTOIRE", True, ACCENT)
    message = pygame.font.SysFont(POLICE, 42, bold=True).render(
        "EQUIPE " + equipe.upper(), True, couleur_equipe(equipe))
    sous_titre = pygame.font.SysFont(POLICE, 26).render(
        "Tous les drapeaux sont captures ou les adversaires sont elimines.", True, TEXTE)
    centre_x = fenetre.get_width() // 2
    centre_y = fenetre.get_height() // 2
    fenetre.blit(titre, titre.get_rect(center=(centre_x, centre_y - 55)))
    fenetre.blit(message, message.get_rect(center=(centre_x, centre_y + 10)))
    fenetre.blit(sous_titre, sous_titre.get_rect(center=(centre_x, centre_y + 55)))


def dessiner_tir(fenetre, tireur, cible):
    """
    Role : dessine un rayon lumineux entre le tireur et sa cible, et un cercle d'impact.
    Entrees : fenetre (pygame.Surface) ; tireur, cible (Robot)
    Sorties : aucune
    Pré-requis : le plateau vient d'être dessiné dans la fenêtre
    """
    decalage_x, decalage_y = origine_affichage(fenetre)
    origine = (decalage_x + MARGE, decalage_y + MARGE)
    depart = centre_case(origine, tireur.x, tireur.y)
    arrivee = centre_case(origine, cible.x, cible.y)
    pygame.draw.line(fenetre, (255, 245, 180), depart, arrivee, 10)
    pygame.draw.line(fenetre, (255, 255, 255), depart, arrivee, 4)
    pygame.draw.circle(fenetre, (255, 80, 50), arrivee, 25, 4)


def dessiner_fleche(fenetre, centre, direction, taille, couleur):
    """
    Role : dessine une flèche (un trait et une pointe triangulaire) dans une direction.
    Entrees : fenetre (pygame.Surface) ; centre (tuple) : point de départ de la pointe ; direction (Direction) ;
              taille (int) : longueur en pixels ; couleur (tuple)
    Sorties : aucune
    Pré-requis : aucun
    """
    vecteur_x, vecteur_y = direction.value
    # Demi-longueur de la flèche dans chaque axe (division entière, arrondie vers le bas).
    demi_x = (vecteur_x * taille) // 2
    demi_y = (vecteur_y * taille) // 2
    pointe = (centre[0] + vecteur_x * taille, centre[1] + vecteur_y * taille)
    queue = (centre[0] - demi_x, centre[1] - demi_y)
    pygame.draw.line(fenetre, couleur, queue, pointe, max(3, taille // 4))
    # Les deux coins de la pointe sont de part et d'autre de l'axe de la flèche (vecteur perpendiculaire).
    coin_1 = (pointe[0] - demi_x - demi_y, pointe[1] - demi_y + demi_x)
    coin_2 = (pointe[0] - demi_x + demi_y, pointe[1] - demi_y - demi_x)
    pygame.draw.polygon(fenetre, couleur, (pointe, coin_1, coin_2))


@dataclass
class AnimationPartie:
    """
    Role : relie le moteur à la fenêtre : le moteur appelle animer à chaque pas et animer_tir à chaque tir.
    Attributs : fenetre (pygame.Surface) ; jeu (Jeu) ; images (dict) ; horloge (pygame.time.Clock)
    """
    fenetre: object
    jeu: object
    images: dict
    horloge: object

    def animer(self):
        """
        Role : redessine l'écran pendant un déplacement (12 images par seconde).
        Entrees : aucune
        Sorties : aucune
        Pré-requis : aucun
        """
        dessiner(self.fenetre, self.jeu, self.images)
        pygame.display.flip()
        self.horloge.tick(12)

    def animer_tir(self, tireur, cible):
        """
        Role : redessine l'écran avec un tir entre deux robots.
        Entrees : tireur, cible (Robot)
        Sorties : aucune
        Pré-requis : aucun
        """
        dessiner(self.fenetre, self.jeu, self.images)
        dessiner_tir(self.fenetre, tireur, cible)
        pygame.display.flip()
        self.horloge.tick(8)
