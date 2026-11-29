"""Tests unitaires de la classe RegistreSites."""

import unittest

from moniteur.domaine.registre_sites import RegistreSites


class TestJournalRegistre(unittest.TestCase):
    """Vérifie les messages écrits dans le journal par le registre."""

    def test_site_ajoute(self) -> None:
        """L'ajout d'un site est noté."""
        registre = RegistreSites()

        with self.assertLogs(
            "moniteur.domaine.registre_sites", "INFO"
        ) as journal:
            registre.ajouter_site("ClientABC", "clientabc.be")

        attendu = [
            "INFO:moniteur.domaine.registre_sites:"
            "Site « ClientABC » ajouté : https://clientabc.be",
        ]
        obtenu = journal.output

        self.assertEqual(obtenu, attendu)


if __name__ == "__main__":
    unittest.main()
