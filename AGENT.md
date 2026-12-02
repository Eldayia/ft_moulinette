# Guide des agents de code — ft-moulinette

Ce document décrit le fonctionnement, les conventions et l’état du dépôt pour permettre à un autre agent de reprendre le travail. Il doit être lu avec [README.md](README.md), qui reste le guide d’installation et d’utilisation.

**Validation finale : 26 novembre 2026.** Cette exécution inclut les quatre finitions mineures des bancs/tests de mutation.

Le nom `AGENT.md` est volontaire. Il ne faut pas supposer que les outils qui découvrent automatiquement `AGENTS.md` chargeront ce fichier : le référencer explicitement dans leur contexte si nécessaire.

## 1. Mission et périmètre

Le projet fournit un outil local de contrôle pour les sujets 42 **Libft 1.3** et **Printf 1.1**. Le paquet Python est en version **0.3.0**, nécessite Python **3.10+** et n’a pas de dépendance tierce à l’exécution.

L’outil doit aider à comprendre les erreurs grâce à des diagnostics en français, des emplacements exploitables par les éditeurs et des tests reproductibles. Il ne doit pas présenter une réussite automatique comme une certification officielle.

Le fonctionnement vise Linux, avec des outils compatibles GNU. La norme 4.1 est la référence documentaire ; le contrôle réel utilise la version de Norminette accessible dans l’environnement.

## 2. Consignes pour intervenir

1. Lire les fichiers concernés et leurs tests avant de modifier le comportement. Vérifier les instructions locales applicables et l’état des changements existants lorsque les métadonnées Git sont disponibles.
2. Garder les modifications dans le périmètre demandé. Préserver les modifications de l’utilisateur ; ne pas régénérer les archives ou plugins sans raison liée à la tâche.
3. Utiliser la bibliothèque standard Python tant qu’une nouvelle dépendance n’est pas justifiée. Conserver Python 3.10 comme version minimale.
4. Respecter les contrats du sujet encodé ici. Ne pas remplacer les attentes par celles d’un ancien sujet Libft ou de la libc sans vérifier les différences.
5. Pour une correction fonctionnelle, ajouter ou adapter un test qui démontre le comportement attendu et rejette une implémentation incorrecte. Éviter les tests qui recopient uniquement l’implémentation.
6. Passer les commandes externes sous forme de listes d’arguments. Conserver les délais, la gestion des crashes et la terminaison des processus ; ne pas introduire d’interpolation de shell pour les chemins fournis par l’utilisateur.
7. Préserver les chemins originaux dans les diagnostics. Les fichiers temporaires des bancs ne doivent pas être présentés comme des erreurs du projet étudiant.
8. Ne pas traiter un contrôle désactivé ou indisponible comme une réussite. Préserver la distinction entre `skip`, `unavailable`, `blocked` et `fail`.
9. Documenter les nouveaux comportements publics dans le README et mettre à jour ici les limites ou résultats de validation qui changent.
10. En fin de tâche, indiquer les fichiers modifiés, les vérifications effectuées, leurs résultats et les limites restantes. Ne pas annoncer une suite entièrement verte si des tests échouent ou sont ignorés.

Les projets C et leurs Makefiles exécutent du code avec les droits de l’utilisateur. Les copies temporaires préservent les liens symboliques : ce mécanisme n’est pas un confinement. Utiliser des fixtures temporaires et de confiance pour les tests de développement.

## 3. Carte du dépôt

| Chemin | Responsabilité |
| --- | --- |
| `pyproject.toml` | Métadonnées, version Python, backend setuptools et commande `ft-moulinette` |
| `bin/ft-moulinette` | Lanceur utilisable depuis le dépôt, indépendamment du dossier courant |
| `ft_moulinette/__main__.py` | Arguments CLI, sélection du moteur, JSON et code de sortie |
| `ft_moulinette/engine.py` | Détection du sujet, exécution bornée des processus et orchestration Libft |
| `ft_moulinette/cases.py` | Liste des 43 fonctions, prélude C, assertions et injection malloc Libft |
| `ft_moulinette/prototypes.py` | Signatures publiques Libft attendues |
| `ft_moulinette/runner.py` | Construction/exécution d’un banc Libft, Valgrind et pannes malloc |
| `ft_moulinette/printf.py` | Racine Printf, découverte récursive, compilation et orchestration des groupes |
| `ft_moulinette/gnl.py` | Découverte Get Next Line 1.3, compilation et banc fonctionnel |
| `ft_moulinette/printf_cases.py` | Treize groupes et banc C de comparaison avec `snprintf` |
| `ft_moulinette/build.py` | Règles Makefile, état des fichiers et reconstructions après modification |
| `ft_moulinette/audit.py` | Interception via PATH des outils de compilation et d’archivage |
| `ft_moulinette/diagnostics.py` | Extraction des lignes/colonnes et remappage des chemins temporaires |
| `ft_moulinette/explain.py` | Reformulation pédagogique des diagnostics Libft et Printf, en préservant le message brut |
| `ft_moulinette/report.py` | Rapport texte compact/détaillé, regroupement des résultats de mémoire par archive et diagnostic |
| `tests/test_cli.py` | Contrats de l’aide CLI, options, valeurs par défaut, codes de sortie et JSON |
| `tests/test_reproduction.py` | Contexte reproductible attaché aux crashes et timeouts fonctionnels |
| `install.sh` | Installation locale et bloc d’alias Bash/Zsh |
| `package.sh` | Archive de distribution dans `dist/` |
| `integrations/neovim/` | Module Lua, commandes projet/fichier, quickfix à gravité adaptée et garde sur les buffers sans nom |
| `integrations/vscode/` | Extension JavaScript, diagnostics, Output et empaquetage VSIX local |
| `integrations/clion/` | Plugin Java, build local avec SDK installé, alternative Gradle et guide dédié |
| `tests/` | Tests unittest, références C, mutations et fixtures temporaires |

Les dossiers `dist/`, `build/`, `.venv/`, les caches Python, les VSIX et les journaux sont ignorés par Git. Un binaire ou une archive présent localement peut être antérieur aux sources.

## 4. Parcours d’exécution et invariants

### Entrée et résultats

`main()` analyse les arguments et appelle `engine.run()`. `detect_project()` respecte `--project`, sinon recherche des marqueurs Printf ; Libft sert de choix par défaut.

Les valeurs publiques par défaut sont : cible `.`, projet `auto`, 500 itérations, graine 42 et timeout 15 secondes. Les itérations et le timeout doivent être strictement positifs. Les graines sont normalisées sur 32 bits dans les bancs. Le timeout s’applique à chaque commande, pas au contrôle global ; les bancs exécutés sous Valgrind disposent d’au moins 30 secondes.

Chaque résultat possède `file`, `line`, `column`, `check`, `status`, `message`. `diagnostics` et `raw_message` sont optionnels. Le JSON expose `schema_version=1`, `module`, `summary`, `results`.

- `module` vaut `libft-1.3`, `printf-1.1` ou `gnl-1.3`.
- `summary` ne contient que les statuts présents.
- Les chemins des résultats et diagnostics doivent désigner les fichiers originaux.
- Le préfixe `archive:` identifie les tests contre l’archive produite par le Makefile.
- Les intégrations VSCode et Neovim consomment ce JSON ; ne pas en changer la structure sans examiner ces consommateurs et les tests.
- Sortie 1 si un résultat vaut `fail`, `missing`, `blocked` ou `unavailable` ; 0 sinon ; les erreurs d’arguments et certaines erreurs d’accès sont remontées par argparse avec le code 2.

L’option masquée `--reviewed readme|project|all` et les statuts `manual`/`reviewed` subsistent pour compatibilité. Le moteur courant ne génère pas de rappels de relecture systématiques. Ne pas présenter cette option comme une validation de conformité ni comme une déclaration persistante.

### Libft

Les sources sont découvertes à la racine, avec la convention `ft_<fonction>.c`. Toutes les sources racine disponibles sont compilées pour fournir les dépendances, puis chaque fonction sélectionnée est testée séparément.

En mode fichier, seuls les contrôles de la source sélectionnée sont rapportés pour la compilation et les symboles ; les dépendances restent compilées. En mode header, aucun banc fonctionnel de fonction n’est sélectionné. Les contrôles de projet et de Makefile nécessitent une cible dossier.

Invariants du sujet encodé :

- 43 fonctions obligatoires, listes incluses ; pas de traitement des listes comme bonus facultatifs.
- `ft_lstsize` retourne `unsigned int`.
- Les classifications `isalpha`, `isdigit`, `isalnum`, `isascii`, `isprint` retournent exactement 0 ou 1 ; les oracles doivent normaliser la libc lorsque nécessaire.
- `FUNCTIONS`, `CASES` et `PROTOTYPES` doivent rester cohérents.
- Les auxiliaires définis dans les fichiers des fonctions contrôlées sont attendus `static` ; les variables globales, y compris `static`, sont rejetées par l’analyse des symboles.
- Les échecs malloc utilisent `-Wl,--wrap=malloc`. `--no-memory` désactive Valgrind, mais conserve ces scénarios d’allocation.

Les objets compilés indépendamment et la véritable `libft.a` font l’objet de parcours de tests distincts. Ne pas substituer les objets individuels à l’archive pour masquer un Makefile défectueux.

Les diagnostics fonctionnels de crash ou timeout Libft et Printf invitent à relancer sur la même cible et indiquent la graine, le nombre d’itérations et les options de reproduction. `tests/test_reproduction.py` vérifie ce contexte sur des fixtures de confiance.

### Printf

`project_root()` remonte au Makefile parent le plus proche pour une cible fichier. Toutes les sources C non cachées de l’arborescence sont prises en compte ; les dossiers de headers sont ajoutés aux chemins d’inclusion.

Même en mode fichier, le module teste l’ensemble de `ft_printf` ; seule la portée de Norminette est réduite à la cible. Les contrôles de présence, README et Makefile nécessitent une cible dossier.

La sortie est binaire : préserver les NUL de `%c` et la comparaison du nombre d’octets retourné. Les treize groupes s’exécutent séparément : une erreur doit arrêter son groupe, tout en laissant les autres s’exécuter. Les appels internes définis dans le projet sont admis ; ne pas transposer l’interdiction des auxiliaires non `static` de Libft à Printf.

Les erreurs fonctionnelles Printf sont reformulées pédagogiquement tout en conservant la sortie brute. Les résultats de mémoire des groupes sont regroupés par diagnostic et distinguent sources et archive ; les problèmes de prototypes nomment le header attendu. Le groupe erreurs d’écriture exige le retour `-1` quand `write` échoue : descripteur fermé, disque plein (`/dev/full`) ou écriture interrompue par un signal. Une implémentation qui relance `write` après `EINTR` est rapportée en échec (dépassement de délai), car le pipe utilisé n’est jamais vidé ; ce groupe ajoute environ une seconde par exécution. Cela n’étend pas le périmètre des formats invalides, bonus, flags/largeurs/précisions, format NULL, `%s` NULL ou pannes malloc, qui restent hors périmètre.

### Get Next Line

Le module GNL 1.3 attend à la racine `get_next_line.c`, `get_next_line_utils.c` et `get_next_line.h`, avec le prototype obligatoire `char *get_next_line(int fd)`. Il compile et exécute les sources fournies par l’étudiant; son harness ne remplace jamais cette fonction par un oracle. Les compilations fonctionnelles testent l’absence de `BUFFER_SIZE` défini en ligne de commande puis les valeurs 1, 42, 9999 et 10000000, et vérifient prototype (dont `-Wstrict-prototypes`), dépendances externes, données globales et symboles d’auxiliaires partagés. Le harness couvre fichier vide, newline seul, lignes vides, lignes aux frontières de buffer, EOF sans newline/répété, stdin, fd invalide, erreur de lecture via dossier et retour d’un pipe avant fermeture de l’écrivain. L’injection `--wrap=malloc` reste active sous `--no-memory`, mais examine au plus les huit premières positions d’allocation et s’arrête dès que l’indice dépasse le nombre d’appels observé; ce n’est pas exhaustif. Quand disponible et démarrable, Valgrind rejoue aussi les injections effectivement déclenchées avec les catégories de fuite complètes; un échec de précontrôle est `unavailable`, pas un échec étudiant. Sont hors couverture : les erreurs `read` transitoires et les garanties de reprise après panne d’allocation. La taille de pile est relevée uniquement par le processus enfant du harness afin de pouvoir tester un buffer de 10 Mio sur les implémentations qui le placent sur la pile. Ne pas présenter ce module comme certification.

### Processus et Makefile

`engine.execute()` utilise une session de processus dédiée, tue le groupe après timeout et borne la lecture des journaux à 65 536 octets. Les crashes et timeouts doivent produire des diagnostics compréhensibles.

`check_build()` contrôle les règles et leurs effets réels sur les objets et l’archive. `check_rebuilds()` modifie les dates des sources/headers de la copie pour demander une reconstruction. L’absence de relink se mesure aussi par les dates des objets et archives.

`audit_build()` intercepte `cc`, `gcc`, `clang`, `ar`, `libtool` via des lanceurs dans le PATH. Il exige `cc` et les trois flags, observe l’utilisation de `ar`, rejette `libtool` et, pour Libft, `-std=c99`. Les commandes par chemins absolus peuvent échapper à l’observation : conserver le signalement `unavailable`.

## 5. Installation, intégrations et livraison

`install.sh` vérifie Python et `cc`, `make`, `ar`, `nm`. Il installe `ft_moulinette/` et `bin/` dans `~/.local/share/ft-moulinette`, ainsi que le README, le script d’installation et `pyproject.toml`. Le lanceur externe utilise le Python ayant exécuté l’installation.

Préserver le comportement sans réseau, la gestion des chemins contenant espaces/apostrophes, le respect de `$ZDOTDIR`, la conservation des configurations shell existantes et l’idempotence du bloc d’alias. L’installateur ne copie ni les tests ni les intégrations.

Exception encadrée à ce contrat : le contrôle de mise à jour (`ft_moulinette/update.py`) effectue au démarrage une requête réseau optionnelle, comparant le commit local à la branche `main` du dépôt via l’API GitHub. Ce contrôle est mis en cache 24 heures dans `$XDG_CACHE_HOME/ft-moulinette/update-check.json`, reste silencieux en cas d’échec réseau et se désactive via `--no-update` ou `FT_MOULINETTE_NO_UPDATE_CHECK` définie à une valeur non vide ; il n’affecte jamais les codes de sortie ni la sortie standard, la notification éventuelle étant écrite sur stderr.

`package.sh` inclut les intégrations, mais pas les tests ni ce guide. Il peut inclure les builds d’intégrations déjà présents : inspecter leur fraîcheur avant une livraison. Ne pas supposer qu’une archive existante est à jour.

Commandes de fabrication, uniquement si la tâche le nécessite :

```sh
sh package.sh
python3 integrations/vscode/package_local.py
python3 integrations/clion/build_local.py --clion /opt/clion
```

Les versions des composants ne sont actuellement pas alignées : paquet Python 0.3.0, extension VSCode 0.1.0, version Gradle CLion 0.2.0, ZIP CLion local 0.3.0. Le build CLion local utilise le SDK installé ; Gradle référence CLion 2025.3 et Java 21. Ne pas annoncer une version unique des intégrations sans mettre à jour les métadonnées concernées.

## 6. Validation

Depuis la racine du dépôt :

```sh
python3 -m unittest discover -s tests -v
node --check integrations/vscode/extension.js
sh -n install.sh package.sh
```

Pour isoler un domaine, la découverte conserve le dossier des tests dans les imports :

```sh
python3 -m unittest discover -s tests -p 'test_printf.py' -v
python3 -m unittest discover -s tests -p 'test_regressions.py' -v
python3 -m unittest discover -s tests -p 'test_install.py' -v
```

| Tests | Ce qu’ils vérifient |
| --- | --- |
| `test_engine.py`, `test_harnesses.py` | Couverture des fonctions, compilation des bancs, erreurs, crashes et timeouts |
| `test_oracles.py`, `references.py` | Références, messages d’échec et rejet de mutations incorrectes |
| `test_full_project.py` | 43 fonctions, prototypes, véritable archive et 44 reconstructions source/header |
| `test_build_audit.py`, `test_regressions.py` | Flags manquants, archive vide, nettoyage sans effet, globales static, mémoire et nettoyage de lstmap |
| `test_printf.py` | Treize groupes, dont erreurs d’écriture, sources imbriquées, JSON, archive, NUL, retours, mutations, crashes/timeouts et fuite |
| `test_gnl.py` | Prototype, symboles partagés/globaux, buffers, lignes/EOF, stdin/pipe, erreurs, pannes malloc et fuite Valgrind |
| `test_diagnostics.py`, `test_failure_messages.py`, `test_report.py` | Emplacements, messages utiles, présentation et distinction des problèmes |
| `test_cli.py` | Aide CLI, options, valeurs par défaut, erreurs de paramètres, codes de sortie et JSON |
| `test_reproduction.py` | Présence des paramètres de reproduction pour crashes et timeouts fonctionnels |
| `test_oracles.py` | Cas pédagogiques ciblés, notamment pointeurs, `atoi` et listes, et rejet de mutations |
| `test_install.py` | Installation/mise à jour, alias, chemins complexes et autonomie après suppression des sources |
| `test_reviewed.py` | Compatibilité de l’option masquée, sans effacement des erreurs ni persistance |

Les tests d’installation utilisent des dossiers personnels temporaires. Ne pas lancer `install.sh` sur la configuration réelle de l’utilisateur pour valider une modification de documentation.

L’aide CLI présente les descriptions des options, leurs valeurs par défaut, des exemples et des erreurs de paramètres. `tests/test_cli.py` vérifie ces contrats, sans exposer l’option masquée `--reviewed`.

### Validation finale : 26 novembre 2026

- `python3 -m unittest discover -s tests -v` : **75 tests réussis, 0 échec, 0 ignoré, en 176,392 s**.
- `python3 -m unittest discover -s tests -p 'test_gnl.py' -v` : **13 tests réussis, 0 échec, 0 ignoré, en 119,392 s**.
- `python3 -m unittest discover -s tests -p 'test_printf.py' -v` : **13 tests réussis, en 21,625 s** ; ces tests sont également inclus dans la suite complète.
- `node --check integrations/vscode/extension.js`, `sh -n install.sh package.sh`, `git diff --check` et `valgrind --quiet /bin/true` : réussis (Valgrind retourne 0).
- Les tests réels de fuite et de dépassement mémoire ont réussi.
- Python 3.10 n’a pas été exécuté dans cet environnement ; l’interpréteur disponible était Python 3.14.
- Seul un smoke test Neovim headless a été validé ; les interfaces graphiques de Neovim, VSCode et CLion n’ont pas été validées. Les archives et plugins n’ont pas été reconstruits.

**Historique compact :** la référence initiale du 26 novembre était de 43 tests réussis, aucun ignoré ; Valgrind démarrait et les tests mémoire réels passaient. Le bilan antérieur du 25 novembre où Valgrind était inutilisable est obsolète.

## 7. Avancement et prochaines étapes possibles

| Domaine | État du code | Limite ou travail restant |
| --- | --- | --- |
| CLI, texte et JSON | Aide descriptive, exemples, rapports et diagnostics pédagogiques présents | Maintenir les contrats consommés par les éditeurs |
| Libft 43 fonctions | Bancs, prototypes, allocations et archive implémentés | La suite finie ne couvre pas tous les programmes possibles |
| Printf 13 groupes | Tests binaires, libc, archive et isolation implémentés | Hors périmètre détaillé plus haut |
| Makefile | Règles, effets, flags, relink et reconstructions implémentés | Audit PATH contournable par chemins absolus ou outils différents |
| Installation locale | Script et test d’installation présents ; test passé | Bash/Zsh pour les alias ; intégrations conservées séparément |
| Éditeurs | Intégrations et scripts de build présents ; smoke test Neovim headless validé | Réception graphique à effectuer dans Neovim, VSCode et CLion |
| Documentation | README et présent guide rédigés | Actualiser au fil des changements réels |

Pistes de travail, à entreprendre seulement si elles correspondent à une demande :

1. Effectuer une réception graphique des trois intégrations : projet incomplet, fichier seul, erreur de compilation, correction et relance.
2. Clarifier et harmoniser les versions et la génération des livrables avant une nouvelle distribution.
3. Étendre les bancs à partir de régressions démontrées ou de nouvelles versions de sujet, avec des attentes explicites et des tests de référence.

Ne pas déclarer ces étapes terminées sans preuve. Ne pas élargir implicitement le périmètre à d’autres projets 42 ou à une plateforme supplémentaire.
