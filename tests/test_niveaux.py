"""Tests des niveaux de test et de la simulation (qui doit suivre exactement le moteur de jeu)."""

import pytest

from ia.caracteristiques import NOMS_CARACTERISTIQUES, extraire_caracteristiques
from ia.controleur import ACTIONS
from ia.entrainement import BON, EntraineurPerceptron, executer_action, strategie_optimale
from ia.simulation import distance_actions, simuler_action
from regles.niveaux import NIVEAUX


@pytest.mark.parametrize("niveau", NIVEAUX, ids=lambda n: n.nom)
def test_chaque_depart_atteint_l_objectif_en_un_minimum_d_actions(niveau):
    entraineur = EntraineurPerceptron()
    for depart in niveau.departs:
        resultat = entraineur.jouer_episode(niveau, depart, apprendre=False, strategie=strategie_optimale)
        assert resultat["reussite"] == 1, depart
        assert resultat["actions_jouees"] == resultat["actions_minimum"], depart


@pytest.mark.parametrize("niveau", NIVEAUX, ids=lambda n: n.nom)
def test_le_plus_court_chemin_n_a_que_des_coups_etiquetes_bons(niveau):
    entraineur = EntraineurPerceptron()
    for depart in niveau.departs:
        journal = []
        entraineur.jouer_episode(niveau, depart, False, strategie_optimale, journal)
        assert all(coup["etiquette"] == BON for coup in journal), depart


@pytest.mark.parametrize("niveau", NIVEAUX, ids=lambda n: n.nom)
def test_la_simulation_suit_le_moteur_de_jeu(niveau):
    """Régression : la simulation faisait glisser le robot jusqu'au bout du tapis d'un seul coup."""
    for depart in niveau.departs:
        for action in ACTIONS:
            jeu, robot, _ = niveau.creer_jeu(depart)
            x, y, orientation, issue = simuler_action(jeu, *depart, action)
            executer_action(jeu, robot, action)
            assert robot.est_detruit == (issue == "chute"), (depart, action)
            if not robot.est_detruit:
                assert (robot.x, robot.y, robot.orientation) == (x, y, orientation), (depart, action)


def test_le_tapis_raccourcit_le_chemin():
    from dataclasses import replace
    niveau = next(n for n in NIVEAUX if n.nom == "3_tapis")
    sans_tapis = replace(niveau, tapis=())
    for depart in niveau.departs:
        avec = distance_actions(*niveau.creer_jeu(depart)[:2], niveau.objectif)
        sans = distance_actions(*sans_tapis.creer_jeu(depart)[:2], niveau.objectif)
        assert avec < sans, depart


def test_caracteristiques_bornees_et_completes():
    for niveau in NIVEAUX:
        jeu, robot, _ = niveau.creer_jeu(niveau.departs[0])
        for action in ACTIONS:
            valeurs = extraire_caracteristiques(jeu, robot, action)
            assert len(valeurs) == len(NOMS_CARACTERISTIQUES)
            assert all(-1.0 <= v <= 1.0 for v in valeurs)


def test_la_chute_est_percue():
    niveau = next(n for n in NIVEAUX if n.nom == "4_trous")
    jeu, robot, _ = niveau.creer_jeu(niveau.departs[1])   # (3, 4) face au trou (3, 3)
    valeurs = extraire_caracteristiques(jeu, robot, ACTIONS[0])
    assert valeurs[NOMS_CARACTERISTIQUES.index("chute")] == 1.0
