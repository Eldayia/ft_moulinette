# ft-moulinette

> **Repères** · Linux · Python 3.10+ · zéro dépendance Python à l’exécution · Libft 1.3 · Printf 1.1

Moulinette locale en ligne de commande pour tester les projets **Libft 1.3** et **Printf 1.1** de 42. Elle compile le code C, exécute des tests fonctionnels, vérifie les prototypes et les symboles, contrôle le Makefile et peut lancer Valgrind et Norminette. Les résultats sont disponibles dans le terminal, en JSON et dans les éditeurs compatibles.

*Tester, comprendre, corriger : une aide locale pour avancer sur ton projet.*

Version du paquet Python : **0.3.0**. La norme 4.1 sert de référence.

> **À retenir :** ft-moulinette n’est pas un outil officiel de 42 et ne certifie pas la conformité au sujet. Ses résultats complètent, sans remplacer, le sujet applicable et la correction officielle.

## Démarrage rapide

Depuis la racine du dépôt, sans installation :

```sh
python3 -m ft_moulinette /chemin/vers/mon-projet
```

Pour installer la commande `moulinette` et l’utiliser depuis n’importe quel dossier :

```sh
sh install.sh
# Puis ouvre un nouveau terminal, ou exécute la commande `source`
# affichée par l’installateur avant d’utiliser l’alias.
moulinette /chemin/vers/mon-projet
```

La commande `moulinette` n’est disponible qu’après ce rechargement du shell.

| Je veux… | Commande |
| --- | --- |
| Tester le dossier courant | `moulinette` |
| Choisir explicitement le sujet | `moulinette /chemin/vers/projet --project libft` (ou `printf`, `gnl`) |
| Tester un fichier en développement | `moulinette /chemin/vers/projet/ft_strlen.c` |
| Voir les détails | `moulinette /chemin/vers/projet --verbose` |
| Désactiver Valgrind | `moulinette /chemin/vers/projet --no-memory` |
| Exporter un rapport | `moulinette /chemin/vers/projet --json` |

## Sommaire

- [Démarrage rapide](#démarrage-rapide)
- [Prérequis](#prérequis)
- [Installation](#installation)
- [Utilisation](#utilisation)
- [Options](#options)
- [Fonctionnalités et périmètre](#fonctionnalités-et-périmètre)
- [Comprendre les résultats](#comprendre-les-résultats)
- [Intégrations éditeur](#intégrations-éditeur)
- [Mise à jour, partage et désinstallation](#mise-à-jour-partage-et-désinstallation)
- [Dépannage](#dépannage)
- [Développement](#développement)

## Prérequis

Le fonctionnement vise **Linux**, avec des outils compatibles GNU, notamment pour l’injection des échecs de `malloc`. La compatibilité macOS ou Windows natif n’est pas validée par ce dépôt.

| Outil | Nécessité | Rôle |
| --- | --- | --- |
| Python 3.10 ou supérieur | Obligatoire | Exécution de la moulinette |
| `cc` et les headers de développement C | Obligatoires | Compilation des sources et des programmes de test |
| `make` | Obligatoire pour les contrôles du projet | Exécution des règles du Makefile |
| `ar`, `nm` | Obligatoires | Création/inspection des archives et contrôle des symboles |
| Bash ou Zsh | Pour `install.sh` | Configuration automatique des alias |
| Valgrind | Optionnel | Accès mémoire invalides, libérations et fuites |
| Norminette | Optionnel | Contrôle de norme des fichiers C et headers |
| `tar` | Pour `package.sh` et l’extraction | Distribution sous forme d’archive |

Le moteur Python n’a pas de dépendance tierce à l’exécution. Valgrind et Norminette doivent être accessibles et utilisables dans le `PATH` pour être utilisés. Un outil inutilisable ou un contrôle impossible à observer est signalé `unavailable` et entraîne un code de sortie 1, sauf si le contrôle concerné est explicitement désactivé.

Vérifier les outils disponibles :

```sh
python3 --version
command -v cc make ar nm
command -v valgrind norminette
```

## Installation

### Installation recommandée, depuis le dossier du projet

Après avoir récupéré ou extrait le dépôt complet :

```sh
cd /chemin/vers/ft_moulinette
sh install.sh
```

Le script vérifie Python et les outils `cc`, `make`, `ar`, `nm`, puis :

1. Copie le moteur et son lanceur dans `~/.local/share/ft-moulinette`.
2. Crée l’exécutable `~/.local/bin/ft-moulinette`.
3. Configure les alias `moulinette` et `ft-moulinette` dans `~/.bashrc` ou `~/.zshrc`, selon `$SHELL`. Pour Zsh, `$ZDOTDIR` est respecté.

Cette installation ne demande ni `sudo`, ni téléchargement, ni installation de paquet Python. Elle modifie le fichier de configuration du shell dans un bloc délimité par les commentaires `# >>> ft-moulinette >>>` et `# <<< ft-moulinette <<<`.

Ouvre un nouveau terminal ou exécute la commande `source` affichée par l’installateur, puis :

```sh
moulinette --help
moulinette /chemin/vers/libft
```

La copie installée est autonome : le dossier téléchargé peut ensuite être déplacé ou supprimé. Les intégrations éditeur ne sont pas copiées par l’installateur ; conserve leur dossier si tu souhaites les configurer ou les reconstruire.

### Utilisation sans installation

Depuis la racine du dépôt :

```sh
python3 -m ft_moulinette /chemin/vers/libft
```

Le lanceur du dépôt fonctionne aussi depuis un autre dossier :

```sh
/chemin/vers/ft_moulinette/bin/ft-moulinette /chemin/vers/libft
```

<details>
<summary>Alternative : installer avec pip dans un environnement virtuel</summary>

Cette méthode nécessite les composants `venv` et `pip` de Python, ainsi que le backend de construction setuptools. Selon l’environnement, pip peut télécharger les dépendances de construction.

```sh
cd /chemin/vers/ft_moulinette
python3 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/ft-moulinette /chemin/vers/libft
```

Le mode `-e` utilise directement les sources du dépôt. Il faut donc conserver ce dossier. Cette méthode expose la commande `ft-moulinette` dans l’environnement virtuel ; elle ne crée pas l’alias `moulinette`.

</details>

## Utilisation

Les exemples suivants utilisent l’alias créé par `install.sh`. Tu peux le remplacer par `ft-moulinette`, le chemin absolu du lanceur ou `python3 -m ft_moulinette` depuis le dépôt.

### Tester un projet complet

```sh
moulinette /chemin/vers/libft
moulinette /chemin/vers/ft_printf
```

Sans argument, la cible est le dossier courant :

```sh
cd /chemin/vers/libft
moulinette
```

La détection automatique choisit Printf lorsqu’elle trouve notamment `ft_printf.h` dans l’arborescence, `libftprintf.a` à la racine détectée ou une cible nommée `ft_printf.c`/`ft_printf.h`. Sinon, elle choisit Libft. Si les deux projets sont présents, indique explicitement le sujet et cible de préférence son propre dossier :

```sh
moulinette /chemin/vers/libft --project libft
moulinette /chemin/vers/ft_printf --project printf
```

### Tester un fichier pendant le développement

```sh
moulinette /chemin/vers/libft/ft_strlen.c
moulinette /chemin/vers/ft_printf/src/ft_printf.c --project printf
```

Pour **Libft**, les sources voisines à la racine sont compilées pour fournir les dépendances, mais les tests fonctionnels portent sur la fonction sélectionnée. Un fichier auxiliaire reçoit `skip` pour le contrôle fonctionnel. Cibler un header ne lance pas les tests fonctionnels des fonctions.

Pour **Printf**, la racine est le premier dossier parent contenant un `Makefile`, ou le dossier du fichier si aucun n’est trouvé. Toutes les sources C du projet sont compilées et les treize groupes de tests de `ft_printf` sont exécutés, même si la cible est un seul fichier C ou un header. Dans ce mode, la norme porte sur le fichier sélectionné.

Les contrôles de présence, de README et de Makefile sont réservés au mode dossier.

### Afficher les détails et reproduire un échec

```sh
moulinette /chemin/vers/libft --verbose
moulinette /chemin/vers/libft --seed 123 --iterations 2000
```

Conserve la cible, la graine et le nombre d’itérations pour reproduire les cas pseudo-aléatoires. `--iterations` règle les boucles aléatoires prévues par les bancs d’essai ; ce n’est pas le nombre total de tests.

### Exporter un rapport JSON

```sh
moulinette /chemin/vers/libft --json > rapport.json
```

Le rapport reste produit lorsque des contrôles échouent ; le processus renvoie alors 1. Une erreur d’utilisation renvoie 2 et ne produit pas de rapport JSON exploitable.

### Désactiver certains contrôles

```sh
moulinette /chemin/vers/libft --no-norm --no-memory
moulinette /chemin/vers/libft --no-build
```

Les désactivations explicites sont signalées par `skip`. `--no-build` désactive les contrôles du **Makefile et de son archive**, mais conserve la compilation indépendante et les tests fonctionnels.

## Options

Syntaxe : `ft-moulinette [cible] [options]`.

`ft-moulinette --help` présente les options avec descriptions, valeurs par défaut, exemples et indications pour les paramètres invalides.

| Option | Défaut | Effet |
| --- | --- | --- |
| `cible` | `.` | Dossier ou fichier `.c`/`.h` existant |
| `--project auto\|libft\|printf` | `auto` | Sélection du module |
| `-v`, `--verbose` | Désactivé | Affiche chaque contrôle et son journal |
| `--json` | Désactivé | Produit le rapport structuré, à la place du texte |
| `--no-norm` | Norme activée | Désactive Norminette |
| `--no-memory` | Mémoire activée | Désactive Valgrind ; conserve les tests d’échec malloc de Libft |
| `--no-build` | Makefile activé | Désactive les contrôles Makefile et les tests contre son archive |
| `--no-update` | Contrôle activé | Désactive la vérification de nouvelle version au démarrage |
| `--iterations N` | `500` | Nombre d’itérations des boucles pseudo-aléatoires, entier positif |
| `--seed N` | `42` | Graine pseudo-aléatoire, normalisée sur 32 bits |
| `--timeout SECONDES` | `15` | Délai par commande ou exécution, entier positif |
| `-h`, `--help` | — | Affiche l’aide |

Le timeout n’est pas une limite globale : un projet déclenche de nombreuses commandes. Les exécutions des bancs sous Valgrind bénéficient d’au moins 30 secondes chacune.

## Fonctionnalités et périmètre

### Libft 1.3 : 43 fonctions

Dans la version du sujet encodée ici, **les listes chaînées font partie des fonctions obligatoires**. `ft_lstsize` retourne `unsigned int` et les fonctions de classification doivent retourner exactement `0` ou `1`.

| Famille | Fonctions, sans le préfixe `ft_` |
| --- | --- |
| Classification et casse | `isalpha`, `isdigit`, `isalnum`, `isascii`, `isprint`, `toupper`, `tolower` |
| Mémoire | `memset`, `bzero`, `memcpy`, `memmove`, `memchr`, `memcmp`, `calloc` |
| Chaînes et conversion | `strlen`, `strlcpy`, `strlcat`, `strchr`, `strrchr`, `strncmp`, `strnstr`, `atoi`, `strdup`, `substr`, `strjoin`, `strtrim`, `split`, `itoa`, `strmapi`, `striteri` |
| Écriture sur descripteur | `putchar_fd`, `putstr_fd`, `putendl_fd`, `putnbr_fd` |
| Listes | `lstnew`, `lstadd_front`, `lstsize`, `lstlast`, `lstadd_back`, `lstdelone`, `lstclear`, `lstiter`, `lstmap` |

Les contrôles incluent :

- Présence de `Makefile`, `libft.h`, `README.md` et des 43 fichiers `ft_<fonction>.c` ; sources C et headers attendus à la racine.
- Compilation indépendante avec `-Wall -Wextra -Werror`, contrôle des signatures déclarées dans le header et liaison des dépendances disponibles.
- Cas limites, chaînes vides, tailles nulles, caractères élevés, chevauchements valides, limites numériques, listes et comparaisons avec la libc lorsque le contrat le permet.
- Exécution séparée des fonctions, avec détection des crashes et dépassements de délai.
- Contrôle des variables globales, y compris `static`, des appels externes autorisés et des auxiliaires non `static`.
- Valgrind sur les cas exécutés, dont des allocations de taille exacte pour révéler certains dépassements de lecture ou d’écriture.
- Injection des pannes de `malloc` avec le linker GNU : allocations observées sur les entrées témoins, dont un `split` de trois mots ; échec des trois allocations de nœuds de `lstmap` et vérification du nettoyage des contenus.
- Tests fonctionnels, mémoire et allocations rejoués contre la véritable `libft.a` construite par le Makefile.

### Get Next Line 1.3

Le module reconnaît les projets contenant `get_next_line.h` et teste le prototype
`char *get_next_line(int fd)` contre les sources racine `get_next_line.c` et
`get_next_line_utils.c`. Il compile avec `-Wall -Wextra -Werror`, sans définition
de `BUFFER_SIZE` puis avec les tailles 1, 42, 9999 et 10000000. Les scénarios
couvrent fichier vide, newline seul, lignes vides successives, frontières de
buffer, dernière ligne sans newline, EOF répété, stdin, fd invalide, erreur de
lecture et pipe dont l’écrivain reste ouvert après l’envoi d’une ligne. Les pannes
de `malloc` sont injectées même avec `--no-memory`, jusqu’à huit positions (arrêt
plus tôt dès qu’une position dépasse le nombre d’allocations observées); cette
couverture n’est pas exhaustive. Quand Valgrind démarre, les scénarios mémoire et
les pannes malloc effectivement injectées sont aussi rejoués avec les catégories
de fuite complètes. Un échec de précontrôle Valgrind est signalé `unavailable`.
Le contrôle des symboles autorise les auxiliaires définis dans les sources du
projet, mais vérifie les dépendances externes et les données globales. Cette suite
finie ne certifie pas tous les comportements possibles (par exemple les erreurs
de lecture transitoires ou la reprise après une panne d’allocation).

### Printf 1.1 : 13 groupes

Les groupes sont : texte littéral, `%c`, `%s`, `%p`, `%d`, `%i`, `%u`, `%x`, `%X`, `%%`, mélanges, cas aléatoires reproductibles et erreurs d’écriture (descripteur fermé, disque plein, écriture interrompue par signal).

- Comparaison du retour et de la sortie binaire exacte avec `snprintf` de la libc locale, y compris les octets NUL produits par `%c`.
- Chaînes vides, longues jusqu’à 64 Kio, UTF-8, octets élevés, limites numériques, pointeurs, appels répétés et nombreux arguments.
- Compilation des sources en sous-dossiers et des dépendances incluses dans le projet, notamment une libft embarquée.
- Vérification de `int ft_printf(const char *, ...)`, des symboles externes, des variables globales, de la norme et de la mémoire.
- Treize groupes exécutés séparément, puis rejoués contre `libftprintf.a` en mode dossier.

Le module n’impose pas de fichier principal nommé `ft_printf.c`, ni d’auxiliaires `static`. Il ne teste pas les bonus, flags, largeurs ou précisions, formats invalides, format NULL, `%s` avec NULL ou pannes de `malloc`. Le rendu des pointeurs suit la libc locale.

Le groupe erreurs d’écriture redirige la sortie vers un descripteur fermé, `/dev/full` ou un pipe plein, puis interrompt l’écriture avec `SIGALRM` : `ft_printf` doit retourner `-1` dans chacun des trois cas. Une implémentation qui relance `write` après `EINTR` est rapportée en échec par dépassement de délai, car le pipe utilisé n’est jamais vidé. Ce groupe ajoute environ une seconde par exécution.

### Makefile, README et norme

En mode dossier, les deux modules vérifient :

- Les règles `all`, `clean`, `fclean`, `re` et la cible de l’archive attendue.
- La suppression effective des objets et de l’archive, ainsi que l’absence de relink lors d’un second `make` sans modification.
- La reconstruction des objets et de l’archive après modification des sources et headers.
- Les appels à `cc` avec `-Wall -Wextra -Werror`, l’utilisation de `ar` et l’interdiction de `libtool`. Pour Libft, `-std=c99` est également rejeté par le contrôle encodé.
- Les sections Markdown `Description`, `Instructions`, `Resources` et l’attribution en première ligne du README du **projet testé** :

```markdown
*This activity has been created as part of the 42 curriculum by ton_login.*
```

Norminette est lancée si elle est disponible et si le contrôle n’est pas désactivé. Sa version installée détermine les règles effectivement appliquées.

### Limites à connaître

Une suite finie ne prouve pas la conformité de tous les comportements possibles. La qualité du README, les ressources, la déclaration d’usage de l’IA, les explications d’algorithmes, les fichiers inutilisés et les exigences subjectives demandent une relecture humaine. Les rapports n’ajoutent pas de rappel de relecture systématique.

L’analyse des symboles ne couvre pas tous les appels indirects. L’audit des outils de build passe par des intercepteurs dans le `PATH` : les commandes exécutées par chemin absolu ou via d’autres outils peuvent être signalées comme non observables.

Les compilations et le Makefile s’exécutent principalement dans une copie temporaire, puis celle-ci est supprimée. **Cette copie n’est pas un sandbox de sécurité** : les liens symboliques sont préservés et le code/Makefile s’exécute avec les droits de l’utilisateur. Utilise la moulinette sur des projets de confiance.

## Comprendre les résultats

| Statut | Signification |
| --- | --- |
| `pass` | Contrôle exécuté et réussi |
| `fail` | Erreur détectée |
| `missing` | Fichier attendu absent |
| `blocked` | Contrôle bloqué par une étape préalable impossible, par exemple une compilation ou liaison qui échoue |
| `unavailable` | Outil absent ou inutilisable, ou contrôle impossible à observer |
| `skip` | Contrôle désactivé ou non applicable à la cible |

| Code de sortie | Signification |
| --- | --- |
| `0` | Aucun `fail`, `missing`, `blocked` ou `unavailable` ; certains contrôles peuvent être désactivés |
| `1` | Au moins un de ces quatre statuts est présent |
| `2` | Erreur d’arguments, cible invalide ou erreur remontée à l’analyseur de commande |

Le rapport texte regroupe les problèmes. `--verbose` affiche les contrôles individuels et leurs journaux. Les diagnostics du compilateur et de Norminette peuvent fournir les lignes et colonnes, remappées vers les fichiers originaux.

Pour diagnostiquer un échec, commence par la **compilation et la liaison**, puis examine le **résultat fonctionnel** ; termine par les contrôles **mémoire, norme et Makefile**. Un contrôle `blocked` peut empêcher les étapes suivantes.

Exemple pédagogique, entièrement illustratif : un cas fonctionnel peut expliquer une erreur ainsi. Les textes et détails affichés varient selon le test et le rapport ; ce tableau n’est pas un format de sortie garanti.

| Étape | Exemple |
| --- | --- |
| **Essai** | `ft_memset(dst + 1, 511, 8)` |
| **Attendu** | Le pointeur de destination initial (`dst + 1`) |
| **Obtenu** | `dst + 2` |
| **Piste** | Renvoyer le pointeur de destination sans décalage. |

Pour reproduire un crash ou timeout, relance sur **la même cible** avec la graine et les itérations données par le diagnostic. Exemple de forme de commande :

```sh
moulinette /chemin/vers/libft/ft_strlen.c --seed 123 --iterations 500
```

Les reformulations pédagogiques peuvent conserver le message brut (`raw_message`) dans le rapport JSON. Les résultats mémoire correspondants aux sources et à l’archive sont regroupés dans le rapport ; les diagnostics de prototype précisent le header concerné. L’étendue des explications dépend du contrôle et du diagnostic disponibles.

Le JSON contient :

| Champ | Contenu |
| --- | --- |
| `schema_version` | `1` |
| `module` | `libft-1.3` ou `printf-1.1` |
| `summary` | Nombre de résultats par statut présent |
| `results` | Liste des contrôles individuels |

Chaque résultat contient `file`, `line`, `column`, `check`, `status` et `message`. Selon le contrôle, `diagnostics` fournit plusieurs emplacements et `raw_message` conserve le diagnostic brut. Les identifiants préfixés par `archive:` correspondent aux tests contre l’archive du Makefile.

Un code 0 signifie que les contrôles exécutés n’ont pas signalé de problème ; il ne certifie pas la conformité au sujet.

## Intégrations éditeur

Les intégrations appellent le même moteur. Configure un **chemin absolu vers un exécutable**, par exemple `/home/ton_login/.local/bin/ft-moulinette`. Un alias de shell n’est pas accessible comme exécutable depuis un éditeur.

### Neovim 0.10 ou supérieur

Ajoute le dossier `integrations/neovim` du dépôt à ton `runtimepath`, puis configure le module dans `init.lua` :

```lua
vim.opt.runtimepath:append('/chemin/vers/ft_moulinette/integrations/neovim')
require('ft_moulinette').setup({
  executable = vim.fn.expand('~/.local/bin/ft-moulinette'),
})
```

- `:Moulinette /chemin/vers/libft` : teste la cible, ou le dossier courant sans argument.
- `:MoulinetteFile` : teste le fichier ouvert.

Les buffers nommés sont sauvegardés et les problèmes alimentent la quickfix avec des gravités adaptées au statut ; un buffer sans nom est signalé au lieu d’être testé. Le module utilise `vim.system`.

### VSCode 1.85 ou supérieur

Génère le paquet local sans installer de dépendance npm :

```sh
python3 integrations/vscode/package_local.py
```

Dans VSCode, ouvre Extensions → menu `…` → **Install from VSIX**, puis sélectionne `integrations/vscode/build/ft-moulinette.vsix`.

Configure le paramètre :

```json
{
  "ftMoulinette.executable": "/home/ton_login/.local/bin/ft-moulinette"
}
```

La palette propose **Moulinette: tester le projet** et **Moulinette: tester le fichier**. Les fichiers sont sauvegardés avant l’exécution ; les résultats apparaissent dans **Problems** et le canal **Moulinette** d’**Output**. Pour développer l’extension, ouvre `integrations/vscode` et utilise la configuration F5 fournie.

### CLion

Le plugin propose les actions projet/fichier dans le menu **Tools** et une console dédiée. Il demande le chemin absolu du lanceur et le mémorise par projet.

Pour reconstruire le ZIP à partir du SDK d’un CLion installé :

```sh
python3 integrations/clion/build_local.py --clion /opt/clion
```

Le résultat est `integrations/clion/build/distributions/ft-moulinette-clion-0.3.0.zip`. Le script utilise le JDK et les JAR de l’installation indiquée ; il ne télécharge pas Gradle. La compatibilité du ZIP dépend du SDK utilisé pour le construire.

Consulte le [guide CLion](integrations/clion/README.md) pour l’installation depuis le disque et les vérifications dans l’éditeur. Les interactions graphiques des trois intégrations restent à valider dans leurs éditeurs respectifs.

## Mise à jour, partage et désinstallation

### Mettre à jour

Avec l’installation recommandée, récupère les nouvelles sources puis relance :

```sh
sh install.sh
```

Le script recopie les sources et remplace le bloc d’alias sans le dupliquer. Avec pip en mode éditable, les modifications Python du dépôt sont directement utilisées ; relance l’installation pip si les métadonnées changent.

Au démarrage, `ft-moulinette` vérifie si la branche `main` du dépôt GitHub contient des commits plus récents que la version locale. Le commit local provient du checkout Git (`git rev-parse HEAD`) ou du fichier `COMMIT` écrit par `install.sh`, et la comparaison passe par l’API GitHub : un statut « behind » signale une mise à jour disponible. La notification est alors écrite sur stderr avec la commande de mise à jour, mais uniquement si stderr est un terminal (`sys.stderr.isatty()`) : en cron, en CI ou avec stderr redirigé, le contrôle au démarrage est ignoré et aucune notification n’apparaît même si une mise à jour existe. La sortie standard, le rapport, le mode `--json`, les intégrations éditeur et le code de sortie ne changent pas.

Le contrôle est mis en cache 24 heures dans `$XDG_CACHE_HOME/ft-moulinette/update-check.json` (par défaut `~/.cache/ft-moulinette/`), y compris en cas d’échec réseau : au plus une requête par jour, aucun message en cas d’échec, et le fonctionnement hors ligne est préservé. Pour désactiver ce contrôle, utilise `--no-update` ou définis `FT_MOULINETTE_NO_UPDATE_CHECK` à une valeur non vide.

### Partager une archive

Depuis la racine du dépôt :

```sh
sh package.sh
```

Le script crée `dist/ft-moulinette.tar.gz` avec le moteur, les lanceurs, les scripts d’installation et les intégrations. Les tests de développement ne sont pas inclus. Les fichiers déjà présents dans les dossiers de build des intégrations peuvent être embarqués : reconstruis les paquets si tu souhaites les distribuer à jour.

Le destinataire peut extraire l’archive dans un nouveau dossier :

```sh
mkdir ft-moulinette
tar -xzf /chemin/vers/ft-moulinette.tar.gz -C ft-moulinette
cd ft-moulinette
sh install.sh
```

### Désinstaller

Pour l’installation par script, supprime `~/.local/bin/ft-moulinette` et `~/.local/share/ft-moulinette`, puis retire uniquement le bloc d’alias délimité `ft-moulinette` du fichier de configuration de ton shell. Ouvre ensuite un nouveau terminal. Les extensions éditeur se désinstallent séparément.

Pour pip, utilise le Python de l’environnement concerné :

```sh
.venv/bin/python -m pip uninstall ft-moulinette
```

## Dépannage

| Symptôme | Vérification ou solution |
| --- | --- |
| `moulinette: command not found` | Recharge le fichier indiqué par l’installateur ou ouvre un nouveau terminal ; teste `~/.local/bin/ft-moulinette --help` |
| L’éditeur ne trouve pas le programme | Utilise un chemin absolu, sans alias ni `~` non développé |
| Valgrind/Norminette `unavailable` | Vérifie leur présence dans le `PATH` de l’éditeur ou du terminal ; installe l’outil, ou désactive explicitement le contrôle concerné |
| Valgrind installé mais inutilisable | Relance avec `--verbose` pour lire le diagnostic de démarrage |
| Mauvais module détecté | Ajoute `--project libft` ou `--project printf` et cible le dossier du projet concerné |
| Liaison `blocked` | Lis le journal détaillé, vérifie les fichiers de dépendances et les déclarations dans le header |
| Timeout sur une commande lente | Augmente `--timeout`, par exemple `--timeout 60` ; vérifie aussi les boucles infinies |
| Audit Makefile non observable | Vérifie que les outils sont invoqués via le `PATH`, avec les noms reconnus `cc`, `gcc`, `clang`, `ar`, `libtool` |
| Shell non pris en charge par l’installateur | Utilise le lanceur du dépôt ou l’installation pip ; les alias automatiques nécessitent Bash ou Zsh |

## Développement

La carte des modules, les règles de modification et l’état d’avancement figurent dans [AGENT.md](AGENT.md).

Depuis la racine du dépôt :

```sh
python3 -m unittest discover -s tests -v
node --check integrations/vscode/extension.js
sh -n install.sh package.sh
```

La suite utilise `unittest`, compile des programmes C temporaires et couvre notamment Libft, Printf, Get Next Line, les références, les mutations, les diagnostics, le JSON, les archives et les reconstructions Makefile. **Validation du 26 novembre 2026 :** `python3 -m unittest discover -s tests -v` a réussi (75 tests, 0 échec, 0 ignoré, 176,392 s). La sélection GNL a exécuté 13 tests réussis en 119,392 s; la sélection Printf a exécuté 13 tests réussis en 20,719 s. `node --check integrations/vscode/extension.js`, `sh -n install.sh package.sh` et `valgrind --quiet /bin/true` ont également réussi ; les tests réels de fuite et de dépassement mémoire ont passé. Python 3.10 n’a pas été exécuté (Python 3.14 était disponible). Seul un smoke test Neovim headless est validé ; les interfaces graphiques Neovim, VSCode et CLion ne l’ont pas été. Aucun artefact ou plugin n’a été reconstruit. Voir [AGENT.md](AGENT.md) pour les contrats et détails techniques.

Les archives générées, environnements virtuels, caches et journaux sont des artefacts locaux ignorés par Git. Leur présence ne garantit pas qu’ils correspondent aux dernières sources.
