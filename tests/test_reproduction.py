import tempfile
import unittest
from pathlib import Path

from ft_moulinette.engine import run


class ReproductionTests(unittest.TestCase):
    def fixture(self, body):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        (root / 'libft.h').write_text(
            '#include <stddef.h>\nsize_t ft_strlen(const char *s);\n'
        )
        (root / 'ft_strlen.c').write_text('#include "libft.h"\n' + body)
        return root

    def assert_reproduction_context(self, result, seed, iterations):
        visible = result['message'] + '\n' + result.get('raw_message', '')
        self.assertIn('ft_strlen', visible)
        self.assertIn(f'seed={seed}', visible)
        self.assertIn(f'iterations={iterations}', visible)
        self.assertIn('même cible', visible)
        self.assertIn(
            f'Reproduire : --seed {seed} --iterations {iterations}', visible
        )
        self.assertTrue(
            visible.startswith('SIGSEGV') or visible.startswith('Délai dépassé')
        )

    def test_crash_has_reproduction_context(self):
        root = self.fixture(
            '#include <signal.h>\n'
            'size_t ft_strlen(const char *s){(void)s;raise(SIGSEGV);return 0;}'
        )
        result = next(
            row for row in run(root / 'ft_strlen.c', False, False, 17, 123, 2, False)
            if row['check'] == 'functional'
        )
        self.assertEqual(result['status'], 'fail')
        self.assert_reproduction_context(result, 123, 17)

    def test_timeout_has_reproduction_context(self):
        root = self.fixture(
            'size_t ft_strlen(const char *s){(void)s;while(1){}return 0;}'
        )
        result = next(
            row for row in run(root / 'ft_strlen.c', False, False, 19, 456, 1, False)
            if row['check'] == 'functional'
        )
        self.assertEqual(result['status'], 'fail')
        self.assert_reproduction_context(result, 456, 19)


if __name__ == '__main__':
    unittest.main()
