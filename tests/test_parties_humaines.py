"""Parties humaines : enregistrement, rejeu exact et comparaison avec le perceptron."""

import random

import pytest

from ia.controleur import ControleurRobot
from ia.parties_humaines import PartieHumaine, charger_parties, comparer_avec_perceptron, rejouer


def jouer_au_hasard(graine, tours=None):
    """Partie où le « joueur » choisit 3 cartes au hasard pour chaque robot."""
    choix = random.Random(graine)
    partie = PartieHumaine(graine)
    while not partie.terminee and (tours is None or len(partie.tours) < tours):
        partie.jouer_tour({i: choix.sample(range(5), 3) for i in partie.mains})
    return partie


def etat(partie):
    return [(r.x, r.y, r.orientation, r.pv, r.est_detruit) for r in partie.jeu.robots]


def test_rejeu_identique(tmp_path):
    partie = jouer_au_hasard(7)
    partie.sauvegarder(tmp_path)
    (_, enregistrement), = charger_parties(tmp_path)
    decisions = list(rejouer(enregistrement))
    assert len(decisions) == sum(len(t["mains"]) for t in enregistrement["tours"])
    # list() épuise le générateur : le dernier tour est donc aussi rejoué.
    rejouee = decisions[-1]["partie"]
    assert etat(rejouee) == etat(partie)
    assert rejouee.cartes_jouees == partie.cartes_jouees
    assert enregistrement["fin"]["terminee"]


def test_choix_invalide_refuse():
    partie = PartieHumaine(3)
    with pytest.raises(ValueError):
        partie.jouer_tour({i: [0, 1] for i in partie.mains})
    with pytest.raises(ValueError):
        partie.jouer_tour({i: [0, 0, 1] for i in partie.mains})


def test_enregistrement_modifie_detecte():
    enregistrement = jouer_au_hasard(11, tours=3).enregistrement()
    enregistrement["tours"][1]["mains"][0]["cartes"][0]["vitesse"] += 1
    with pytest.raises(ValueError):
        list(rejouer(enregistrement))


def test_comparaison_avec_le_perceptron():
    enregistrement = jouer_au_hasard(5, tours=4).enregistrement()
    lignes = comparer_avec_perceptron(enregistrement, ControleurRobot(), "partie.json", "zeros")
    assert len(lignes) == sum(len(t["mains"]) for t in enregistrement["tours"])
    for ligne in lignes:
        assert 1 <= ligne["rang_main_humaine"] <= 10
        assert 0 <= ligne["cartes_communes"] <= 3
        assert ligne["meme_main"] == (ligne["cartes_communes"] == 3)
        assert ligne["meme_main"] <= ligne["meme_sequence"]
        # Si le perceptron a choisi la même main, la main humaine est son premier choix.
        if ligne["meme_main"]:
            assert ligne["rang_main_humaine"] == 1
