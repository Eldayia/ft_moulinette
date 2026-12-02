import argparse
import json
from collections import Counter
from pathlib import Path
from .engine import run, detect_project
from .report import render
from . import update


def main():
    p = argparse.ArgumentParser(
        prog='ft-moulinette',
        description='Moulinette locale pour Libft 1.3 (43 fonctions), Printf 1.1 et Get Next Line 1.3 de 42.',
        epilog='''
Exemples :
  # Tester le dossier courant
  ft-moulinette .

  # Choisir explicitement le sujet Printf
  ft-moulinette /chemin/vers/mon-projet --project printf

  # Tester un fichier en développement
  ft-moulinette /chemin/vers/projet/ft_strlen.c

  # Voir les détails de chaque contrôle
  ft-moulinette /chemin/vers/projet --verbose

  # Exporter un rapport JSON (schéma 1, sans sortie texte)
  ft-moulinette /chemin/vers/projet --json

  # Désactiver Valgrind ; conserver les scénarios d’échec malloc de Libft
  ft-moulinette /chemin/vers/projet --no-memory

  # Désactiver les contrôles Makefile/archive (compilation et tests conservés)
  ft-moulinette /chemin/vers/projet --no-build

  # Désactiver Norminette
  ft-moulinette /chemin/vers/projet --no-norm

  # Désactiver le contrôle de mise à jour au démarrage
  ft-moulinette /chemin/vers/projet --no-update

  # Reproduire un échec avec itérations et graine
  ft-moulinette /chemin/vers/projet --iterations 500 --seed 42

  # Utiliser un timeout personnalisé (secondes)
  ft-moulinette /chemin/vers/projet --timeout 15

  # Un code 0 signifie que les contrôles exécutés n’ont pas signalé de problème.
''',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    p.add_argument('--project', choices=('auto', 'libft', 'printf', 'gnl'), default='auto',
                   help='Sujet à tester (auto, libft, printf ou gnl).')
    p.add_argument('target', nargs='?', default='.', metavar='CIBLE',
                   help='Projet à tester (dossier ou fichier .c/.h, par défaut : le dossier courant).')
    p.add_argument('-v', '--verbose', action='store_true',
                   help='Afficher chaque contrôle et son journal.')
    p.add_argument('--reviewed', action='append', choices=('readme', 'project', 'all'),
                   default=[], help=argparse.SUPPRESS)
    p.add_argument('--json', action='store_true',
                   help='Afficher les résultats en JSON (hors texte).')
    p.add_argument('--no-norm', action='store_true',
                   help='Désactiver Norminette.')
    p.add_argument('--no-memory', action='store_true',
                   help='Désactiver Valgrind ; conserver les scénarios d’échec malloc de Libft.')
    p.add_argument('--no-build', action='store_true',
                   help='Désactiver les contrôles Makefile/archive (compilation et tests conservés).')
    p.add_argument('--no-update', action='store_true',
                   help='Désactiver le contrôle de mise à jour au démarrage.')
    p.add_argument('--iterations', type=int, default=500,
                    help='Nombre de boucles pseudo-aléatoires des tests fonctionnels, pas le nombre total de tests (par défaut : 500).')
    p.add_argument('--seed', type=int, default=42,
                   help='Graine aléatoire pour la reproductibilité (valeur par défaut : 42).')
    p.add_argument('--timeout', type=int, default=15,
                   help='Délai maximum par commande (secondes, valeur par défaut : 15).')
    args = p.parse_args()
    if args.iterations < 1:
        p.error('--iterations doit être strictement positif (valeur fournie : {})'.format(args.iterations))
    if args.timeout < 1:
        p.error('--timeout doit être strictement positif (valeur fournie : {})'.format(args.timeout))
    try:
        rows = run(
            args.target,
            not args.no_norm,
            not args.no_memory,
            args.iterations,
            args.seed,
            args.timeout,
            not args.no_build,
            args.project
        )
    except (ValueError, OSError) as exc:
        p.error(str(exc))
    for row in rows:
        if row['status'] != 'manual' or row['check'] != 'review':
            continue
        category = 'readme' if Path(row['file']).name == 'README.md' else 'project'
        if 'all' in args.reviewed or category in args.reviewed:
            row['status'] = 'reviewed'
            row['message'] = 'Relecture déclarée effectuée par l’utilisateur. ' + row['message']
    counts = dict(Counter(r['status'] for r in rows))
    subject = detect_project(args.target, args.project)
    if args.json:
        print(json.dumps(
            dict(
                schema_version=1,
                module={'printf': 'printf-1.1', 'gnl': 'gnl-1.3'}.get(subject, 'libft-1.3'),
                summary=counts,
                results=rows
            ),
            ensure_ascii=False,
            indent=2
        ))
    else:
        print(render(rows, args.target, args.verbose, subject))
    update.maybe_notify(disabled=args.no_update, json_mode=args.json)
    return 1 if any(r['status'] in ('fail', 'missing', 'blocked', 'unavailable') for r in rows) else 0

if __name__=='__main__': raise SystemExit(main())
