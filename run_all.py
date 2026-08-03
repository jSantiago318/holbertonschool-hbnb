#!/usr/bin/env python3
"""Start every part of HBnB at once and open them all in the browser.

Works on macOS, Windows and Linux. Nothing to install first: if a part is
missing its virtual environment, this creates it and installs the
requirements.

    python3 run_all.py        (macOS and Linux)
    py run_all.py             (Windows)

Add --no-browser to start the servers without opening any tabs.

Press Ctrl+C to stop everything.

Ports
    8001  part 1  technical documentation
    5001  part 2  API with in-memory storage
    5000  part 3  API with logins and a database
    8000  part 4  web client

Part 3 keeps port 5000 because the part 4 client and its CORS list both
expect it there. Part 2 moves to 5001 so the two can run side by side.
"""

import os
import socket
import subprocess
import sys
import sqlite3
import time
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
IS_WINDOWS = os.name == 'nt'

#: Name, folder, port, URL to open, whether it needs a venv, and a string the
#: reply must contain. The marker matters: macOS AirPlay answers on port 5000,
#: so "something replied" is not proof our own server is the one replying.
SERVICES = [
    ('part 1  docs', 'part1', 8001, '/', False, 'diagrams'),
    ('part 2  API', 'part2', 5001, '/api/v1/', True, 'swagger'),
    ('part 3  API', 'part3', 5000, '/api/v1/', True, 'swagger'),
    ('part 4  client', 'part4', 8000, '/index.html', False, 'HBnB'),
]

#: Fallback interpreters to try when the running one cannot build a venv.
FALLBACK_PYTHONS = ['/usr/bin/python3', 'python3.12', 'python3.11',
                    'python3.10', 'python3.9']


def say(message):
    """Print a line and flush it, so output stays in order."""
    print(message, flush=True)


def venv_python(folder):
    """Return the path to a folder's virtual-environment interpreter."""
    if IS_WINDOWS:
        return ROOT / folder / 'venv' / 'Scripts' / 'python.exe'
    return ROOT / folder / 'venv' / 'bin' / 'python'


def build_venv(folder):
    """Create a virtual environment for a part and install its requirements.

    Tries the interpreter running this script first, then a few common ones.
    Homebrew's Python is sometimes unable to bootstrap pip, which is why the
    fallbacks are here.

    Returns:
        Path to the new interpreter, or None if every candidate failed.
    """
    target = ROOT / folder / 'venv'

    for candidate in [sys.executable] + FALLBACK_PYTHONS:
        if not candidate:
            continue
        say(f'  building {folder}/venv with {candidate}')
        result = subprocess.run([candidate, '-m', 'venv', str(target)],
                                capture_output=True, text=True)
        if result.returncode == 0:
            break
        say(f'    {candidate} could not do it, trying another')
    else:
        return None

    python = venv_python(folder)
    say(f'  installing {folder} requirements (this takes a moment)')
    result = subprocess.run(
        [str(python), '-m', 'pip', 'install', '-q', '-r',
         str(ROOT / folder / 'requirements.txt')],
        capture_output=True, text=True)

    if result.returncode != 0:
        say(f'  installing requirements failed:\n{result.stderr}')
        return None
    return python


def ensure_venv(folder):
    """Return a working interpreter for a part, building one if needed."""
    python = venv_python(folder)
    if python.exists():
        return python
    return build_venv(folder)


def port_is_free(port):
    """Return True when we can still bind that port on localhost.

    This tries to bind rather than to connect, because the two are not the
    same. On macOS, AirPlay Receiver listens on *:5000, so a connection test
    reports 5000 as taken even though binding 127.0.0.1:5000 works fine.
    """
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            probe.bind(('127.0.0.1', port))
        return True
    except OSError:
        return False


def wait_for(port, path, marker, timeout=30):
    """Wait until our own server answers on that port.

    The reply has to contain ``marker``. Anything else is treated as someone
    else's server, which is what happens on macOS where AirPlay Receiver
    replies on port 5000 with a 403.
    """
    url = f'http://127.0.0.1:{port}{path}'
    deadline = time.time() + timeout

    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as reply:
                body = reply.read(20000).decode('utf-8', 'replace')
            if marker.lower() in body.lower():
                return True
        except Exception:
            pass
        time.sleep(0.4)
    return False


def seed_admin(part3_dir):
    """Add the first administrator to part 3, unless one is already there.

    Uses Python's own sqlite3 rather than the sqlite3 command, which is not
    installed by default on Windows.
    """
    database = part3_dir / 'instance' / 'development.db'
    seed_file = part3_dir / 'sql' / 'seed.sql'

    if not database.exists() or not seed_file.exists():
        return

    connection = sqlite3.connect(database)
    try:
        already = connection.execute(
            'SELECT COUNT(*) FROM users').fetchone()[0]
        if already:
            return
        connection.executescript(seed_file.read_text())
        connection.commit()
        say('  added admin@hbnb.io / admin1234 to part 3')
    except sqlite3.Error as error:
        say(f'  could not add the admin user: {error}')
    finally:
        connection.close()


def start_static(python, folder, port, log):
    """Serve a folder over HTTP and return the process."""
    return subprocess.Popen(
        [str(python), '-m', 'http.server', str(port), '--bind', '127.0.0.1'],
        cwd=str(ROOT / folder), stdout=log, stderr=subprocess.STDOUT)


#: Builds the app and serves it with the reloader off. `run.py` is still the
#: entry point for people; this script uses its own so it can turn the
#: reloader off, which otherwise forks a second process it cannot stop.
LAUNCH = (
    'from app import create_app; '
    'create_app().run(host="127.0.0.1", port={port}, '
    'debug=False, use_reloader=False)'
)


def start_flask(python, folder, port, log):
    """Start a part's Flask app on the given port and return the process."""
    return subprocess.Popen(
        [str(python), '-c', LAUNCH.format(port=port)],
        cwd=str(ROOT / folder), env=dict(os.environ, PORT=str(port)),
        stdout=log, stderr=subprocess.STDOUT)


def main():
    say('Starting HBnB.\n')

    busy = [service[2] for service in SERVICES
            if not port_is_free(service[2])]
    if busy:
        ports = ', '.join(str(port) for port in busy)
        say(f'Ports already in use: {ports}')
        say('Stop whatever is on them and try again.')
        return 1

    # Part 3's interpreter also runs the two static servers, so it is built
    # first and reused.
    part3_python = ensure_venv('part3')
    part2_python = ensure_venv('part2')

    if not part3_python or not part2_python:
        say('\nCould not build a virtual environment.')
        say('Make one by hand and try again:')
        say('    cd part3 && python3 -m venv venv && '
            'source venv/bin/activate && pip install -r requirements.txt')
        return 1

    logs_dir = ROOT / '.run_all_logs'
    logs_dir.mkdir(exist_ok=True)

    processes = []
    failed = []
    try:
        for label, folder, port, path, needs_venv, marker in SERVICES:
            log = open(logs_dir / f'{folder}.log', 'w')

            if needs_venv:
                python = part2_python if folder == 'part2' else part3_python
                process = start_flask(python, folder, port, log)
            else:
                process = start_static(part3_python, folder, port, log)
            processes.append((label, process, log))

            if wait_for(port, path, marker):
                say(f'  {label:16} http://127.0.0.1:{port}{path}')
            else:
                failed.append((label, folder))
                say(f'  {label:16} did not start, see '
                    f'.run_all_logs/{folder}.log')

            if folder == 'part3':
                seed_admin(ROOT / 'part3')

        if failed:
            say('\nSome parts did not start. The rest are still running.')

        if '--no-browser' in sys.argv:
            say('\nNot opening tabs (--no-browser).')
        else:
            say('\nOpening tabs.')
            started = {folder for _, folder in failed}
            for _, folder, port, path, _, _ in SERVICES:
                if folder in started:
                    continue
                webbrowser.open_new_tab(f'http://127.0.0.1:{port}{path}')
                time.sleep(0.6)

        say('\nLog in with admin@hbnb.io and the password admin1234.')
        say('Press Ctrl+C to stop everything.')

        while True:
            time.sleep(1)

    except KeyboardInterrupt:
        say('\n\nStopping.')
    finally:
        for _, process, _ in processes:
            process.terminate()
        for _, process, log in processes:
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
            log.close()
        say('All stopped.')

    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
