import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from ft_moulinette.report import render


class ReportTests(unittest.TestCase):
    def test_memory_groups_and_subject_archive_names(self):
        with TemporaryDirectory() as directory:
            rows = [
                dict(file=str(Path(directory)/'ft_calloc.c'), line=1, status='fail',
                     check='memory:calloc', message='Invalid write of size 1\n==1== at f (ft_calloc.c:1)\n==1== Address is 0 bytes after a block of size 4'),
                dict(file=str(Path(directory)/'ft_printf.c'), line=1, status='fail',
                     check='archive:memory:format_s', message='8 bytes in 1 blocks are definitely lost'),
            ]
            output = render(rows, directory, subject='printf')
        self.assertIn('Fuite de mémoire', output)
        self.assertIn('libftprintf.a', output)
        self.assertNotIn('libft.a', output)

    def test_printf_rebuild_header_and_reproduction_context_are_visible(self):
        with TemporaryDirectory() as directory:
            rows = [
                dict(file=str(Path(directory)/'Makefile'), line=1, status='fail',
                     check='rebuild:ft_printf.h', message='make output'),
                dict(file=str(Path(directory)/'ft_printf.c'), line=1, status='fail',
                     check='functional:printf', message=(
                         'SIGSEGV — contrôle interrompu.\n'
                         'Échec de ft_printf (seed=-3, iterations=7)\n'
                         'Reproduire : --seed -3 --iterations 7')),
            ]
            output = render(rows, directory, subject='printf')
        self.assertIn('%.o:', output)
        self.assertIn('%.c ft_printf.h', output)
        self.assertIn('Échec de ft_printf (seed=-3, iterations=7)', output)
        self.assertIn('Reproduire : --seed -3 --iterations 7', output)

    def test_missing_files_are_problems(self):
        with TemporaryDirectory() as directory:
            row = dict(file=str(Path(directory) / 'libft.h'), line=1,
                       status='missing', check='presence', message='Fichier attendu absent')
            output = render([row], directory)
        self.assertIn('1 point à examiner', output)
        self.assertIn('1 manquant', output)
        self.assertIn('libft.h', output)
        self.assertNotIn('Aucun problème', output)

    def test_singular_status_and_external_diagnostic(self):
        with TemporaryDirectory() as directory:
            row = dict(file='/outside/header.h', line=2, status='fail',
                       check='compile', message='Erreur dans un header externe')
            output = render([row], directory, verbose=True)
        self.assertIn('1 en échec', output)
        self.assertIn('/outside/header.h', output)
