"""
Auteur : Perles Alexis
Date de dernière modification : 30/11/2026
Contenu : Fonctions communes aux scripts : écriture des fichiers CSV lus par le dashboard.
"""

import csv
import os


def ecrire_csv(chemin, lignes):
    """
    Role : écrit une liste de dictionnaires dans un fichier CSV (UTF-8, séparateur virgule), une ligne par
           dictionnaire, et affiche le nombre de lignes écrites.
    Entrees : chemin (str) : fichier à écrire ; lignes (list) : dictionnaires ayant tous les mêmes clés
    Sorties : aucune
    Pré-requis : lignes n'est pas vide ; le dossier du fichier existe
    """
    # utf-8-sig ajoute une marque d'encodage pour qu'Excel affiche bien les accents.
    with open(chemin, "w", newline="", encoding="utf-8-sig") as fichier:
        ecrivain = csv.DictWriter(fichier, fieldnames=list(lignes[0]))
        ecrivain.writeheader()
        ecrivain.writerows(lignes)
    print("  " + os.path.basename(chemin) + " : " + str(len(lignes)) + " lignes")
