"""
Auteur : Perles Alexis
Date de dernière modification : 25/11/2026
Contenu : Rendu hors écran des niveaux de test avec le dessin pygame du jeu, pour le dashboard.

Le plateau est dessiné par les mêmes fonctions que la fenêtre de jeu (affichage.dessin),
sur une surface pygame qui n'est jamais affichée, puis converti en image :
- animer_episode : une animation GIF d'un épisode (un départ, une époque), coup par coup ;
- image_decisions : le plateau teinté selon la part des actions du plus court chemin par case.
"""

import io
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")   # aucune fenêtre n'est ouverte

import pygame  # noqa: E402
from PIL import Image  # noqa: E402

from affichage.dessin import (  # noqa: E402
    ACCENT, FOND, MARGE, PANNEAU_FOND, POLICE, ROUGE, SECOND, TAILLE_CASE, TEXTE,
    creer_images, dessiner_plateau,
)
from entites.direction import ActionCarte, Direction  # noqa: E402
from ia.simulation import ISSUE_CHUTE, simuler_action  # noqa: E402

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
DUREE_COUP, DUREE_DEPART, DUREE_FIN = 450, 1000, 2200   # millisecondes par image

_images = None


def _preparer():
    """
    Role : initialise les polices pygame et charge les images une seule fois.
    Entrees : aucune
    Sorties : dict : images du jeu
    Pré-requis : le dossier images/ est présent
    """
    global _images
    if _images is None:
        pygame.font.init()
        _images = creer_images()
    return _images


def _vers_pil(surface):
    """
    Role : convertit une surface pygame en image PIL.
    Entrees : surface (pygame.Surface)
    Sorties : PIL.Image
    Pré-requis : aucun
    """
    conversion = getattr(pygame.image, "tobytes", None) or pygame.image.tostring
    return Image.frombytes("RGB", surface.get_size(), conversion(surface, "RGB"))


def _centre(origine, x, y):
    """
    Role : coordonnées en pixels du centre d'une case.
    Entrees : origine (tuple) : coin du plateau ; x, y (int) : case
    Sorties : tuple[int, int]
    Pré-requis : aucun
    """
    return origine[0] + x * TAILLE_CASE + TAILLE_CASE // 2, origine[1] + y * TAILLE_CASE + TAILLE_CASE // 2


def _texte_coupe(texte, police, largeur):
    """
    Role : coupe un texte en lignes qui tiennent dans une largeur donnée.
    Entrees : texte (str), police (pygame.font.Font), largeur (int) en pixels
    Sorties : list[str]
    Pré-requis : aucun
    """
    lignes, ligne = [], ""
    for mot in texte.split():
        essai = f"{ligne} {mot}".strip()
        if police.size(essai)[0] <= largeur or not ligne:
            ligne = essai
        else:
            lignes.append(ligne)
            ligne = mot
    return lignes + ([ligne] if ligne else [])


def _surface(niveau):
    """
    Role : crée une surface vide à la taille du plateau du niveau et de son panneau.
    Entrees : niveau (Niveau)
    Sorties : tuple (surface, origine du plateau)
    Pré-requis : aucun
    """
    cote = niveau.taille * TAILLE_CASE
    surface = pygame.Surface((cote + MARGE * 3 + LARGEUR_PANNEAU, cote + MARGE * 2))
    return surface, (MARGE, MARGE)


def _dessiner_panneau(surface, niveau, lignes):
    """
    Role : dessine le panneau d'informations à droite du plateau, dans le style du jeu.
    Entrees : surface (pygame.Surface), niveau (Niveau), lignes (list de (titre, texte, couleur))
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
        surface.blit(section.render(nom.upper(), True, ACCENT), (x + 18, y))
        y += 20
        for ligne in _texte_coupe(texte, petite, LARGEUR_PANNEAU - 36):
            surface.blit(petite.render(ligne, True, couleur), (x + 18, y))
            y += 20
        y += 10


def _etats(niveau, coups):
    """
    Role : reconstitue les états successifs du robot à partir des coups d'un épisode.
    Entrees : niveau (Niveau), coups (list de dict : x, y, orientation, action, x_apres, y_apres), dans l'ordre
    Sorties : list de tuples (x, y, orientation, détruit), un état de plus que de coups
    Pré-requis : coups n'est pas vide
    """
    jeu, _, _ = niveau.creer_jeu((coups[0]["x"], coups[0]["y"], Direction[coups[0]["orientation"]]))
    etats = [(c["x"], c["y"], Direction[c["orientation"]], False) for c in coups]
    dernier = etats[-1]
    # L'orientation finale n'est pas enregistrée : on la retrouve en simulant le dernier coup.
    _, _, orientation, issue = simuler_action(jeu, dernier[0], dernier[1], dernier[2],
                                              ActionCarte[coups[-1]["action"]])
    etats.append((coups[-1]["x_apres"], coups[-1]["y_apres"], orientation, issue == ISSUE_CHUTE))
    return etats


def animer_episode(niveau, coups, issue, numero_epoque, nombre_epoques, numero_depart):
    """
    Role : anime un épisode d'évaluation : le robot joue ses coups un par un sur le plateau du niveau.
    Entrees : niveau (Niveau) ; coups (list de dict, une ligne de trajectoires.csv par coup, dans l'ordre) ;
              issue (str) : objectif, chute ou temps_depasse ; numero_epoque, nombre_epoques (int) : époque
              d'entraînement sur ce niveau ; numero_depart (int) : départ affiché dans le robot
    Sorties : bytes : animation GIF qui boucle
    Pré-requis : coups n'est pas vide
    """
    images = _preparer()
    jeu, robot, murs = niveau.creer_jeu((coups[0]["x"], coups[0]["y"], Direction[coups[0]["orientation"]]))
    robot.nom = f"Robot {numero_depart}"
    etats = _etats(niveau, coups)
    resultat, couleur_resultat = ISSUES.get(issue, (issue, TEXTE))
    images_gif, durees = [], []
    for rang, (x, y, orientation, detruit) in enumerate(etats):
        surface, origine = _surface(niveau)
        surface.fill(FOND)
        robot.x, robot.y, robot.orientation, robot.est_detruit = x, y, orientation, detruit
        dessiner_plateau(surface, jeu, murs, images, origine)
        # Trace du chemin parcouru jusqu'ici.
        points = [_centre(origine, e[0], e[1]) for e in etats[:rang + 1]]
        if len(points) > 1:
            trace = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
            pygame.draw.lines(trace, (*ACCENT, 170), False, points, 5)
            surface.blit(trace, (0, 0))
        if detruit:
            cx, cy = _centre(origine, x, y)
            pygame.draw.line(surface, ROUGE, (cx - 16, cy - 16), (cx + 16, cy + 16), 6)
            pygame.draw.line(surface, ROUGE, (cx - 16, cy + 16), (cx + 16, cy - 16), 6)
        fin = rang == len(etats) - 1
        lignes = [
            ("Niveau", niveau.description, TEXTE),
            ("Époque", f"{numero_epoque} / {nombre_epoques} sur ce niveau", TEXTE),
            ("Départ", f"n° {numero_depart} : ({etats[0][0]}, {etats[0][1]}), {etats[0][2].name.lower()}", TEXTE),
            ("Coup", "départ" if rang == 0 else
             f"{rang} / {len(coups)} : {NOMS_ACTIONS.get(coups[rang - 1]['action'], coups[rang - 1]['action'])}", TEXTE),
            ("Résultat", resultat if fin else "en cours…", couleur_resultat if fin else SECOND),
        ]
        _dessiner_panneau(surface, niveau, lignes)
        images_gif.append(_vers_pil(surface))
        durees.append(DUREE_FIN if fin else DUREE_DEPART if rang == 0 else DUREE_COUP)
    tampon = io.BytesIO()
    images_gif[0].save(tampon, format="GIF", save_all=True, append_images=images_gif[1:],
                       duration=durees, loop=0)
    return tampon.getvalue()


def image_decisions(niveau, parts, numero_epoque, nombre_epoques):
    """
    Role : dessine le plateau du niveau, chaque case teintée selon la part de ses 4 orientations où
           l'action choisie fait partie d'un plus court chemin (rouge = 0 %, vert = 100 %).
    Entrees : niveau (Niveau) ; parts (dict (x, y) -> float entre 0 et 1) ; numero_epoque, nombre_epoques (int)
    Sorties : bytes : image PNG
    Pré-requis : aucun
    """
    images = _preparer()
    jeu, robot, murs = niveau.creer_jeu(niveau.departs[0])
    robot.est_detruit = True   # on ne montre que le plateau
    surface, origine = _surface(niveau)
    surface.fill(FOND)
    dessiner_plateau(surface, jeu, murs, images, origine)
    voile = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
    police = pygame.font.SysFont(POLICE, 15, bold=True)
    for (x, y), part in parts.items():
        couleur = tuple(int(r + (v - r) * part) for r, v in zip(ROUGE, VERT))
        rectangle = pygame.Rect(origine[0] + x * TAILLE_CASE + 3, origine[1] + y * TAILLE_CASE + 3,
                                TAILLE_CASE - 6, TAILLE_CASE - 6)
        pygame.draw.rect(voile, (*couleur, 150), rectangle, border_radius=6)
    surface.blit(voile, (0, 0))
    for (x, y), part in parts.items():
        texte = police.render(f"{part:.0%}", True, TEXTE)
        surface.blit(texte, texte.get_rect(center=_centre(origine, x, y)))
    _dessiner_panneau(surface, niveau, [
        ("Niveau", niveau.description, TEXTE),
        ("Époque", f"{numero_epoque} / {nombre_epoques} sur ce niveau", TEXTE),
        ("Lecture", "part des 4 orientations où l'action choisie fait partie d'un plus court chemin : "
                    "vert = il sait quoi faire, rouge = il s'y trompe", TEXTE),
    ])
    tampon = io.BytesIO()
    _vers_pil(surface).save(tampon, format="PNG")
    return tampon.getvalue()
