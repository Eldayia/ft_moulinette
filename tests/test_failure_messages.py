import unittest
from ft_moulinette.explain import explain
from ft_moulinette.cases import CASES, PRELUDE, LSTMAP_FAILURE


class FailureMessageTests(unittest.TestCase):
    def test_no_opaque_harness_assertions(self):
        for name, source in {**CASES, 'helpers': PRELUDE, 'malloc': LSTMAP_FAILURE}.items():
            with self.subTest(name=name):
                self.assertNotRegex(source, r'\bassert\s*\(')

    def test_external_reports(self):
        cases = [
            ('archive:link', "undefined reference to `ft_strlen'", ('libft.a', 'ft_strlen')),
            ('memory', 'Invalid read of size 1\n at 0x1: ft_strlen (ft_strlen.c:6)\n Address is 0 bytes after a block of size 3', ('Lecture','indice 3','ft_strlen.c:6')),
            ('archive:allocation:2','8 bytes in 1 blocks are definitely lost', ('Fuite','8 octet')),
            ('commands','make: *** No rule to make target all', ('make all','No rule')),
            ('prototype','test.c:2: error: conflicting types', ('libft.h','paramètres')),
        ]
        for check, raw, words in cases:
            with self.subTest(check=check):
                message=explain(check,'fail',raw,[])
                for word in words: self.assertIn(word,message)

    def test_allocation_site_is_not_the_invalid_read_site(self):
        raw = ("Invalid read of size 1\n"
               "==1== at 0x1: compare_text (test.c:30)\n"
               "==1== Address 0x123 is 0 bytes after a block of size 3 alloc'd\n"
               "==1== at 0x2: malloc (malloc.c:10)\n"
               "==1== by 0x3: ft_substr (ft_substr.c:23)\n")
        message = explain('memory', 'fail', raw, [])
        self.assertIn('Lecture', message)
        self.assertNotIn('ft_substr.c:23', message)

    def test_printf_module_uses_printf_archive_and_header(self):
        self.assertIn('libftprintf.a', explain(
            'archive:link', 'fail', "undefined reference to `ft_printf'", [], module='printf'))
        self.assertIn('ft_printf.h', explain(
            'prototype', 'fail', 'ft_printf.c:2: error: conflicting types', [], module='printf'))

    def test_memory_group_is_explained_for_both_archives(self):
        raw = '8 bytes in 1 blocks are definitely lost'
        for check in ('memory:format_s', 'archive:memory:format_s'):
            with self.subTest(check=check):
                self.assertIn('Fuite', explain(check, 'fail', raw, []))

    def test_reproduction_context_survives_signal_and_timeout(self):
        raw = ('SIGSEGV\nÉchec de ft_strlen (seed=-17, iterations=4)\n'
               'Reproduire : ft-moulinette --seed -17\n')
        for failure in ('SIGSEGV', 'Délai dépassé'):
            message = explain('functional:strlen', 'fail', failure + raw[7:], [])
            self.assertIn('Échec de ft_strlen (seed=-17, iterations=4)', message)
            self.assertIn('Reproduire : ft-moulinette --seed -17', message)

    def test_malformed_function_context_never_raises(self):
        for raw in ('Échec de ft_', 'Échec de ft_strlen', 'Échec de ft_ (seed=x)'):
            with self.subTest(raw=raw):
                self.assertIsInstance(explain('functional:strlen', 'fail', 'SIGSEGV\n'+raw, []), str)

    def test_allocation_baseline_distinguishes_compile_block(self):
        blocked = explain('allocation:baseline', 'blocked', 'compile failed', [])
        failed = explain('allocation:baseline', 'fail', 'test returned nonzero', [])
        self.assertIn('banc témoin', blocked)
        self.assertIn('témoin', failed)
        self.assertNotEqual(blocked, failed)
        self.assertNotIn('compiler', blocked)

    def test_allocation_baseline_signal_is_not_an_injected_failure(self):
        message = explain('allocation:baseline', 'fail', 'SIGSEGV', [])
        self.assertIn('banc témoin', message)
        self.assertNotIn('malloc numéro baseline', message)

    def test_make_target_and_memory_tool_messages(self):
        for check, target in (('make:clean', 'clean'), ('make:re', 're')):
            with self.subTest(check=check):
                self.assertIn('make '+target, explain(check, 'fail', 'Error 1', []))
        self.assertIn('make all', explain('commands', 'fail', 'No rule to make target all', []))
        raw = 'Valgrind ne peut pas démarrer. Les contrôles mémoire n’ont pas été exécutés.'
        self.assertEqual(explain('memory:tool', 'unavailable', raw, []), raw)
