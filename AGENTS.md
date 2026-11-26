# Repères pour les agents

- Lire [AGENT.md](AGENT.md) pour le guide détaillé et [README.md](README.md) pour l’installation et l’utilisation. Ce fichier est un complément bref, pas un remplacement.
- Les bilans de validation datés dans `AGENT.md` décrivent l’environnement à cette date, pas l’état actuel : relancer les contrôles pertinents.

## Projet et précautions

- Outil local Libft 1.3 / Printf 1.1, Python 3.10+, bibliothèque standard, Linux et outils GNU.
- Les projets C et Makefiles exécutent du code avec les droits de l’utilisateur. Les copies temporaires préservent les liens symboliques : utiliser uniquement des fixtures de confiance.
- Ne pas lancer `install.sh` sur le compte réel pour valider : les tests d’installation utilisent un HOME temporaire.
- Ne pas régénérer archives ou plugins pour une simple modification de documentation.

## Contrats à préserver

- `FUNCTIONS`, `CASES` et `PROTOTYPES` restent cohérents : 43 fonctions Libft obligatoires, listes incluses.
- `ft_lstsize` retourne `unsigned int`; les fonctions `is*` attendues retournent exactement 0 ou 1.
- En mode fichier Libft, les contrôles de compilation/symboles portent sur la source cible, mais les dépendances restent compilées; en mode fichier Printf, tous les groupes `ft_printf` sont testés.
- `--no-memory` désactive Valgrind, pas les scénarios d’échec d’allocation malloc.
- Les consommateurs VSCode et Neovim utilisent le JSON CLI : conserver son schéma, les chemins originaux et la distinction `skip`, `unavailable`, `blocked` et `fail`.
- Un contrôle indisponible ou désactivé n’est pas une réussite. Ne pas confondre objets compilés individuellement et contrôle de la vraie archive.

## Vérifications depuis la racine

```sh
python3 -m unittest discover -s tests -v
python3 -m unittest discover -s tests -p 'test_printf.py' -v
node --check integrations/vscode/extension.js
sh -n install.sh package.sh
```

- Les tests importent aussi des modules frères (p. ex. `test_harnesses`); `discover -s tests` ajoute ce dossier au contexte d’import. `-p` sélectionne un fichier tout en le conservant.
- Si les contrôles mémoire échouent, vérifier d’abord le démarrage de Valgrind avec `valgrind --quiet /bin/true` : sa présence ne garantit pas qu’il fonctionne.
