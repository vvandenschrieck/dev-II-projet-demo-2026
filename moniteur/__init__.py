"""Application de surveillance des sites web de M. Durant."""

import logging

# Sans configuration du journal (tests, scénarios manuels), les messages de
# l'application sont ignorés ; main.py choisit où les écrire.
logging.getLogger(__name__).addHandler(logging.NullHandler())
