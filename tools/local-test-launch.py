"""Detach an isolated test process with its output going directly to local files."""
import json
import os
from pathlib import Path
import subprocess
import sys


def inside(root, name):
    path = Path(os.path.abspath(name))
    path.relative_to(root)
    if path == root:
        raise ValueError('Expected a path inside the isolated test root')
    for node in (path, *path.parents):
        if node.is_symlink() or getattr(node, 'is_junction', lambda: False)():
            raise ValueError('Linked test paths are refused')
        if node == root:
            break
    return path


def launch(request):
    root = Path(os.path.abspath(request['root']))
    if not (root / 'local-test.json').is_file():
        raise ValueError('Isolated environment marker missing')
    exe = inside(root, request['exe'])
    working = inside(root, request['working'])
    output = inside(root, request['output'])
    error = inside(root, request['error'])
    environment = dict(os.environ)
    profile = request.get('profile')
    if profile:
        profile = inside(root, profile)
        environment.update(USERPROFILE=str(profile), LOCALAPPDATA=str(profile / 'AppData/Local'),
                           APPDATA=str(profile / 'AppData/Roaming'), TEMP=str(profile / 'Temp'), TMP=str(profile / 'Temp'))
    output.parent.mkdir(parents=True, exist_ok=True)
    # Pass real file handles to the child. An inherited PowerShell capture pipe
    # otherwise keeps Start waiting for EOF until the game exits.
    with output.open('xb') as stdout, error.open('xb') as stderr:
        process = subprocess.Popen([str(exe), *request['arguments']], cwd=working,
                                   env=environment, stdin=subprocess.DEVNULL, stdout=stdout,
                                   stderr=stderr, creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
    return process.pid


if __name__ == '__main__':
    print(json.dumps(dict(pid=launch(json.load(sys.stdin)))))
