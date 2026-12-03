"""
Auteur : Perles Alexis, Maelys Rameau
Date de dernière modification : 30/11/2026
Contenu : Lance une partie graphique (pygame, plein écran) où tous les robots sont joués par le perceptron
          chargé depuis un modèle. L'entraînement et les évaluations se font à part, sans affichage
          (voir le dossier scripts/).

Lancement depuis la racine du projet :
    python3 main.py
    python3 main.py --modele modeles/modele_humain.json
"""

import argparse
import sys

try:
    import pygame
    from affichage.dessin import AnimationPartie, creer_images, dessiner
except ImportError:
    pygame = None

from ia.controleur import ControleurRobot
from ia.perceptron import charger_perceptron
from regles.generation import creer_partie

CHEMIN_MODELE = "modeles/modele_oracle.json"
INTERVALLE_CARTES = 250  # millisecondes entre deux cartes jouées


def charger_controleur(chemin_modele):
    """
    Role : crée le contrôleur du perceptron à partir d'un modèle entraîné ; arrête le programme si le
           modèle est absent ou incompatible.
    Entrees : chemin_modele (str) : fichier JSON du perceptron
    Sorties : ControleurRobot : contrôleur prêt à jouer
    Pré-requis : aucun
    """
    try:
        return ControleurRobot(charger_perceptron(chemin_modele))
    except FileNotFoundError:
        sys.exit("Modèle introuvable : " + chemin_modele
                 + "\nEntraînez d'abord le perceptron : python3 scripts/apprentissage.py")
    except ValueError as erreur:
        sys.exit("Modèle incompatible (" + str(erreur) + "). Relancez : python3 scripts/apprentissage.py")


def jouer_une_carte(jeu, controleur):
    """
    Role : prépare un nouveau tour si toutes les cartes ont été jouées, puis joue la carte suivante.
    Entrees : jeu (Jeu) ; controleur (ControleurRobot)
    Sorties : aucune
    Pré-requis : aucun
    """
    if len(jeu.cartes_du_tour) == 0:
        controleur.preparer_tour(jeu)
    jeu.jouer_carte_actuelle()


def lancer_partie_perceptron(chemin_modele):
    """
    Role : ouvre la fenêtre pygame et fait jouer le perceptron jusqu'à ce que la fenêtre soit fermée (Échap).
    Entrees : chemin_modele (str) : fichier JSON du modèle à charger
    Sorties : aucune
    Pré-requis : pygame est installé et le dossier images/ est présent
    """
    if pygame is None:
        sys.exit("pygame n'est pas installé : pip install pygame")

    controleur = charger_controleur(chemin_modele)
    pygame.init()
    fenetre = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    pygame.display.set_caption("RoboRally - Plateau")
    jeu = creer_partie()
    images = creer_images()
    horloge = pygame.time.Clock()
    jeu.controleur = controleur
    # Le moteur appelle ces deux fonctions pour animer chaque pas et chaque tir.
    animation = AnimationPartie(fenetre, jeu, images, horloge)
    jeu.fonction_animation = animation.animer
    jeu.fonction_tir = animation.animer_tir

    en_cours = True
    temps_depuis_carte = 0
    while en_cours:
        for evenement in pygame.event.get():
            if evenement.type == pygame.QUIT:
                en_cours = False
            elif evenement.type == pygame.KEYDOWN and evenement.key == pygame.K_ESCAPE:
                en_cours = False
        temps_depuis_carte = temps_depuis_carte + horloge.get_time()
        if temps_depuis_carte >= INTERVALLE_CARTES and jeu.equipe_gagnante is None:
            jouer_une_carte(jeu, controleur)
            temps_depuis_carte = 0
        dessiner(fenetre, jeu, images)
        pygame.display.flip()
        horloge.tick(60)
    pygame.quit()


def analyser_arguments():
    """
    Role : lit le chemin du modèle à charger.
    Entrees : aucune
    Sorties : argparse.Namespace : options lues
    Pré-requis : aucun
    """
    analyseur = argparse.ArgumentParser(description="RoboRally joué par le perceptron")
    analyseur.add_argument("--modele", default=CHEMIN_MODELE, help="fichier JSON du perceptron entraîné")
    return analyseur.parse_args()


if __name__ == "__main__":
    lancer_partie_perceptron(analyser_arguments().modele)
