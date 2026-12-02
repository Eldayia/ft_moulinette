import ast
import contextlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, call, patch

from ft_moulinette import update

ROOT = Path(__file__).resolve().parents[1]


class FakeTtyStderr(io.StringIO):
    """stderr de test : buffer classique, mais se declare terminal."""

    def isatty(self):
        return True


class ExplodingStderr:
    """stderr dont meme le probe isatty echoue : maybe_notify doit encaisser."""

    def isatty(self):
        raise OSError('terminal casse')

    def write(self, data):
        raise OSError('terminal casse')

    def flush(self):
        raise OSError('terminal casse')


class UpdateTests(unittest.TestCase):
    def setUp(self):
        # Aucun test ne doit ecrire dans le vrai ~/.cache : XDG_CACHE_HOME est
        # derive vers un repertoire temporaire pour toute la duree du test.
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.base = Path(self._tmp.name)
        self.cache_file = self.base / 'ft-moulinette' / 'update-check.json'
        patcher = patch.dict(os.environ, {'XDG_CACHE_HOME': str(self.base)}, clear=False)
        patcher.start()
        self.addCleanup(patcher.stop)
        os.environ.pop('FT_MOULINETTE_NO_UPDATE_CHECK', None)

    def prime_cache(self, raw):
        self.cache_file.parent.mkdir(parents=True, exist_ok=True)
        self.cache_file.write_text(raw, encoding='utf-8')

    def call_notify(self, stderr=None, **kwargs):
        err = stderr if stderr is not None else FakeTtyStderr()
        out = io.StringIO()
        with contextlib.ExitStack() as stack:
            stack.enter_context(patch.object(sys, 'stdout', out))
            stack.enter_context(patch.object(sys, 'stderr', err))
            update.maybe_notify(**kwargs)
        try:
            err_text = err.getvalue()
        except AttributeError:
            err_text = ''
        return out.getvalue(), err_text

    # --- cache_path ---------------------------------------------------------

    def test_cache_path_follows_xdg_cache_home(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.dict(os.environ, {'XDG_CACHE_HOME': directory}):
                self.assertEqual(update.cache_path(),
                                 Path(directory) / 'ft-moulinette' / 'update-check.json')

    def test_cache_path_falls_back_to_home_cache(self):
        with tempfile.TemporaryDirectory() as directory:
            expected = Path(directory) / '.cache' / 'ft-moulinette' / 'update-check.json'
            for xdg in (None, ''):
                with self.subTest(xdg_cache_home=xdg):
                    with patch.dict(os.environ, {'HOME': directory}):
                        if xdg is None:
                            os.environ.pop('XDG_CACHE_HOME', None)
                        else:
                            os.environ['XDG_CACHE_HOME'] = xdg
                        self.assertEqual(update.cache_path(), expected)

    # --- check : TTL, cache, invalidation -----------------------------------

    def test_check_fetches_once_within_ttl(self):
        fetch = Mock(return_value={'status': 'behind', 'sha': 'r' * 40})
        with patch.object(update, 'local_commit', return_value='l' * 40):
            first = update.check(now=1000.0, fetch=fetch)
            second = update.check(now=1000.0 + 3600, fetch=fetch)
        fetch.assert_called_once_with('l' * 40)
        self.assertEqual(first['status'], 'behind')
        self.assertEqual(first['local'], 'l' * 40)
        self.assertEqual(second, first)
        self.assertTrue(self.cache_file.exists())

    def test_check_refetches_after_ttl_expiry(self):
        fetch = Mock(return_value={'status': 'identical', 'sha': 'r' * 40})
        with patch.object(update, 'local_commit', return_value='l' * 40):
            update.check(now=0.0, fetch=fetch)
            update.check(now=update.CACHE_TTL - 1, fetch=fetch)
            self.assertEqual(fetch.call_count, 1)
            update.check(now=float(update.CACHE_TTL) + 1.0, fetch=fetch)
        self.assertEqual(fetch.call_count, 2)

    def test_check_invalidates_cache_when_local_commit_changes(self):
        fetch = Mock(side_effect=[{'status': 'behind', 'sha': 'r' * 40},
                                  {'status': 'identical', 'sha': 'r2' * 40}])
        with patch.object(update, 'local_commit', return_value='a' * 40):
            update.check(now=100.0, fetch=fetch)
        with patch.object(update, 'local_commit', return_value='b' * 40):
            second = update.check(now=110.0, fetch=fetch)
        self.assertEqual(fetch.call_count, 2)
        self.assertEqual(fetch.call_args_list[1], call('b' * 40))
        self.assertEqual(second['local'], 'b' * 40)
        self.assertEqual(second['status'], 'identical')

    def test_check_without_local_commit_returns_none_without_fetching(self):
        fetch = Mock()
        with patch.object(update, 'local_commit', return_value=None):
            self.assertIsNone(update.check(now=0.0, fetch=fetch))
        fetch.assert_not_called()
        self.assertFalse(self.cache_file.exists())

    def test_check_network_failure_returns_none_and_throttles_retry(self):
        fetch = Mock(return_value=None)
        with patch.object(update, 'local_commit', return_value='a' * 40):
            self.assertIsNone(update.check(now=1000.0, fetch=fetch))
            # Cache d'echec (sans cle « local ») : plus de tentatives dans le TTL.
            throttled = update.check(now=1000.0 + 60, fetch=fetch)
            self.assertEqual(fetch.call_count, 1)
            self.assertEqual(throttled['status'], 'error')
            # Une fois le TTL depasse, la tentative reprend.
            update.check(now=float(update.CACHE_TTL) + 1001.0, fetch=fetch)
        self.assertEqual(fetch.call_count, 2)
        entry = json.loads(self.cache_file.read_text(encoding='utf-8'))
        self.assertEqual(entry['status'], 'error')
        self.assertNotIn('local', entry)

    def test_check_recovers_from_corrupted_or_odd_cache(self):
        for raw in ('{"moitie": de json', '[0, 1, 2]', 'null', '"coucou"'):
            with self.subTest(raw=raw):
                self.prime_cache(raw)
                fetch = Mock(return_value={'status': 'ahead', 'sha': 'r' * 40})
                with patch.object(update, 'local_commit', return_value='a' * 40):
                    result = update.check(now=500.0, fetch=fetch)
                self.assertEqual(result['status'], 'ahead')
                fetch.assert_called_once_with('a' * 40)

    def test_check_survives_unwritable_cache_location(self):
        # Le futur parent du cache est un fichier : mkdir echoue, l'erreur doit etre ignoree.
        blocker = self.base / 'blocker'
        blocker.write_text('pas un repertoire', encoding='utf-8')
        fetch = Mock(return_value={'status': 'behind', 'sha': 'r' * 40})
        with patch.object(update, 'cache_path', return_value=blocker / 'update-check.json'), \
                patch.object(update, 'local_commit', return_value='a' * 40):
            result = update.check(now=1000.0, fetch=fetch)
            self.assertEqual(result['status'], 'behind')
            # Sans cache reutilisable, chaque appel re-interroge, sans exception.
            result = update.check(now=1001.0, fetch=fetch)
        self.assertEqual(result['status'], 'behind')
        self.assertEqual(fetch.call_count, 2)

    # --- is_update_available --------------------------------------------------

    def test_is_update_available_only_for_behind(self):
        for status, expected in (('behind', True), ('ahead', False),
                                 ('identical', False), ('diverged', False),
                                 ('error', False)):
            with self.subTest(status=status):
                self.assertIs(update.is_update_available({'status': status}), expected)
        self.assertFalse(update.is_update_available(None))
        self.assertFalse(update.is_update_available({}))

    # --- maybe_notify ---------------------------------------------------------

    def test_maybe_notify_silent_when_disabled_or_json_mode(self):
        for kwargs in ({'disabled': True}, {'json_mode': True}):
            with self.subTest(**kwargs), patch.object(update, 'check') as check_probe:
                out, err = self.call_notify(**kwargs)
            check_probe.assert_not_called()
            self.assertEqual(out, '')
            self.assertEqual(err, '')

    def test_maybe_notify_silent_when_env_optout(self):
        with patch.dict(os.environ, {'FT_MOULINETTE_NO_UPDATE_CHECK': '1'}), \
                patch.object(update, 'check') as check_probe:
            out, err = self.call_notify()
        check_probe.assert_not_called()
        self.assertEqual(out, '')
        self.assertEqual(err, '')

    def test_maybe_notify_silent_when_stderr_not_tty(self):
        with patch.object(update, 'check') as check_probe:
            out, err = self.call_notify(stderr=io.StringIO())
        check_probe.assert_not_called()
        self.assertEqual(out, '')
        self.assertEqual(err, '')

    def test_maybe_notify_silent_when_no_update_available(self):
        payloads = [None]
        payloads += [{'status': status, 'local': 'a' * 40, 'remote': 'b' * 40}
                     for status in ('ahead', 'identical', 'diverged', 'error')]
        for payload in payloads:
            with self.subTest(status=payload and payload['status']), \
                    patch.object(update, 'check', return_value=payload):
                out, err = self.call_notify()
            self.assertEqual(out, '')
            self.assertEqual(err, '')

    def test_maybe_notify_announces_update_on_stderr_only(self):
        behind = {'status': 'behind', 'local': 'a' * 40, 'remote': 'b' * 40}
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / '.git').mkdir()
            with patch.object(update, 'ROOT', root), \
                    patch.object(update, 'check', return_value=dict(behind)) as check_probe:
                out, err = self.call_notify()
        check_probe.assert_called_once_with()
        self.assertEqual(out, '')
        self.assertIn('[ft-moulinette] Nouvelle version disponible (aaaaaaa -> bbbbbbb).', err)
        self.assertIn('git -C', err)
        self.assertIn('install.sh', err)

    def test_maybe_notify_announces_without_git_checkout(self):
        behind = {'status': 'behind', 'local': 'c' * 40, 'remote': 'd' * 40}
        with tempfile.TemporaryDirectory() as directory, \
                patch.object(update, 'ROOT', Path(directory)), \
                patch.object(update, 'check', return_value=dict(behind)):
            out, err = self.call_notify()
        self.assertEqual(out, '')
        self.assertIn('Nouvelle version disponible (ccccccc -> ddddddd).', err)
        self.assertNotIn('git -C', err)
        self.assertIn(update.REPO, err)

    def test_maybe_notify_never_raises(self):
        with self.subTest(check='explosif'), \
                patch.object(update, 'check', side_effect=RuntimeError('reseau casse')):
            out, err = self.call_notify()
        self.assertEqual((out, err), ('', ''))
        with self.subTest(check='resultat_incomplet'), \
                patch.object(update, 'check', return_value={'status': 'behind'}):
            out, err = self.call_notify()
        self.assertEqual((out, err), ('', ''))
        with self.subTest(stderr='isatty_explosif'), \
                patch.object(update, 'check', return_value={'status': 'behind'}):
            out, err = self.call_notify(stderr=ExplodingStderr())
        self.assertEqual(out, '')

    # --- compatibilite Python 3.10 ---------------------------------------------

    def test_update_module_parses_with_python_310_syntax(self):
        source = (ROOT / 'ft_moulinette' / 'update.py').read_text(encoding='utf-8')
        try:
            ast.parse(source, feature_version=(3, 10))
        except SyntaxError as exc:
            self.fail(f'update.py n\'est pas compatible Python 3.10 : {exc}')


if __name__ == '__main__':
    unittest.main()
