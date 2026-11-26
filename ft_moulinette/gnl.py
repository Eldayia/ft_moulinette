"""Get Next Line 1.3 checks against the student's actual sources."""
import re
import shutil
import tempfile
from pathlib import Path

from .diagnostics import locations


def project_root(target):
    target = Path(target).resolve()
    if target.is_dir():
        return target
    return next((parent for parent in target.parents
                 if (parent / 'get_next_line.h').is_file()), target.parent)


HARNESS = r'''
#include "get_next_line.h"
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>
#include <sys/wait.h>
#include <unistd.h>

static int malloc_calls;
static int fail_malloc_at;
static int malloc_failure_injected;
void *__real_malloc(size_t);
void *__wrap_malloc(size_t size) {
    ++malloc_calls;
    if (fail_malloc_at && malloc_calls == fail_malloc_at) {
        malloc_failure_injected = 1;
        (void)write(STDOUT_FILENO, "MALLOC_FAILURE_INJECTED\n", 24);
        return NULL;
    }
    return __real_malloc(size);
}

static int check_line(const char *line, const char *spec) {
    size_t i, length;
    if (!line || !spec) return 0;
    if (spec[0] == 'A' && spec[1] == ':') {
        length = (size_t)strtoul(spec + 2, NULL, 10);
        if (strlen(line) != length + 1 || line[length] != '\n') return 0;
        for (i = 0; i < length; ++i) if (line[i] != 'A') return 0;
        return 1;
    }
    if (spec[0] == 'N' && spec[1] == ':') {
        length = (size_t)strtoul(spec + 2, NULL, 10);
        if (strlen(line) != length) return 0;
        for (i = 0; i < length; ++i) if (line[i] != 'A') return 0;
        return 1;
    }
    return strcmp(line, spec + 2) == 0;
}

static int consume(int fd, int argc, char **argv, int first) {
    int i;
    char *line;
    for (i = first; i < argc; ++i) {
        line = get_next_line(fd);
        if (!check_line(line, argv[i])) { free(line); return 20 + i; }
        free(line);
    }
    line = get_next_line(fd);
    if (line) { free(line); return 70; }
    line = get_next_line(fd);
    if (line) { free(line); return 71; }
    return 0;
}

int main(int argc, char **argv) {
    int fd, p[2], ack[2], status;
    pid_t child;
    char token;
    char *line;
    { struct rlimit limit = {RLIM_INFINITY, RLIM_INFINITY}; (void)setrlimit(RLIMIT_STACK, &limit); }
    if (argc < 2) return 2;
    if (!strcmp(argv[1], "alloc")) {
        if (argc != 4) return 2;
        fail_malloc_at = atoi(argv[2]);
        fd = open(argv[3], O_RDONLY);
        if (fd < 0) return 10;
        line = get_next_line(fd);
        close(fd);
        free(line);
        printf("ALLOC_RESULT %d %d\n", malloc_calls, malloc_failure_injected);
        return 0;
    }
    if (!strcmp(argv[1], "pipe")) {
        if (pipe(p) || pipe(ack)) return 11;
        child = fork();
        if (child < 0) return 12;
        if (!child) {
            close(p[0]); close(ack[1]);
            if (write(p[1], "pipe line\n", 10) != 10) _exit(13);
            if (read(ack[0], &token, 1) != 1) _exit(14);
            close(p[1]); close(ack[0]); _exit(0);
        }
        close(p[1]); close(ack[0]);
        line = get_next_line(p[0]);
        if (!line || strcmp(line, "pipe line\n")) { free(line); return 15; }
        free(line);
        token = 'x'; (void)write(ack[1], &token, 1);
        close(ack[1]);
        line = get_next_line(p[0]);
        if (line) { free(line); return 17; }
        close(p[0]);
        if (waitpid(child, &status, 0) < 0 || !WIFEXITED(status) || WEXITSTATUS(status))
            return 16;
        return 0;
    }
    if (!strcmp(argv[1], "badfd")) {
        line = get_next_line(-1);
        if (line) { free(line); return 30; }
        return 0;
    }
    if (!strcmp(argv[1], "readerror")) {
        if (argc != 3) return 2;
        fd = open(argv[2], O_RDONLY);
        if (fd < 0) return 10;
        line = get_next_line(fd);
        close(fd);
        if (line) { free(line); return 31; }
        return 0;
    }
    if (!strcmp(argv[1], "stdin")) {
        if (argc < 3) return 2;
        fd = open(argv[2], O_RDONLY);
        if (fd < 0 || dup2(fd, STDIN_FILENO) < 0) return 10;
        close(fd);
        return consume(STDIN_FILENO, argc, argv, 3);
    }
    if (!strcmp(argv[1], "file")) {
        if (argc < 3) return 2;
        fd = open(argv[2], O_RDONLY);
        if (fd < 0) return 10;
        status = consume(fd, argc, argv, 3);
        close(fd);
        return status;
    }
    return 2;
}
'''


def run_gnl(target, norm=True, memory=True, iterations=500, seed=42, timeout=15, build=True):
    from .engine import execute

    target = Path(target).resolve()
    root = project_root(target)
    rows = []

    def add(file, check, status, message, project=None):
        message = message.strip()
        details = locations(message, check, file, root, project) if project else []
        row = dict(file=str(root / file), line=1, column=1, check=check, status=status,
                   message=message)
        if details:
            row.update(file=details[0]['file'], line=details[0]['line'],
                       column=details[0]['column'], diagnostics=details)
        rows.append(row)

    if not target.exists() or (target.is_file() and target.suffix not in ('.c', '.h')):
        raise ValueError('Indiquer un dossier ou un fichier C/header existant')
    with tempfile.TemporaryDirectory(prefix='ft-moulinette-gnl-') as temp:
        work = Path(temp)
        project = work / 'project'
        shutil.copytree(root, project, ignore=shutil.ignore_patterns(
            '.git', '.venv', '__pycache__', 'node_modules'), symlinks=True)
        memory_ready = False
        if memory:
            if not shutil.which('valgrind'):
                add('', 'memory:tool', 'unavailable', 'Valgrind absent')
            else:
                code, output = execute(['valgrind', '--quiet', '/bin/true'], work, timeout)
                if code:
                    add('', 'memory:tool', 'unavailable',
                        'Valgrind ne peut pas démarrer; les contrôles mémoire GNL ne sont pas exécutés.\n'
                        + output)
                else:
                    memory_ready = True
        for name in ('get_next_line.h', 'get_next_line.c', 'get_next_line_utils.c'):
            if not (root / name).is_file():
                add(name, 'presence', 'missing', 'Fichier attendu absent')
        sources = [project / name for name in ('get_next_line.c', 'get_next_line_utils.c')
                   if (project / name).is_file()]
        header = project / 'get_next_line.h'
        if not header.is_file() or not sources:
            return rows
        prototype = work / 'gnl_prototype_check.c'
        prototype.write_text(
            '#include "get_next_line.h"\n'
            'char *(*gnl_expected_prototype)(int) = get_next_line;\n')
        code, output = execute(['cc', '-Wall', '-Wextra', '-Werror', '-Wstrict-prototypes',
                                '-I', str(project),
                                '-fsyntax-only', str(prototype)], work, timeout)
        output = output.replace(str(project), str(root))
        output = output.replace(str(prototype), str(root / 'get_next_line.h'))
        add('get_next_line.h', 'prototype', 'fail' if code else 'pass',
            output or 'Prototype exactement compatible avec char *get_next_line(int)', project)

        # Compile every project source first so project-defined helper symbols can
        # be distinguished from forbidden external dependencies as a whole.
        objects = []
        for source in sources:
            obj = work / (source.stem + '.o')
            code, output = execute(['cc', '-Wall', '-Wextra', '-Werror', '-I', str(project),
                                    '-c', str(source), '-o', str(obj)], work, timeout)
            add(source.name, 'compile', 'fail' if code else 'pass',
                output or 'Compilation réussie', project)
            if code:
                return rows
            objects.append(obj)

        definitions = set()
        undefined = set()
        local_data = []
        nm_failed = False
        for obj in objects:
            code, output = execute(['nm', str(obj)], work, timeout)
            if code:
                nm_failed = True
                continue
            for line in output.splitlines():
                fields = line.split()
                if len(fields) < 2:
                    continue
                kind, symbol = fields[-2:]
                if kind.upper() == 'U':
                    undefined.add(symbol)
                elif kind.upper() in ('T', 'W'):
                    definitions.add(symbol)
                elif kind in 'bdgscBDGSCrRvV':
                    local_data.append((kind, symbol))
        allowed_undefined = {'read', 'malloc', 'free', '__stack_chk_fail',
                             '_GLOBAL_OFFSET_TABLE_'}
        bad_undefined = sorted(undefined - definitions - allowed_undefined)
        # GCC names function-local static storage with a numeric suffix (x.0).
        # File-scope static data has no such suffix and remains forbidden.
        bad_data = [symbol for _, symbol in local_data
                    if not re.search(r'\.\d+$', symbol) and
                    not re.fullmatch(r'\.LC\d+', symbol)]
        symbol_status = 'unavailable' if nm_failed else ('fail' if bad_undefined or bad_data else 'pass')
        symbol_message = []
        if bad_undefined:
            symbol_message.append('Dépendances externes interdites : ' + ', '.join(bad_undefined))
        if bad_data:
            symbol_message.append('Variable globale : ' + ', '.join(bad_data))
        for source in sources:
            add(source.name, 'symbols', symbol_status,
                '; '.join(symbol_message) or 'Symboles et dépendances contrôlés', project)

        harness = work / 'gnl_test.c'
        harness.write_text(HARNESS)
        for size in (None, 1, 42, 9999, 10000000):
            label = 'default' if size is None else str(size)
            binary = work / ('gnl_test_' + label)
            flags = [] if size is None else ['-D', f'BUFFER_SIZE={size}']
            code, output = execute([
                'cc', '-Wall', '-Wextra', '-Werror', *flags, '-I', str(project),
                str(harness), *map(str, sources), '-Wl,--wrap=malloc', '-o', str(binary)
            ], work, timeout)
            if code:
                add('get_next_line.c', 'link:'+label, 'blocked', output, project)
                continue

            def run_case(name, data, specs=(), mode='file'):
                path = work / (name + '.input')
                path.write_bytes(data)
                args = [str(binary), mode, str(path), *specs]
                result, message = execute(args, work, timeout)
                add('get_next_line.c', f'functional:{label}:{name}',
                    'fail' if result else 'pass',
                    message or ('Scénario en échec (code '+str(result)+')' if result
                                else 'Scénario réussi'), project)
                memory_cases = {'empty', 'lines_and_boundaries', 'stdin'}
                if memory_ready and not result and name in memory_cases:
                    result, message = execute([
                        'valgrind', '--quiet', '--leak-check=full',
                        '--show-leak-kinds=all', '--errors-for-leak-kinds=all',
                        '--error-exitcode=99', str(binary), mode, str(path), *specs
                    ], work, max(30, timeout))
                    add('get_next_line.c', f'memory:{label}:{name}',
                        'fail' if result else 'pass', message or 'Valgrind exécuté')

            # Empty input is separate; the combined stream covers repeated blank
            # lines, ordinary lines, boundaries around this buffer size and EOF.
            run_case('empty', b'')
            run_case('newline-only', b'\n', ['S:\n'])
            stream = bytearray(b'alpha\n\n\nbeta\n')
            expected = ['S:alpha\n', 'S:\n', 'S:\n', 'S:beta\n']
            if size is not None:
                for boundary in (size - 1, size, size + 1):
                    stream.extend(b'A' * boundary + b'\n')
                    expected.append(f'A:{boundary}')
            stream.extend(b'last')
            expected.append('S:last')
            run_case('lines_and_boundaries', bytes(stream), expected)
            run_case('stdin', b'stdin\n', ['S:stdin\n'], 'stdin')
            run_case('badfd', b'', (), 'badfd')
            pipe_code, pipe_output = execute([str(binary), 'pipe'], work, timeout)
            add('get_next_line.c', f'functional:{label}:pipe-open-writer',
                'fail' if pipe_code else 'pass',
                pipe_output or ('Le retour avant fermeture du pipe a échoué' if pipe_code
                                else 'Retour avant fermeture de l’écrivain vérifié'), project)
            directory = work / 'read-directory'
            directory.mkdir(exist_ok=True)
            error_code, error_output = execute(
                [str(binary), 'readerror', str(directory)], work, timeout)
            add('get_next_line.c', f'functional:{label}:read-error',
                'fail' if error_code else 'pass',
                error_output or ('Erreur read non gérée' if error_code else 'Erreur read gérée'), project)

            # Allocation failure checks always run, independently of --no-memory.
            allocation_input = work / 'allocation.input'
            allocation_input.write_bytes(b'first allocation test line\n')
            for fail_at in range(1, 9):
                result, message = execute(
                    [str(binary), 'alloc', str(fail_at), str(allocation_input)], work, timeout)
                outcome = re.search(r'ALLOC_RESULT (\d+) ([01])', message)
                was_injected = bool(re.search(r'MALLOC_FAILURE_INJECTED', message))
                calls = int(outcome.group(1)) if outcome else None
                if outcome and calls is not None and fail_at > calls and not was_injected:
                    break
                add('get_next_line.c', f'allocation:{label}:{fail_at}',
                    'fail' if result else 'pass',
                    message or ('Panne malloc non gérée' if result
                                else 'Panne malloc injectée et gérée'))
                if memory_ready and was_injected:
                    memory_code, memory_output = execute([
                        'valgrind', '--quiet', '--leak-check=full',
                        '--show-leak-kinds=all', '--errors-for-leak-kinds=all',
                        '--error-exitcode=99', str(binary), 'alloc', str(fail_at),
                        str(allocation_input)
                    ], work, max(30, timeout))
                    add('get_next_line.c', f'memory:allocation:{label}:{fail_at}',
                        'fail' if memory_code else 'pass',
                        memory_output or 'Scénario malloc injecté exécuté sous Valgrind')
        if not memory:
            add('', 'memory', 'skip', 'Contrôles Valgrind désactivés')
        if norm:
            if not shutil.which('norminette'):
                add('', 'norm', 'unavailable', 'Norminette absente')
            else:
                for name in ('get_next_line.c', 'get_next_line_utils.c', 'get_next_line.h'):
                    file = root / name
                    if file.is_file():
                        code, output = execute(['norminette', str(file)], work, timeout)
                        add(name, 'norm', 'fail' if code else 'pass', output)
        else:
            add('', 'norm', 'skip', 'Norminette désactivée')
    return rows
