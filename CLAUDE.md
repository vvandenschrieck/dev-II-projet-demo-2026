# CLAUDE.md — Projet-démo Dev II : monitoring de sites web

Application Python de surveillance de sites web pour M. Durant (utilisatrice unique).
Projet-démo du cours de Développement informatique II (EPHEC) : le code est lu par
des étudiants de Bac 2. Il doit rester simple, lisible et exemplaire.

## Sources de référence

La documentation se trouve dans `docs/wiki` (sous-module Git du wiki GitHub).
- Périmètre de l'itération en cours : `docs/wiki/MVP-‐-Minimum-Viable-Product.md`.
  **Cette page prévaut** sur le cahier des charges en cas de différence.
- Exigences et règles métier : `docs/wiki/Cahier-des-charges.md` (identifiants EF-xx, RM-xx, Q-xx).
- Conception complète (cible à long terme) : `docs/wiki/Le-diagramme-de-classes.md`
  et `docs/wiki/Quelques-diagrammes-de-séquence.md`.

Règles :
- `docs/wiki` est en **lecture seule** : ne jamais modifier ce dossier.
- Implémenter **uniquement** le périmètre de la page MVP. Ne rien ajouter « pour plus tard ».
- Respecter les noms et signatures du diagramme de classes du MVP.
- Si une exigence est ambiguë, si deux pages se contredisent ou si une question
  ouverte (Q-xx) bloque : s'arrêter et poser la question. Ne pas trancher seul.

## Environnement

- Python 3.12.
- Domaine, testeurs et TUI simple : bibliothèque standard uniquement. Requêtes HTTP avec
  `http.client` (ne suit pas les redirections, conformément à Q-03).
- Seule dépendance externe autorisée pour l'application : `textual`, utilisée
  uniquement par `moniteur/interface/tui_textual.py` et déclarée dans
  `requirements.txt`.
- Outils de vérification autorisés, inutiles pour lancer l'application : `flake8`
  et `coverage`, déclarés avec leur version dans `requirements-dev.txt`.
- Outils de construction des livrables, autorisés dans le même cadre :
  `setuptools` (déclaré dans `pyproject.toml`) et `pyinstaller` (déclaré dans
  `requirements-build.txt`).
- Aucune autre dépendance sans accord explicite.

## Structure

```
main.py                 # point d'assemblage : crée testeurs, configuration, registre,
                        #   puis lance l'interface choisie
essais_reels.py         # série de tests manuels sur de vrais sites (voir « Tests manuels »)
tests/                  # tests unitaires, rangés comme moniteur/ (voir « Tests unitaires »)
moniteur/
  domaine/              # classes du diagramme (Site, RegistreSites, BatterieTests, Mesure,
                        #   Testeur, ConfigurationTests, énumérations) — aucun accès réseau
  testeurs/             # testeurs concrets (TesteurIcmp, TesteurTcp, TesteurHttp)
                        #   — seuls à accéder au réseau
  interface/
    tui_simple.py       # menus en print() / input()
    tui_textual.py      # interface Textual
logs/                   # journal, créé au lancement (non suivi par Git)
requirements.txt        # textual
requirements-dev.txt    # flake8, coverage
requirements-build.txt  # pyinstaller
construction/           # scripts du pipeline, absents de l'application :
                        #   certificats.py (exécuté au démarrage des
                        #   exécutables), sa sonde, et badges.py
pyproject.toml          # description du paquet wheel et numéro de version
LICENSE                 # licence MIT (L-01)
docs/installation.md    # guide d'installation joint aux releases (L-03)
.flake8                 # configuration du contrôle de style
.coveragerc             # configuration de la mesure de couverture
.github/workflows/
  pipeline.yml          # intégration continue et livraison
```

## Deux interfaces pour un même domaine

- Les deux interfaces offrent les mêmes fonctionnalités du MVP et utilisent le domaine
  exactement de la même façon. Aucune modification du domaine ne doit être nécessaire
  pour l'une ou l'autre : si c'est le cas, s'arrêter et le signaler.
- `main.py` choisit l'interface selon un argument de ligne de commande (module `argparse`) :
  `python main.py --interface simple` (valeur par défaut) ou `python main.py --interface textual`.
- `textual` n'est importé que si cette interface est choisie : la TUI simple doit
  fonctionner sans que `textual` soit installé.
- Les deux interfaces ne partagent pas de code entre elles. Ce qu'elles ont en commun
  appartient au domaine.

## Conventions de code

- Le code respecte la PEP 8 : indentation de 4 espaces, lignes de 79 caractères
  au maximum, `snake_case` pour les fonctions, méthodes et variables, `PascalCase`
  pour les classes, `MAJUSCULES` pour les constantes et les membres d'énumération,
  imports en tête de module groupés dans l'ordre bibliothèque standard / externe / projet,
  deux lignes vides entre les définitions de premier niveau.
- Identifiants en français, sans accents, comme dans le diagramme de classes
  (`lancer_batterie`, `statut_disponibilite`). Commentaires et docstrings en français.
- Type hints sur toutes les signatures.
- Attributs privés avec double souligné (`self.__nom`) ; lecture via `@property`.
  Les propriétés qui exposent une collection renvoient un `tuple` (jamais la liste interne).
- `Mesure` et `ConfigurationTests` : `@dataclass(frozen=True)`.
- Le domaine n'importe jamais `testeurs/` ni `interface/`. L'interface importe le domaine,
  jamais l'inverse.
- Aucun `print()` ni `input()` hors de `interface/`, sauf dans les blocs de tests manuels et dans `essais_reels.py`.
- Aucun appel direct à `datetime.now()` dans le domaine : l'horloge est passée en paramètre.
- Refus métier (nom en double, URI vide) : lever `ValueError` avec un message clair.
  Un site injoignable n'est pas une erreur : c'est une mesure KO.
- Fonctions et méthodes courtes. Pas de classes ni de couches d'abstraction
  absentes du diagramme sans en discuter d'abord.

## Docstrings

- Chaque module, classe et méthode publique a une docstring (PEP 257), en français.
  Les propriétés (`@property`) suivent la même règle.
- Les fonctions et méthodes sont documentées par un contrat (programmation par
  contrat), dans une docstring placée sous la signature. Trois rubriques :
  - **Résumé** : une phrase qui dit ce que fait la méthode. Référencer la règle
    métier si c'est pertinent (EF-01.2, RM-03…).
  - **PRE** : ce que l'appelant doit garantir (paramètres et état de `self`).
    `PRE : aucune.` si rien n'est exigé.
  - **POST** : le cas normal (valeur renvoyée, puis ce qui est modifié, ou
    « Ne modifie rien. »), puis une ligne par exception, indentée sous la POST :
    `Exception <Type> : <condition>`. Cela vaut aussi pour une exception propagée
    depuis un appel : on décrit sa condition, sans citer la méthode appelée (le
    contrat ne dépend pas de l'implémentation). Une exception interceptée dans le
    corps n'apparaît pas ; une exception transformée apparaît sous son nouveau type.
- Pas de sections `Args:`, `Returns:` ou `Parameters`. Les types ne sont pas répétés :
  ils sont donnés par les type hints.
- L'invariant de classe figure dans la docstring de la classe, sous la mention
  `INVARIANT`. Il est établi par le constructeur et préservé par les méthodes publiques.
- Précondition faible pour une méthode publique (elle gère tous les cas) ; une
  précondition forte n'est acceptable que pour une méthode interne (préfixe `_`).
- Une commande modifie et ne renvoie rien ; une requête renvoie une valeur et ne
  modifie rien. Une fonction pure dit « Ne modifie rien. »
- Si la règle métier ne tranche pas un cas, ne pas inventer de comportement :
  signaler la question (Q-xx si elle existe).
- Exemple :

      def moyenne_classe(code: str) -> float:
          """Calcule la moyenne des notes d'une classe.

          PRE : aucune.
          POST : renvoie la moyenne des notes de la classe. Ne modifie rien.
                 Exception ValueError : si le code de la classe n'existe pas.
                 Exception ValueError : si la classe n'a aucune note.
          """

## Journalisation

- Module `logging` de la bibliothèque standard. Chaque module qui journalise
  déclare `logger = logging.getLogger(__name__)`.
- Seul `main.py` configure le journal : fichiers `info.log`, `erreur.log` et, au
  niveau DEBUG, `debug.log`, dans le dossier `logs/` de l'application (à côté de
  l'exécutable, ou de `main.py`). Un nouveau fichier chaque jour, sept jours
  conservés. Options `--niveau-log` (`info` par défaut) et `--dossier-logs`.
- Aucun message à l'écran : il abîmerait les interfaces.
- Niveaux : `DEBUG` détail des mesures et des requêtes ; `INFO` actions et
  résultats ; `WARNING` test impossible à réaliser ; `ERROR` erreur imprévue.
  Un site injoignable est un résultat normal, pas une erreur.
- Messages avec des paramètres (`logger.info("Site « %s » ajouté", nom)`), sans
  f-string. Ne jamais journaliser de secret ; les mots de passe écrits dans une
  adresse sont masqués par `FormateurDiscret`.
- L'écriture dans le journal n'est pas mentionnée dans les contrats : « Ne
  modifie rien » porte sur l'état de l'application.

## Tests unitaires

- Bibliothèque `unittest` uniquement (bibliothèque standard).
- Le dossier `tests/` reproduit l'arborescence de `moniteur/`, avec un fichier
  `test_<module>.py` par module (`moniteur/domaine/page.py` →
  `tests/domaine/test_page.py`).
- Noms des tests et docstrings en français ; ils décrivent le comportement vérifié.
- Les cas de test viennent des contrats (`POST` et lignes `Exception`). Seule
  l'interface publique est testée.
- Pour une exception, vérifier son type et non son message.
- Aucun accès au réseau : utiliser un faux testeur et une fausse horloge.
- Lancement depuis la racine du projet, avant chaque commit :
  `venv/bin/python -m unittest discover -s tests -t .`
  (sans `-s tests`, le motif `test*.py` fait aussi importer les modules
  `testeur*.py` de l'application).
- Quand les tests unitaires d'un module couvrent ses scénarios manuels, son bloc
  `if __name__ == "__main__":` est retiré. Les autres modules gardent le leur en
  attendant.

## Tests manuels

- Un bloc `if __name__ == "__main__":` n'est ajouté à un module que s'il a un réel
  intérêt pédagogique : montrer un comportement non évident, une règle métier
  (EF-xx, RM-xx), un cas d'erreur ou un critère d'acceptation de la page MVP.
  Pas de scénario qui ne fait que vérifier un accesseur ou une affectation triviale,
  et pas de bloc dans un module qui n'a rien d'intéressant à montrer.
- En cas de doute, proposer le scénario et attendre validation avant de l'écrire.
- Lancement depuis la racine du projet : `python -m moniteur.domaine.site`
  (et non `python moniteur/domaine/site.py`, qui casse les imports du paquet).
- Peu de scénarios, bien choisis, plutôt qu'une couverture exhaustive.
  Format de sortie pour chaque scénario :
      Scénario : ajout d'un site avec un nom déjà utilisé (EF-01.2)
        attendu : ValueError
        obtenu  : ValueError
        → OK
- Les `print()` sont autorisés dans ces blocs et dans `essais_reels.py` uniquement.
- Les scénarios du domaine n'accèdent jamais au réseau : utiliser un faux testeur
  (sous-classe de `Testeur` qui renvoie des mesures fixées) et une fausse horloge,
  définis dans le bloc de test.
- Les testeurs peuvent aussi se vérifier contre des serveurs locaux (sockets, `http.server`)
  lancés dans le bloc de test.
- Les essais sur de vrais sites forment une série à part, `essais_reels.py` (à la racine),
  lancée depuis la racine : `python essais_reels.py`. Elle commence par vérifier que le
  réseau a l'air correct et s'arrête sinon. Aucun autre module ne la lance.
  **Toujours demander l'accord de l'enseignante avant de l'exécuter.**
- Les interfaces se vérifient à la main, en suivant les critères d'acceptation de la page MVP.
- Lancer les tests manuels existants des modules modifiés avant chaque commit.

## Intégration continue

Le workflow GitHub Actions `.github/workflows/pipeline.yml` s'exécute à chaque
push sur `main` et à chaque pull request, sous Linux avec Python 3.12. Étapes,
dans l'ordre :

| Étape | Échec si |
|---|---|
| Style PEP 8 (`flake8`) | un écart est signalé |
| Démarrage de la TUI simple sans `textual` | elle ne démarre pas |
| Tests unitaires, mesurés avec `coverage` | un test échoue |
| Scénarios manuels du domaine et des présentateurs | « → ÉCHEC » ou plantage |
| Bilan de la couverture | jamais : information seulement, sans seuil |

- Le pipeline n'accède à aucun site : les testeurs et `essais_reels.py` n'y sont
  jamais lancés.
- Les blocs de tests manuels de `moniteur/domaine/` et des présentateurs sont
  trouvés automatiquement. Ils ne doivent pas accéder au réseau, et signaler un
  échec par le texte « → ÉCHEC ».
- L'étape des scénarios manuels est temporaire : elle disparaîtra quand les tests
  unitaires les auront remplacés.
- Mêmes contrôles en local, après
  `venv/bin/python -m pip install -r requirements-dev.txt` :
  `venv/bin/python -m flake8`, puis
  `venv/bin/python -m coverage run -m unittest discover -s tests -t .` et
  `venv/bin/python -m coverage report -m`.

### Badges

- Le `README.md` affiche l'état du pipeline, la version, la licence, Python,
  puis PEP 8, les tests unitaires (réussis / total), les scénarios manuels et la
  couverture du domaine.
- Chaque contrôle s'exécute même après l'échec d'un précédent ; le job échoue
  si l'un d'eux échoue.
- `construction/badges.py` écrit un fichier JSON par indicateur. Après un push
  sur `main`, le job « badges », seul à pouvoir écrire pour cela, remplace la
  branche `badges` (lue par shields.io). Ne rien modifier à la main sur cette
  branche.

## Livraison

| Déclencheur | Effet |
|---|---|
| Push sur `main`, pull request | Intégration continue seule |
| Lancement manuel du workflow | Intégration et construction, sans publication |
| Push d'un tag `v...` | Intégration, construction, puis release GitHub |

- Trois livrables : archive du code (`git archive`), paquet wheel (installé avec
  `pipx`) et exécutables PyInstaller pour Linux, Windows et macOS Apple Silicon.
- Chaque livrable est essayé avant publication : les deux interfaces démarrent
  puis quittent, sans accès au réseau. Une interface Textual qui plante se
  termine avec le code 0 : le pipeline cherche aussi « Traceback ».
- Les exécutables désignent au démarrage les certificats du système
  (`construction/certificats.py`) ; le pipeline le vérifie sans réseau, avec
  une sonde, après avoir masqué ceux de la machine de construction.
- Publier une version : mettre à jour `version` dans `pyproject.toml`, commiter,
  puis pousser le tag correspondant (version `1.0` → tag `v1.0`).
  **Toujours demander l'accord de l'enseignante avant de pousser un tag `v...`.**
- Un nouveau paquet Python sous `moniteur/` s'ajoute à `packages` dans
  `pyproject.toml`. Un nouveau fichier nécessaire à l'utilisatrice s'ajoute à
  l'archive dans le workflow.

## Manière de travailler

1. Avant d'écrire du code, proposer un plan et attendre validation.
2. Ordre de réalisation : domaine, puis `TesteurHttp`, puis `main.py` avec la TUI simple,
   puis la TUI Textual.
3. Avancer par petites étapes : une classe (ou une méthode) à la fois, avec ses tests manuels
   lorsqu'ils sont utiles (voir « Tests manuels »).
4. Après chaque étape : expliquer brièvement les choix faits et ce qui reste ouvert.
5. Un commit par étape, message en français à l'impératif
   (« Ajoute le calcul du statut de disponibilité »).
   Le corps du message référence les issues GitHub concernées (une issue par
   exigence : EF, F, ENF, Q, L) sous la forme `Réf. #15 (EF-03.2)`. Retrouver
   les numéros avec `gh issue list --state all`. Ne citer que les exigences
   réellement touchées. N'écrire `Closes #n` (qui ferme l'issue au push) que
   sur demande explicite de l'enseignante, qui juge si l'exigence est
   entièrement satisfaite. Les règles métier (RM-xx) n'ont pas d'issue : les
   citer dans le texte seulement.
6. Signaler toute incohérence repérée dans la documentation, sans la corriger.
