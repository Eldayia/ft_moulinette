import tempfile
import unittest
import json
import subprocess
import sys
import shutil
from unittest import mock
from pathlib import Path

from ft_moulinette.engine import detect_project, run


REFERENCE = r'''#include "get_next_line.h"
#include <stdlib.h>
#include <unistd.h>
extern int gnl_helper(void);
char *get_next_line(int fd)
{
    static char *pending;
    char *line;
    char *next;
    char buf[BUFFER_SIZE];
    size_t n = 0, i;
    ssize_t r;
    if (gnl_helper() < 0) return NULL;
    n = 0;
    while (pending && pending[n]) ++n;
    while (1) {
        for (i = 0; pending && pending[i] && pending[i] != '\n'; ++i) {}
        if (pending && pending[i] == '\n') break;
        r = read(fd, buf, sizeof(buf));
        if (r <= 0) break;
        next = malloc(n + (size_t)r + 1);
        if (!next) { free(pending); pending = NULL; return NULL; }
        for (i = 0; i < n; ++i) next[i] = pending[i];
        free(pending);
        pending = next;
        for (i = 0; i < (size_t)r; ++i) pending[n+i] = buf[i];
        n += (size_t)r; pending[n] = 0;
    }
    if (!pending || !*pending) return NULL;
    for (i = 0; pending[i] && pending[i] != '\n'; ++i) {}
    if (pending[i] == '\n') ++i;
    line = malloc(i + 1);
    if (!line) return NULL;
    for (n = 0; n < i; ++n) line[n] = pending[n];
    line[i] = 0;
    n = 0;
    while (pending[i+n]) ++n;
    for (size_t j = 0; j <= n; ++j) pending[j] = pending[i+j];
    if (!*pending) { free(pending); pending = NULL; }
    return line;
}
'''


class GNLTests(unittest.TestCase):
    def project(self, source=REFERENCE):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        (root / 'get_next_line.h').write_text(
            '#ifndef GNL_H\n#define GNL_H\n#include <stdlib.h>\n'
            '#include <unistd.h>\n#ifndef BUFFER_SIZE\n#define BUFFER_SIZE 42\n#endif\n'
            'char *get_next_line(int fd);\n#endif\n')
        (root / 'get_next_line.c').write_text(source)
        (root / 'get_next_line_utils.c').write_text('int gnl_helper(void) { return (0); }\n')
        header = root / 'get_next_line.h'
        header.write_text(header.read_text().replace(
            'char *get_next_line(int fd);',
            'char *get_next_line(int fd);\nint gnl_helper(void);'))
        return root

    def test_detection_and_override(self):
        root = self.project()
        self.assertEqual(detect_project(root), 'gnl')
        self.assertEqual(detect_project(root, 'gnl'), 'gnl')

    def test_real_sources_compile_and_run_multiple_sizes(self):
        rows = run(self.project(), norm=False, memory=False, timeout=5, build=False, subject='gnl')
        checks = [row for row in rows if row['check'].startswith('functional:')]
        self.assertTrue(any(row['check'] == 'functional:default:lines_and_boundaries' and row['status'] == 'pass'
                            for row in checks), checks)
        self.assertTrue(all(row['status'] == 'pass' for row in checks), checks)
        self.assertTrue(all(row['status'] == 'pass' for row in rows
                            if row['check'] in ('compile', 'symbols', 'prototype')), rows)
        allocations = [row for row in rows if row['check'].startswith('allocation:')]
        self.assertTrue(allocations, rows)
        self.assertTrue(any(row['check'] == 'memory' and row['status'] == 'skip' for row in rows))

    def test_null_mutation_is_rejected(self):
        bad = '#include "get_next_line.h"\nchar *get_next_line(int fd) { (void)fd; return NULL; }\n'
        rows = run(self.project(bad), norm=False, memory=False, timeout=5, build=False, subject='gnl')
        checks = [row for row in rows if row['check'].startswith('functional:')]
        self.assertTrue(checks)
        self.assertTrue(any(row['check'] == 'functional:default:lines_and_boundaries' and row['status'] == 'fail'
                            for row in checks), checks)

    def test_crash_and_timeout_are_reported(self):
        crash = '#include "get_next_line.h"\nchar *get_next_line(int fd) { (void)fd; *(volatile int *)0 = 1; return 0; }\n'
        rows = run(self.project(crash), norm=False, memory=False, timeout=3, build=False, subject='gnl')
        self.assertTrue(any(row['check'] == 'functional:default:lines_and_boundaries' and row['status'] == 'fail'
                            for row in rows))
        hang = '#include "get_next_line.h"\nchar *get_next_line(int fd) { (void)fd; for (;;) {} }\n'
        rows = run(self.project(hang), norm=False, memory=False, timeout=1, build=False, subject='gnl')
        self.assertTrue(any(row['check'] == 'functional:default:lines_and_boundaries' and row['status'] == 'fail'
                            and 'Délai dépassé' in row['message'] for row in rows))

    def test_missing_declared_sources_are_reported(self):
        root = self.project()
        (root / 'get_next_line_utils.c').unlink()
        rows = run(root, norm=False, memory=False, timeout=5, build=False, subject='gnl')
        self.assertTrue(any(row['check'] == 'presence' and row['status'] == 'missing' for row in rows))

    def test_wrong_prototype_is_rejected(self):
        root = self.project()
        header = root / 'get_next_line.h'
        header.write_text(header.read_text().replace(
            'char *get_next_line(int fd);', 'int get_next_line(int fd, char **line);'))
        rows = run(root, norm=False, memory=False, timeout=5, build=False, subject='gnl')
        self.assertTrue(any(row['check'] == 'prototype' and row['status'] == 'fail'
                            for row in rows), rows)
        compile_rows = [row for row in rows if row['check'] == 'compile']
        self.assertTrue(any(d['file'] == str(root / 'get_next_line.c')
                            for row in compile_rows for d in row.get('diagnostics', [])), rows)

    def test_old_style_prototype_is_rejected_and_diagnostics_are_original(self):
        root = self.project()
        header = root / 'get_next_line.h'
        header.write_text(header.read_text().replace(
            'char *get_next_line(int fd);', 'char *get_next_line();'))
        from ft_moulinette import engine
        real_execute = engine.execute
        prototype_command = []

        def observe_prototype(args, cwd, timeout=15):
            if any('gnl_prototype_check.c' in str(arg) for arg in args):
                prototype_command.extend(args)
            return real_execute(args, cwd, timeout)

        with mock.patch('ft_moulinette.engine.execute', side_effect=observe_prototype):
            rows = run(root, norm=False, memory=False, timeout=5, build=False, subject='gnl')
        prototype = next(row for row in rows if row['check'] == 'prototype')
        self.assertEqual(prototype['status'], 'fail', rows)
        self.assertIn('-Wstrict-prototypes', prototype_command)
        self.assertNotIn('/ft-moulinette-gnl-', prototype['message'], prototype)

    def test_unusable_valgrind_is_unavailable_not_student_failure(self):
        root = self.project()
        from ft_moulinette import engine
        real_execute = engine.execute

        def broken_preflight(args, cwd, timeout=15):
            if args[:3] == ['valgrind', '--quiet', '/bin/true']:
                return 99, 'simulated Valgrind startup failure'
            return real_execute(args, cwd, timeout)

        with mock.patch('ft_moulinette.engine.execute', side_effect=broken_preflight):
            rows = run(root, norm=False, memory=True, timeout=5, build=False, subject='gnl')
        self.assertTrue(any(row['check'] == 'memory:tool' and row['status'] == 'unavailable'
                            for row in rows), rows)
        self.assertFalse(any(row['check'].startswith('memory:default:') for row in rows), rows)
        self.assertTrue(any(row['check'] == 'allocation:default:1' for row in rows), rows)

    @unittest.skipUnless(shutil.which('valgrind'), 'Valgrind absent')
    def test_malloc_failure_leak_is_replayed_under_valgrind(self):
        leak = ('#include "get_next_line.h"\n#include <stdlib.h>\n'
                'char *get_next_line(int fd) { char *p, *q; (void)fd; '
                'p = malloc(8); if (!p) return NULL; q = malloc(8); '
                'if (!q) return NULL; free(q); return p; }\n')
        rows = run(self.project(leak), norm=False, memory=True, timeout=10,
                   build=False, subject='gnl')
        self.assertTrue(any(row['check'] == 'memory:allocation:default:2'
                            and row['status'] == 'fail' for row in rows), rows)

    @unittest.skipUnless(shutil.which('valgrind'), 'Valgrind absent')
    def test_recovered_malloc_failure_is_replayed_and_probe_stops_at_first_unreached(self):
        recovery = ('#include "get_next_line.h"\n#include <stdlib.h>\n'
                    'char *get_next_line(int fd) { char *p; (void)fd; p = malloc(1); '
                    'if (!p) p = malloc(2); if (p) p[0] = 0; return p; }\n')
        rows = run(self.project(recovery), norm=False, memory=True, timeout=10,
                   build=False, subject='gnl')
        self.assertTrue(any(row['check'] == 'allocation:default:1' and row['status'] == 'pass'
                            and 'MALLOC_FAILURE_INJECTED' in row['message'] for row in rows), rows)
        self.assertTrue(any(row['check'] == 'memory:allocation:default:1'
                            and row['status'] == 'pass' for row in rows), rows)
        self.assertFalse(any(row['check'] == 'allocation:default:2' for row in rows), rows)
        self.assertFalse(any(row['check'] == 'memory:allocation:default:2' for row in rows), rows)

    def test_file_scope_static_data_is_rejected(self):
        bad = ('#include "get_next_line.h"\nstatic int state;\n'
               'char *get_next_line(int fd) { state = fd; return NULL; }\n')
        rows = run(self.project(bad), norm=False, memory=False, timeout=5,
                   build=False, subject='gnl')
        self.assertTrue(any(row['check'] == 'symbols' and row['status'] == 'fail'
                            and 'Variable globale' in row['message'] for row in rows), rows)

    def test_pipe_reader_waiting_for_eof_times_out(self):
        bad = ('#include "get_next_line.h"\n#include <unistd.h>\n'
               'char *get_next_line(int fd) { char c; while (read(fd, &c, 1) > 0) {} return NULL; }\n')
        rows = run(self.project(bad), norm=False, memory=False, timeout=1,
                   build=False, subject='gnl')
        self.assertTrue(any(row['check'] == 'functional:default:pipe-open-writer'
                            and row['status'] == 'fail' and 'Délai dépassé' in row['message']
                            for row in rows), rows)

    @unittest.skipUnless(shutil.which('valgrind'), 'Valgrind absent')
    def test_valgrind_reports_definite_leak(self):
        leak = ('#include "get_next_line.h"\n#include <stdlib.h>\n'
                'char *get_next_line(int fd) { char *p; (void)fd; p = malloc(16); '
                '(void)p; return NULL; }\n')
        rows = run(self.project(leak), norm=False, memory=True, timeout=10,
                   build=False, subject='gnl')
        self.assertTrue(any(row['check'] == 'memory:default:empty' and row['status'] == 'fail'
                            for row in rows), rows)

    def test_cli_json_module(self):
        root = self.project()
        proc = subprocess.run([sys.executable, '-m', 'ft_moulinette', str(root),
                               '--project', 'gnl', '--no-norm', '--no-memory',
                               '--no-build', '--json'], capture_output=True, text=True)
        payload = json.loads(proc.stdout)
        self.assertEqual(payload['schema_version'], 1)
        self.assertEqual(payload['module'], 'gnl-1.3')


if __name__ == '__main__':
    unittest.main()
