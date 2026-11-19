"""
Auteur : Perles Alexis
Date de dernière modification : 18/11/2026
Contenu : Lance une partie graphique (pygame) où les robots sont joués par le perceptron chargé depuis un modèle.

L'entraînement et les tests se font à part, sans affichage :
    python3 scripts/tests_apprentissage.py
"""

from __future__ import annotations

import argparse
import sys

try:
    import pygame
except ImportError:
    pygame = None

from entites.direction import Direction
from entites.drapeau import Drapeau
from entites.robot import Robot
from regles.jeu import Jeu
from regles.generation import TAILLE_PLATEAU, creer_plateau
from ia import ControleurRobot
from ia.perceptron import charger_perceptron

CHEMIN_MODELE = "modeles/modele_perceptron.json"


def creer_jeu(graine=None):
    """
    Role : assemble tous les objets nécessaires au lancement du jeu.
    Entrees : graine (int ou None) : graine du tirage des cartes.
    Sorties : partie et murs du plateau (`tuple[Jeu, dict]`).
    Pré-requis : les constantes et classes importées doivent être disponibles.
    """
    cases, murs = creer_plateau()
    robots = [
        Robot("Robot Bleu 1", 0, 0, Direction.EST, "bleu"),
        Robot("Robot Bleu 2", 1, 0, Direction.EST, "bleu"),
        Robot("Robot Rouge 1", 10, 11, Direction.OUEST, "rouge"),
        Robot("Robot Rouge 2", 11, 11, Direction.OUEST, "rouge"),
    ]
    jeu = Jeu(robots, TAILLE_PLATEAU, TAILLE_PLATEAU, cases, graine)
    jeu.drapeaux = [
        (Drapeau("bleu"), 3, 1),
        (Drapeau("bleu"), 4, 4),
        (Drapeau("rouge"), 8, 10),
        (Drapeau("rouge"), 10, 9),
    ]
    return jeu, murs


def charger_ia(chemin_modele):
    """
    Role : crée le contrôleur à partir du modèle entraîné.
    Entrees : chemin_modele (str) : fichier JSON du perceptron.
    Sorties : ControleurRobot
    Pré-requis : le modèle a été produit par scripts/tests_apprentissage.py
    """
    try:
        return ControleurRobot(charger_perceptron(chemin_modele))
    except FileNotFoundError:
        sys.exit(
            f"Modèle introuvable : {chemin_modele}\n"
            "Entraînez d'abord le perceptron : python3 scripts/tests_apprentissage.py"
        )
    except ValueError as erreur:
        sys.exit(f"Modèle incompatible ({erreur}). Relancez : python3 scripts/tests_apprentissage.py")


def jouer_un_cycle_ia(jeu, ia):
    """
    Role : prépare un tour si nécessaire puis joue la carte courante.
    Entrees : `jeu` (`Jeu`), `ia` (`ControleurRobot`).
    Sorties : rien (`None`).
    Pré-requis : `jeu` doit être un objet `Jeu` et `ia` un objet `ControleurRobot`.
    """
    if not jeu.cartes_du_tour:
        ia.preparer_tour(jeu)
    actuelle = jeu.carte_actuelle()
    if actuelle is None:
        return
    robot, carte = actuelle
    jeu.jouer_carte_actuelle(ia.doit_jouer_carte(jeu, robot, carte))


def main(chemin_modele=CHEMIN_MODELE) -> None:
    """
    Role : initialise pygame, affiche le plateau et fait jouer le perceptron.
    Entrees : chemin_modele (`str`) : fichier JSON du modèle à charger.
    Sorties : rien (`None`).
    Pré-requis : pygame doit être installé et les images du projet accessibles.
    """
    if pygame is None:
        sys.exit("pygame n'est pas installé : pip install pygame")
    from affichage.dessin import afficher_tir, creer_images, dessiner

    ia = charger_ia(chemin_modele)
    pygame.init()
    fenetre = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    pygame.display.set_caption("RoboRally - Plateau")
    jeu, murs = creer_jeu()
    images = creer_images()
    jeu.controleur = ia
    horloge = pygame.time.Clock()

    def afficher_animation():
        dessiner(fenetre, jeu, murs, images)
        pygame.display.flip()
        horloge.tick(12)

    jeu.animation_callback = afficher_animation
    jeu.tir_callback = lambda tireur, cible: afficher_tir(
        fenetre, jeu, murs, images, horloge, tireur, cible
    )
    en_cours = True
    temps_depuis_cycle = 0
    intervalle_ia = 250

    while en_cours:
        for evenement in pygame.event.get():
            if evenement.type == pygame.QUIT:
                en_cours = False
            elif evenement.type == pygame.KEYDOWN and evenement.key == pygame.K_ESCAPE:
                en_cours = False

        temps_depuis_cycle += horloge.get_time()
        if temps_depuis_cycle >= intervalle_ia and jeu.equipe_gagnante is None:
            jouer_un_cycle_ia(jeu, ia)
            temps_depuis_cycle = 0

        dessiner(fenetre, jeu, murs, images)
        pygame.display.flip()
        horloge.tick(60)
    pygame.quit()


def analyser_arguments():
    """
    Role : lit le chemin du modèle à charger.
    Entrees : aucun.
    Sorties : arguments analysés (`argparse.Namespace`).
    Pré-requis : aucun.
    """
    analyseur = argparse.ArgumentParser(description="RoboRally joué par le perceptron")
    analyseur.add_argument(
        "--modele", default=CHEMIN_MODELE, help="fichier JSON du perceptron entraîné"
    )
    return analyseur.parse_args()


if __name__ == "__main__":
    main(analyser_arguments().modele)
