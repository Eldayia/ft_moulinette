"""Contrôle de mise à jour au démarrage : compare le commit local à la branche main de GitHub.

Tout échec (réseau, HTTP, JSON, cache illisible) est silencieux : la moulinette reste
utilisable hors ligne. Le résultat est mis en cache CACHE_TTL secondes pour ne pas
interroger GitHub à chaque lancement.
"""
import json
import os
import re
import shlex
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

REPO = 'Eldayia/ft_moulinette'
# Base = main, tête = commit local : « behind » signifie donc qu’une mise à jour existe.
COMPARE_URL = 'https://api.github.com/repos/' + REPO + '/compare/main...{}'
CACHE_TTL = 24 * 3600
TIMEOUT = 3
# Attente maximale de maybe_notify : le timeout d’urlopen ne borne pas la résolution DNS.
NOTIFY_TIMEOUT = 6
ROOT = Path(__file__).resolve().parent.parent


def cache_path():
    """Chemin du cache : $XDG_CACHE_HOME sinon ~/.cache, résolu à chaque appel."""
    base = Path(os.environ.get('XDG_CACHE_HOME') or Path.home() / '.cache')
    return base / 'ft-moulinette' / 'update-check.json'


def local_commit():
    """SHA du commit local ou None : git dans un checkout, sinon le fichier COMMIT écrit par install.sh."""
    if not (ROOT / '.git').exists():
        try:
            return (ROOT / 'COMMIT').read_text(encoding='utf-8').strip() or None
        except OSError:
            return None
    try:
        done = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=ROOT, capture_output=True,
                              text=True, timeout=5)
    except (OSError, subprocess.SubprocessError):
        return None
    sha = done.stdout.strip()
    return sha if done.returncode == 0 and sha else None


def remote_status(local_sha):
    """Statut du commit local face à main (« behind », « ahead », « identical » ou « diverged »)
    et SHA du dernier commit de main ; None après toute erreur réseau, HTTP ou JSON."""
    request = urllib.request.Request(COMPARE_URL.format(local_sha), headers={'User-Agent': 'ft-moulinette'})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            data = json.loads(response.read().decode('utf-8'))
        return {'status': data['status'], 'sha': data['base_commit']['sha']}
    except Exception:
        return None


def read_cache():
    """Cache JSON valide ou None."""
    try:
        cache = json.loads(cache_path().read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    return cache if isinstance(cache, dict) else None


def write_cache(entry):
    """Écrit le cache ; un répertoire inexistant est créé, une erreur d’écriture est ignorée."""
    try:
        path = cache_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(entry), encoding='utf-8')
    except OSError:
        pass


def is_fresh(cache, now):
    """Vrai si le cache date de moins de CACHE_TTL secondes."""
    checked_at = cache.get('checked_at')
    return isinstance(checked_at, (int, float)) and 0 <= now - checked_at < CACHE_TTL


def check(now=None, fetch=remote_status):
    """Résultat du contrôle ou None, en réutilisant le cache tant que le commit local ne change pas."""
    now = time.time() if now is None else now
    local = local_commit()
    if local is None:
        return None
    cached = read_cache()
    # Un cache d’échec ne porte pas de commit local : il limite les tentatives quelle que soit la source.
    if cached is not None and is_fresh(cached, now) and ('local' not in cached or cached['local'] == local):
        return cached
    remote = fetch(local)
    if remote is None:
        write_cache({'checked_at': now, 'status': 'error'})
        return None
    result = dict(checked_at=now, status=remote['status'], remote=remote['sha'], local=local)
    write_cache(result)
    return result


def is_update_available(result):
    """Vrai si le résultat signale un commit local en retard sur main."""
    return result is not None and result.get('status') == 'behind'


def short_sha(sha):
    """SHA raccourci à 7 caractères ; None sauf chaîne hexadécimale non vide."""
    if isinstance(sha, str) and re.fullmatch(r'[0-9a-fA-F]+', sha):
        return sha[:7]
    return None


def maybe_notify(disabled=False, json_mode=False):
    """Point d’entrée du CLI : annonce sur stderr une mise à jour disponible. Ne lève jamais rien
    et rend la main au bout de NOTIFY_TIMEOUT secondes au plus."""
    try:
        if (disabled or json_mode or os.environ.get('FT_MOULINETTE_NO_UPDATE_CHECK')
                or not sys.stderr.isatty()):
            return
        outcome = []

        def run_check():
            try:
                outcome.append(check())
            except Exception:
                pass

        # Daemon : un contrôle abandonné ne retarde pas la fin du processus.
        worker = threading.Thread(target=run_check, daemon=True)
        worker.start()
        # La résolution DNS ignore le timeout d’urlopen : contrôle encore en cours ou en échec,
        # on renonce à notifier.
        worker.join(NOTIFY_TIMEOUT)
        if not outcome:
            return
        result = outcome[0]
        if not is_update_available(result):
            return
        local, remote = short_sha(result['local']), short_sha(result['remote'])
        if local is None or remote is None:
            return
        print(f'[ft-moulinette] Nouvelle version disponible ({local} -> {remote}).', file=sys.stderr)
        if (ROOT / '.git').exists():
            root = shlex.quote(str(ROOT))
            print(f'[ft-moulinette] Pour mettre à jour : git -C {root} pull && sh {root}/install.sh',
                  file=sys.stderr)
        else:
            print(f'[ft-moulinette] Pour mettre à jour : récupérez les dernières sources sur '
                  f'https://github.com/{REPO} puis relancez install.sh.', file=sys.stderr)
    except Exception:
        pass
