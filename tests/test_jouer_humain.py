"""Interface pygame du mode humain, testée sans écran (pilote vidéo factice)."""

import os
import random

import pytest

pygame = pytest.importorskip("pygame")


@pytest.fixture
def interface(tmp_path):
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    os.environ["SDL_AUDIODRIVER"] = "dummy"
    from affichage.dessin import HAUTEUR, LARGEUR
    from jouer_humain import InterfaceHumaine

    pygame.init()
    fenetre = pygame.display.set_mode((LARGEUR, HAUTEUR))
    ui = InterfaceHumaine(fenetre, 77, dossier=tmp_path)
    ui._afficher = lambda images_par_seconde=None, pause=0: ui.dessiner()   # pas d'attente en test
    yield ui
    pygame.quit()


def cliquer_trois_cartes(ui, hasard):
    ui.dessiner()
    for i in list(ui.partie.mains):
        for k in hasard.sample(range(5), 3):
            ui.cliquer(ui.zones_cartes[(i, k)].center)


def test_selection_et_tour(interface, tmp_path):
    ui = interface
    ui.dessiner()
    ui.cliquer(ui.zones_cartes[(0, 0)].center)
    ui.cliquer(ui.zones_cartes[(0, 0)].center)       # second clic : la carte est rendue
    assert ui.selection[0] == []
    ui.cliquer(ui.zone_bouton.center)                 # incomplet : rien n'est joué
    assert ui.partie.tours == []
    cliquer_trois_cartes(ui, random.Random(0))
    assert ui.pret()
    ui.cliquer(ui.zone_bouton.center)
    assert len(ui.partie.tours) == 1
    assert len(list(tmp_path.glob("partie_*.json"))) == 1


def test_partie_complete_rejouable(interface, tmp_path):
    from ia.parties_humaines import charger_parties, rejouer

    ui, hasard = interface, random.Random(3)
    while not ui.partie.terminee:
        cliquer_trois_cartes(ui, hasard)
        ui.jouer_tour()
    ui.dessiner()                                     # écran de fin sans erreur
    (_, enregistrement), = charger_parties(tmp_path)
    rejouee = list(rejouer(enregistrement))[-1]["partie"]
    assert [(r.x, r.y, r.pv) for r in rejouee.jeu.robots] == [(r.x, r.y, r.pv) for r in ui.partie.jeu.robots]
