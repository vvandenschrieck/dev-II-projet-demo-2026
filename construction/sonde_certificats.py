"""Sonde du pipeline : un exécutable trouve-t-il des certificats ?

Le pipeline l'empaquette comme l'application, avec certificats.py, puis
la lance après avoir masqué les certificats prévus sur la machine de
construction. Elle n'accède pas au réseau.
"""

import ssl
import sys


def main() -> None:
    """Affiche le nombre de certificats chargés.

    PRE : aucune.
    POST : affiche le nombre d'autorités de certification chargées. Ne
           modifie rien.
           Exception SystemExit : si aucune n'est chargée.
    """
    nombre = len(ssl.create_default_context().get_ca_certs())
    print(f"Autorites de certification chargees : {nombre}")
    if nombre == 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
