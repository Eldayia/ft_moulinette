import contextlib
import io
import json
import subprocess
import sys
import unittest
from unittest.mock import patch

from ft_moulinette import __main__ as cli


class CliTests(unittest.TestCase):
    def get_help(self):
        result = subprocess.run(
            [sys.executable, '-m', 'ft_moulinette', '--help'],
            capture_output=True, text=True
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, '')
        return result.stdout

    def invoke(self, argv, rows=None, subject='libft'):
        output = io.StringIO()
        with patch.object(sys, 'argv', ['ft-moulinette', *argv]), \
                patch.object(cli, 'run', return_value=rows or []) as run, \
                patch.object(cli, 'detect_project', return_value=subject) as detect, \
                contextlib.redirect_stdout(output):
            code = cli.main()
        return code, output.getvalue(), run, detect

    def test_help_documents_target_and_all_public_options(self):
        help_text = self.get_help()
        for phrase in (
            'dossier ou fichier .c/.h', 'dossier courant',
            '--project', '--verbose', '--json', '--no-norm', '--no-memory',
            '--no-build', '--iterations', '--seed', '--timeout',
            'Valgrind', 'malloc', 'Makefile', 'compilation et tests conservés',
            'boucles pseudo-aléatoires', 'pas le nombre total de tests',
            'schéma 1', 'sans sortie texte',
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, help_text)
        self.assertNotIn('--reviewed', help_text)

    def test_help_does_not_run_or_detect_project(self):
        with patch.object(sys, 'argv', ['ft-moulinette', '--help']), \
                patch.object(cli, 'run') as run, \
                patch.object(cli, 'detect_project') as detect, \
                contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(SystemExit) as raised:
                cli.main()
        self.assertEqual(raised.exception.code, 0)
        run.assert_not_called()
        detect.assert_not_called()

    def test_defaults_and_flags_passed_to_runner(self):
        code, _, run, _ = self.invoke(['.'])
        self.assertEqual(code, 0)
        run.assert_called_once_with('.', True, True, 500, 42, 15, True, 'auto')
        code, _, run, _ = self.invoke([
            'src/ft_strlen.c', '--project', 'libft', '--verbose', '--json',
            '--no-norm', '--no-memory', '--no-build', '--iterations', '7',
            '--seed', '19', '--timeout', '3',
        ])
        self.assertEqual(code, 0)
        run.assert_called_once_with('src/ft_strlen.c', False, False, 7, 19, 3, False, 'libft')

    def test_nonpositive_numeric_values_exit_2_without_running(self):
        for option, value in (('--iterations', '0'), ('--iterations', '-2'),
                              ('--timeout', '0'), ('--timeout', '-1')):
            with self.subTest(option=option, value=value):
                errors = io.StringIO()
                with patch.object(sys, 'argv', ['ft-moulinette', '.', option, value]), \
                        patch.object(cli, 'run') as run, \
                        contextlib.redirect_stderr(errors):
                    with self.assertRaises(SystemExit) as raised:
                        cli.main()
                self.assertEqual(raised.exception.code, 2)
                self.assertIn(option, errors.getvalue())
                self.assertIn(value, errors.getvalue())
                run.assert_not_called()

    def test_json_schema_is_exclusive_and_preserves_failure_status(self):
        rows = [
            dict(file='a.c', line=1, column=1, check='compile', status='fail', message='bad'),
            dict(file='b.c', line=2, column=1, check='norm', status='unavailable', message='missing tool'),
        ]
        code, output, run, detect = self.invoke(['.', '--json'], rows)
        self.assertEqual(code, 1)
        run.assert_called_once()
        detect.assert_called_once_with('.', 'auto')
        data = json.loads(output)
        self.assertEqual(set(data), {'schema_version', 'module', 'summary', 'results'})
        self.assertEqual(data['schema_version'], 1)
        self.assertEqual(data['module'], 'libft-1.3')
        self.assertEqual(data['summary'], {'fail': 1, 'unavailable': 1})
        self.assertEqual(data['results'], rows)
        self.assertNotIn('Résultat', output)

    def test_json_module_uses_requested_printf_subject(self):
        code, output, _, _ = self.invoke(
            ['project', '--project', 'printf', '--json'], subject='printf'
        )
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output)['module'], 'printf-1.1')

    def test_exit_code_for_statuses(self):
        for status, expected in (('fail', 1), ('missing', 1), ('blocked', 1),
                                 ('unavailable', 1), ('skip', 0), ('pass', 0)):
            with self.subTest(status=status):
                row = dict(file='x.c', line=None, column=None, check='x',
                           status=status, message='message')
                code, _, _, _ = self.invoke(['.'], [row])
                self.assertEqual(code, expected)


if __name__ == '__main__':
    unittest.main()
