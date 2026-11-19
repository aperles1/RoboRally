"""Tests de l'apprentissage par ses propres coups (sans exploration aléatoire)."""

import pytest

from ia.controleur import ControleurRobot
from ia.entrainement import EntraineurPerceptron
from regles.niveaux import NIVEAUX


def reussite(entraineur, niveau):
    return entraineur.evaluer_niveau(niveau)["taux_reussite"]


def test_aucune_exploration_aleatoire():
    controleur = ControleurRobot()
    assert not hasattr(controleur, "epsilon")


def test_le_perceptron_apprend_le_premier_niveau():
    entraineur = EntraineurPerceptron()
    niveau = NIVEAUX[0]
    assert reussite(entraineur, niveau) < 0.5          # poids nuls : il échoue
    for _ in range(8):
        entraineur.entrainer_epoque(niveau)
    assert reussite(entraineur, niveau) == 1.0


def test_l_entrainement_est_deterministe():
    poids = []
    for _ in range(2):
        entraineur = EntraineurPerceptron()
        for _ in range(3):
            entraineur.entrainer_epoque(NIVEAUX[1])
        poids.append(entraineur.perceptron.poids_decision())
    assert poids[0] == poids[1]


def test_un_episode_evalue_ne_modifie_pas_le_perceptron():
    entraineur = EntraineurPerceptron()
    entraineur.entrainer_epoque(NIVEAUX[0])
    avant = entraineur.perceptron.poids_decision()
    entraineur.evaluer_niveau(NIVEAUX[3])
    assert entraineur.perceptron.poids_decision() == avant


@pytest.mark.lent
def test_programme_complet_resout_tous_les_niveaux():
    entraineur = EntraineurPerceptron()
    for niveau in NIVEAUX:
        for _ in range(8):
            entraineur.entrainer_epoque(niveau)
    for _ in range(8):
        for niveau in NIVEAUX:
            entraineur.entrainer_epoque(niveau)
    assert all(reussite(entraineur, niveau) == 1.0 for niveau in NIVEAUX)


def test_le_modele_joue_une_partie_complete():
    from main import creer_jeu, jouer_un_cycle_ia
    entraineur = EntraineurPerceptron()
    for _ in range(3):
        entraineur.entrainer_epoque(NIVEAUX[0])
    jeu, _ = creer_jeu(graine=1)
    for _ in range(300):
        if jeu.equipe_gagnante is not None:
            break
        jouer_un_cycle_ia(jeu, entraineur.controleur)
    assert jeu.numero_tour > 1


@pytest.mark.parametrize("regle", ["main", "carte"])
def test_entrainement_sur_le_plateau_de_base(regle):
    from main import creer_jeu
    entraineur = EntraineurPerceptron()
    resultat = entraineur.jouer_partie(creer_jeu(1)[0], True, 150, regle)
    assert resultat["cartes_jouees"] > 0
    # un exemple = une carte (règle carte) ou une main de 3 cartes (règle main)
    assert entraineur.perceptron.statistiques["exemples"] == resultat["decisions"] > 0
    if regle == "main":
        assert resultat["decisions"] < resultat["cartes_jouees"]
    else:
        assert resultat["decisions"] == resultat["cartes_jouees"]
    assert entraineur.perceptron.poids_decision()[0] != [0.0] * len(entraineur.perceptron.poids)
    assert entraineur.controleur.observateur is None


def test_une_carte_mauvaise_seule_peut_appartenir_a_la_meilleure_main():
    """Tourner seul éloigne de l'objectif, mais « tourner puis avancer deux fois » l'atteint."""
    from entites.carte import Carte
    from entites.direction import ActionCarte, Direction
    from ia.entrainement import qualite_main
    from regles.niveaux import niveau_par_nom

    niveau = niveau_par_nom("1_objectif_seul")
    ox, oy = niveau.objectif
    # Le robot est à 2 cases au sud de l'objectif, mais regarde vers l'est.
    jeu, robot, _ = niveau.creer_jeu((ox, oy + 2, Direction.EST))
    tourner = Carte(ActionCarte.TOURNER_GAUCHE, 90)
    avancer = [Carte(ActionCarte.AVANCER, 80), Carte(ActionCarte.AVANCER, 70)]
    assert qualite_main(jeu, robot, [tourner, *avancer], (ox, oy)) == (0, 3)
    assert qualite_main(jeu, robot, avancer + [tourner], (ox, oy))[0] == 1


def test_qualite_main_une_chute_est_la_pire_issue():
    from entites.carte import Carte
    from entites.direction import ActionCarte, Direction
    from ia.entrainement import qualite_main
    from regles.niveaux import niveau_par_nom

    niveau = niveau_par_nom("4_trous")
    jeu, robot, _ = niveau.creer_jeu((3, 4, Direction.NORD))   # le trou (3, 3) est juste devant
    main = [Carte(ActionCarte.AVANCER, 80), Carte(ActionCarte.TOURNER_DROITE, 70),
            Carte(ActionCarte.TOURNER_DROITE, 60)]
    assert qualite_main(jeu, robot, main, niveau.objectif) == (2, 0)
