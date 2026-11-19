"""Perceptions des adversaires et prise en compte des tirs dans la qualité d'une main."""

from entites.carte import Carte
from entites.direction import ActionCarte, Direction
from entites.robot import Robot
from ia.caracteristiques import NOMS_CARACTERISTIQUES, extraire_caracteristiques
from ia.entrainement import qualite_main
from regles.niveaux import niveau_par_nom

AVANCER, DROITE = ActionCarte.AVANCER, ActionCarte.TOURNER_DROITE


def jeu_avec_ennemi(depart, ennemi):
    """Niveau vide avec le robot bleu en `depart` et un robot rouge en `ennemi` (x, y, orientation)."""
    jeu, robot, _ = niveau_par_nom("1_objectif_seul").creer_jeu(depart)
    adversaire = Robot("Rouge", *ennemi, "rouge")
    jeu.robots.append(adversaire)
    return jeu, robot, adversaire


def valeur(jeu, robot, action, nom):
    return extraire_caracteristiques(jeu, robot, action)[NOMS_CARACTERISTIQUES.index(nom)]


def test_seize_caracteristiques():
    assert len(NOMS_CARACTERISTIQUES) == 16


def test_avancer_dans_la_ligne_de_tir_d_un_ennemi():
    # L'ennemi en (6, 4) regarde vers l'ouest : la ligne y = 4 est sous son tir.
    jeu, robot, _ = jeu_avec_ennemi((2, 5, Direction.NORD), (6, 4, Direction.OUEST))
    assert valeur(jeu, robot, AVANCER, "expose_tir") == 0.5
    assert valeur(jeu, robot, DROITE, "expose_tir") == 0.0
    robot.pv = 1
    assert valeur(jeu, robot, AVANCER, "tir_mortel") == 1.0
    robot.pv = 3
    assert valeur(jeu, robot, AVANCER, "tir_mortel") == 0.0


def test_un_robot_intermediaire_protege_du_tir():
    jeu, robot, _ = jeu_avec_ennemi((2, 5, Direction.NORD), (6, 4, Direction.OUEST))
    jeu.robots.append(Robot("Bleu 2", 4, 4, Direction.NORD, "bleu"))
    assert valeur(jeu, robot, AVANCER, "expose_tir") == 0.0


def test_viser_un_ennemi_apres_une_rotation():
    # Robot en (2, 4) tourné vers le nord ; après « tourner à droite », il regarde l'ennemi à l'est.
    jeu, robot, _ = jeu_avec_ennemi((2, 4, Direction.NORD), (6, 4, Direction.NORD))
    assert valeur(jeu, robot, DROITE, "cible_en_ligne") == 1.0
    assert valeur(jeu, robot, AVANCER, "cible_en_ligne") == 0.0


def test_avancer_vers_une_case_occupee():
    jeu, robot, _ = jeu_avec_ennemi((2, 5, Direction.NORD), (2, 4, Direction.SUD))
    assert valeur(jeu, robot, AVANCER, "case_occupee") == 1.0
    assert valeur(jeu, robot, DROITE, "case_occupee") == 0.0


def test_sans_ennemi_les_perceptions_sont_nulles():
    jeu, robot, _ = niveau_par_nom("1_objectif_seul").creer_jeu((2, 5, Direction.NORD))
    valeurs = extraire_caracteristiques(jeu, robot, AVANCER)
    assert valeurs[-4:] == [0.0, 0.0, 0.0, 0.0]


def test_la_qualite_d_une_main_compte_les_tirs():
    # L'objectif (3, 1) est au nord ; la ligne y = 4 est sous le tir de l'ennemi.
    jeu, robot, _ = jeu_avec_ennemi((3, 5, Direction.NORD), (6, 4, Direction.OUEST))
    tout_droit = [Carte(AVANCER, 90), Carte(AVANCER, 80), Carte(AVANCER, 70)]
    # 3 avancées : traverse la ligne de tir (1 dégât) puis s'arrête en (3, 2), à 1 action de l'objectif.
    assert qualite_main(jeu, robot, tout_droit, (3, 1)) == (1, 1 + 2 * 1)
    robot.pv = 1
    assert qualite_main(jeu, robot, tout_droit, (3, 1)) == (2, 0)   # le tir le détruirait
