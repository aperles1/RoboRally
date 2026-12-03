"""
Auteur : Perles Alexis
Date de dernière modification : 30/11/2026
Contenu : Rendu hors écran des niveaux de test avec le dessin pygame du jeu, pour le dashboard.

Le plateau est dessiné par les mêmes fonctions que la fenêtre de jeu (affichage.dessin), sur une surface
pygame qui n'est jamais affichée, puis converti en image :
- animer_episode : animation GIF d'un épisode (un départ, une époque), coup par coup ;
- image_departs : le plateau avec chaque départ, en vert s'il a atteint l'objectif, en rouge sinon.
"""

import io
import os

# Aucune fenêtre n'est ouverte : pygame dessine seulement en mémoire.
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame
from PIL import Image

from affichage.dessin import (
    ACCENT, FOND, MARGE, PANNEAU_FOND, POLICE, ROUGE, SECOND, TAILLE_CASE, TEXTE,
    centre_case, creer_images, decouper_texte, dessiner_fleche, dessiner_plateau,
)
from entites.direction import ActionCarte, Direction
from ia.simulation import ISSUE_CHUTE, simuler_action

LARGEUR_PANNEAU = 300
VERT = (70, 190, 120)
NOMS_ACTIONS = {
    "AVANCER": "Avancer",
    "TOURNER_DROITE": "Tourner à droite",
    "TOURNER_GAUCHE": "Tourner à gauche",
}
ISSUES = {
    "objectif": ("Objectif atteint", VERT),
    "chute": ("Chute dans un trou", ROUGE),
    "temps_depasse": ("Temps dépassé", SECOND),
}
ISSUES_COURTES = {"objectif": "réussi", "chute": "chute", "temps_depasse": "temps dépassé"}
DUREE_COUP = 450      # millisecondes d'affichage d'un coup
DUREE_DEPART = 1000   # millisecondes d'affichage du départ
DUREE_FIN = 2200      # millisecondes d'affichage de la position finale


def preparer_pygame():
    """
    Role : initialise les polices pygame et charge les images du jeu.
    Entrees : aucune
    Sorties : dict : images du jeu
    Pré-requis : le dossier images/ est présent
    """
    pygame.font.init()
    return creer_images()


def vers_image_pil(surface):
    """
    Role : convertit une surface pygame en image PIL (pour l'enregistrer en GIF ou en PNG).
    Entrees : surface (pygame.Surface)
    Sorties : PIL.Image.Image : image RGB
    Pré-requis : aucun
    """
    return Image.frombytes("RGB", surface.get_size(), pygame.image.tobytes(surface, "RGB"))


def creer_surface(niveau):
    """
    Role : crée une surface vide à la taille du plateau du niveau et de son panneau.
    Entrees : niveau (Niveau)
    Sorties : tuple : (surface, origine du plateau en pixels)
    Pré-requis : aucun
    """
    cote = niveau.taille * TAILLE_CASE
    surface = pygame.Surface((cote + MARGE * 3 + LARGEUR_PANNEAU, cote + MARGE * 2))
    surface.fill(FOND)
    return surface, (MARGE, MARGE)


def dessiner_panneau(surface, niveau, lignes):
    """
    Role : dessine le panneau d'informations à droite du plateau, dans le style du jeu.
    Entrees : surface (pygame.Surface) ; niveau (Niveau) ; lignes (list) : triplets (titre ou None, texte, couleur) ;
              un titre None ajoute le texte sous la section précédente
    Sorties : aucune
    Pré-requis : pygame.font est initialisé
    """
    x = MARGE * 2 + niveau.taille * TAILLE_CASE
    hauteur = surface.get_height() - 2 * MARGE
    pygame.draw.rect(surface, PANNEAU_FOND, (x, MARGE, LARGEUR_PANNEAU, hauteur), border_radius=12)
    titre = pygame.font.SysFont(POLICE, 28, bold=True)
    section = pygame.font.SysFont(POLICE, 15, bold=True)
    petite = pygame.font.SysFont(POLICE, 16)
    surface.blit(titre.render("ROBO RALLY", True, ACCENT), (x + 18, MARGE + 14))
    surface.blit(petite.render("NIVEAU DE TEST", True, SECOND), (x + 19, MARGE + 48))
    y = MARGE + 82
    for nom, texte, couleur in lignes:
        if nom is not None:
            if y > MARGE + 82:
                y = y + 10
            surface.blit(section.render(nom.upper(), True, ACCENT), (x + 18, y))
            y = y + 20
        for ligne in decouper_texte(texte, petite, LARGEUR_PANNEAU - 36):
            surface.blit(petite.render(ligne, True, couleur), (x + 18, y))
            y = y + 20


def etats_episode(niveau, coups):
    """
    Role : reconstitue les états successifs du robot à partir des coups d'un épisode.
    Entrees : niveau (Niveau) ; coups (list) : un dict par coup (x, y, orientation, action, x_apres, y_apres),
              dans l'ordre
    Sorties : list : états (x, y, orientation, détruit), un de plus que de coups
    Pré-requis : coups n'est pas vide
    """
    premier = coups[0]
    jeu, _ = niveau.creer_jeu((premier["x"], premier["y"], Direction[premier["orientation"]]))
    etats = []
    for coup in coups:
        etats.append((coup["x"], coup["y"], Direction[coup["orientation"]], False))
    # L'orientation finale n'est pas enregistrée : on la retrouve en simulant le dernier coup.
    dernier = etats[-1]
    _, _, orientation, issue = simuler_action(jeu, dernier[0], dernier[1], dernier[2],
                                              ActionCarte[coups[-1]["action"]])
    etats.append((coups[-1]["x_apres"], coups[-1]["y_apres"], orientation, issue == ISSUE_CHUTE))
    return etats


def animer_episode(niveau, coups, issue, numero_epoque, nombre_epoques, numero_depart):
    """
    Role : anime un épisode d'évaluation : le robot joue ses coups un par un sur le plateau du niveau.
    Entrees : niveau (Niveau) ; coups (list) : une ligne de trajectoires.csv par coup, dans l'ordre ;
              issue (str) : "objectif", "chute" ou "temps_depasse" ; numero_epoque, nombre_epoques (int) : époque
              d'entraînement sur ce niveau ; numero_depart (int) : numéro affiché dans le robot
    Sorties : bytes : animation GIF qui boucle
    Pré-requis : coups n'est pas vide
    """
    images = preparer_pygame()
    premier = coups[0]
    jeu, robot = niveau.creer_jeu((premier["x"], premier["y"], Direction[premier["orientation"]]))
    robot.nom = "Robot " + str(numero_depart)
    etats = etats_episode(niveau, coups)
    resultat, couleur_resultat = ISSUES.get(issue, (issue, TEXTE))
    images_gif = []
    durees = []
    for rang in range(len(etats)):
        x, y, orientation, detruit = etats[rang]
        surface, origine = creer_surface(niveau)
        robot.x = x
        robot.y = y
        robot.orientation = orientation
        robot.est_detruit = detruit
        dessiner_plateau(surface, jeu, images, origine)
        # Trace du chemin parcouru jusqu'ici, sur un calque transparent.
        points = []
        for etat in etats[:rang + 1]:
            points.append(centre_case(origine, etat[0], etat[1]))
        if len(points) > 1:
            trace = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
            pygame.draw.lines(trace, (ACCENT[0], ACCENT[1], ACCENT[2], 170), False, points, 5)
            surface.blit(trace, (0, 0))
        if detruit:
            centre_x, centre_y = centre_case(origine, x, y)
            pygame.draw.line(surface, ROUGE, (centre_x - 16, centre_y - 16), (centre_x + 16, centre_y + 16), 6)
            pygame.draw.line(surface, ROUGE, (centre_x - 16, centre_y + 16), (centre_x + 16, centre_y - 16), 6)
        fin = rang == len(etats) - 1
        depart = etats[0]
        if rang == 0:
            texte_coup = "départ"
        else:
            action = coups[rang - 1]["action"]
            texte_coup = str(rang) + " / " + str(len(coups)) + " : " + NOMS_ACTIONS.get(action, action)
        lignes = [
            ("Niveau", niveau.description, TEXTE),
            ("Époque", str(numero_epoque) + " / " + str(nombre_epoques) + " sur ce niveau", TEXTE),
            ("Départ", "n° " + str(numero_depart) + " : (" + str(depart[0]) + ", " + str(depart[1]) + "), "
             + depart[2].name.lower(), TEXTE),
            ("Coup", texte_coup, TEXTE),
        ]
        if fin:
            lignes.append(("Résultat", resultat, couleur_resultat))
        else:
            lignes.append(("Résultat", "en cours…", SECOND))
        dessiner_panneau(surface, niveau, lignes)
        images_gif.append(vers_image_pil(surface))
        if fin:
            durees.append(DUREE_FIN)
        elif rang == 0:
            durees.append(DUREE_DEPART)
        else:
            durees.append(DUREE_COUP)
    tampon = io.BytesIO()
    images_gif[0].save(tampon, format="GIF", save_all=True, append_images=images_gif[1:],
                       duration=durees, loop=0)
    return tampon.getvalue()


def dessiner_marque_depart(surface, centre, orientation, numero, couleur, rayon):
    """
    Role : dessine la marque d'un départ : un disque coloré, son numéro et une flèche pour l'orientation.
    Entrees : surface (pygame.Surface) ; centre (tuple) : centre en pixels ; orientation (Direction) ;
              numero (int) : numéro du départ ; couleur (tuple) : vert ou rouge ; rayon (int) : rayon en pixels
    Sorties : aucune
    Pré-requis : pygame.font est initialisé
    """
    encre = (25, 28, 33)
    pointe = (centre[0] + orientation.value[0] * (rayon + 6), centre[1] + orientation.value[1] * (rayon + 6))
    pygame.draw.line(surface, encre, centre, pointe, 5)
    dessiner_fleche(surface, pointe, orientation, 9, encre)
    pygame.draw.circle(surface, couleur, centre, rayon)
    pygame.draw.circle(surface, TEXTE, centre, rayon, 2)
    texte = pygame.font.SysFont(POLICE, 15, bold=True).render(str(numero), True, encre)
    surface.blit(texte, texte.get_rect(center=centre))


def image_departs(niveau, issues, numero_epoque, nombre_epoques):
    """
    Role : dessine le plateau du niveau avec chacun de ses départs, en vert si le robot parti de là a atteint
           l'objectif, en rouge sinon (chute ou temps dépassé) ; le panneau détaille l'issue de chaque départ.
    Entrees : niveau (Niveau) ; issues (list) : issue de chaque départ ("objectif", "chute" ou "temps_depasse"),
              dans l'ordre de niveau.departs ; numero_epoque, nombre_epoques (int) : époque sur ce niveau
    Sorties : bytes : image PNG
    Pré-requis : issues a autant d'éléments que niveau.departs
    """
    images = preparer_pygame()
    jeu, robot = niveau.creer_jeu(niveau.departs[0])
    robot.est_detruit = True   # on ne montre que le plateau : le robot est caché
    surface, origine = creer_surface(niveau)
    dessiner_plateau(surface, jeu, images, origine)

    reussis = 0
    lignes_departs = []
    for numero in range(1, len(niveau.departs) + 1):
        x, y, orientation = niveau.departs[numero - 1]
        issue = issues[numero - 1]
        texte_issue = ISSUES_COURTES.get(issue, issue)
        if issue == "objectif":
            reussis = reussis + 1
            couleur = VERT
        else:
            couleur = ROUGE
        # Plusieurs départs peuvent partager une case : on les place côte à côte.
        partages = []
        for autre in niveau.departs:
            if autre[0] == x and autre[1] == y:
                partages.append(autre)
        centre = centre_case(origine, x, y)
        rayon = 17
        if len(partages) > 1:
            rayon = 12
            rang_dans_case = partages.index(niveau.departs[numero - 1])
            ecart = TAILLE_CASE // (len(partages) + 1)
            centre = (origine[0] + x * TAILLE_CASE + ecart * (rang_dans_case + 1), centre[1])
        dessiner_marque_depart(surface, centre, orientation, numero, couleur, rayon)
        lignes_departs.append((None, "n° " + str(numero) + " (" + str(x) + ", " + str(y) + ", "
                               + orientation.name.lower() + ") : " + texte_issue, couleur))

    lignes = [
        ("Niveau", niveau.description, TEXTE),
        ("Époque", str(numero_epoque) + " / " + str(nombre_epoques) + " sur ce niveau", TEXTE),
        ("Départs réussis", str(reussis) + " sur " + str(len(niveau.departs)), TEXTE),
    ]
    for ligne in lignes_departs:
        lignes.append(ligne)
    dessiner_panneau(surface, niveau, lignes)
    tampon = io.BytesIO()
    vers_image_pil(surface).save(tampon, format="PNG")
    return tampon.getvalue()
