"""Tests du perceptron classique (règle de Rosenblatt) et de sa sauvegarde."""

import pytest

from ia.perceptron import Perceptron, charger_perceptron, sauvegarder_perceptron


def test_activation_et_seuil():
    perceptron = Perceptron([1.0, -2.0], biais=0.5)
    assert perceptron.calculer([2.0, 1.0]) == pytest.approx(0.5)
    assert perceptron.predire([2.0, 1.0]) == 1
    assert perceptron.predire([0.0, 1.0]) == -1


def test_pas_de_correction_quand_la_prediction_est_juste():
    perceptron = Perceptron([1.0, 0.0])
    assert perceptron.mettre_a_jour([1.0, 0.0], 1) is False
    assert perceptron.poids == [1.0, 0.0] and perceptron.biais == 0.0


def test_correction_de_rosenblatt_sur_erreur():
    perceptron = Perceptron([0.0, 0.0], taux_apprentissage=0.5)
    # activation 0 -> prédiction +1, mais l'étiquette vaut -1 : w <- w + eta * t * x
    assert perceptron.mettre_a_jour([1.0, -2.0], -1) is True
    assert perceptron.poids == pytest.approx([-0.5, 1.0])
    assert perceptron.biais == pytest.approx(-0.5)
    assert perceptron.statistiques == {"exemples": 1, "erreurs": 1}


def test_convergence_sur_des_donnees_separables():
    exemples = [([1.0, 1.0], 1), ([1.0, 0.5], 1), ([-1.0, -1.0], -1), ([-0.5, -1.0], -1)]
    perceptron = Perceptron([0.0, 0.0])
    for _ in range(20):
        erreurs = sum(perceptron.mettre_a_jour(x, t) for x, t in exemples)
    assert erreurs == 0
    assert all(perceptron.predire(x) == t for x, t in exemples)


def test_la_decision_utilise_la_moyenne_des_poids():
    perceptron = Perceptron([0.0])
    perceptron.mettre_a_jour([1.0], -1)   # poids courant -0.1
    perceptron.mettre_a_jour([1.0], -1)   # pas d'erreur, poids courant -0.1
    poids, biais = perceptron.poids_decision()
    assert poids == pytest.approx([-0.1]) and biais == pytest.approx(-0.1)


def test_sauvegarde_puis_chargement(tmp_path):
    perceptron = Perceptron([0.0, 0.0])
    perceptron.mettre_a_jour([1.0, 1.0], -1)
    chemin = tmp_path / "modele.json"
    sauvegarder_perceptron(perceptron, chemin, {"niveau": "test"})
    recharge = charger_perceptron(chemin)
    assert (recharge.poids, recharge.biais) == perceptron.poids_decision()
    assert recharge.statistiques["niveau"] == "test"


def test_etiquette_invalide_refusee():
    with pytest.raises(ValueError):
        Perceptron([0.0]).mettre_a_jour([1.0], 0)


def test_classement_pas_de_correction_si_la_meilleure_main_est_en_tete():
    perceptron = Perceptron([1.0, 0.0])
    # scores w . Phi : 2 puis 1 -> la main 0 est en tête et c'est une bonne main
    assert perceptron.mettre_a_jour_classement([[2.0, 0.0], [1.0, 5.0]], {0}) is False
    assert perceptron.poids == [1.0, 0.0]


def test_classement_correction_vers_la_meilleure_main():
    perceptron = Perceptron([1.0, 0.0], biais=0.3, taux_apprentissage=0.5)
    # la main 0 est préférée (score 2 > 1) mais seule la main 1 est bonne :
    # w <- w + eta * (Phi_1 - Phi_0) = [1, 0] + 0.5 * ([1, 5] - [2, 0]) = [0.5, 2.5]
    assert perceptron.mettre_a_jour_classement([[2.0, 0.0], [1.0, 5.0]], {1}) is True
    assert perceptron.poids == pytest.approx([0.5, 2.5])
    assert perceptron.biais == 0.3          # le biais s'annule dans la comparaison


def test_classement_converge_sur_un_ordre_realisable():
    # La bonne main est toujours celle dont la 1re caractéristique est la plus grande.
    exemples = [
        ([[1.0, 0.0], [0.0, 1.0], [-1.0, 1.0]], {0}),
        ([[0.0, 2.0], [2.0, -1.0]], {1}),
        ([[0.5, 0.5], [-0.5, 3.0], [1.5, -2.0]], {2}),
    ]
    perceptron = Perceptron([0.0, 0.0])
    for _ in range(20):
        for candidats, correctes in exemples:
            perceptron.mettre_a_jour_classement(candidats, correctes)
    assert all(
        perceptron.mettre_a_jour_classement(candidats, correctes) is False
        for candidats, correctes in exemples
    )
