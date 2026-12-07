#!/usr/bin/env python3
"""Preview/apply a small native config overlay to a deliberately selected lab profile."""
import argparse
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import time
from starter import owned_root, REPO


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', default=str(Path.home()/'HermesLab'))
    p.add_argument('--profile', required=True)
    p.add_argument('--template', choices=['coordinator','local'], required=True)
    p.add_argument('--hermes', default='hermes')
    p.add_argument('--apply', action='store_true')
    a = p.parse_args()
    if not re.fullmatch(r'[a-z][a-z0-9-]*', a.profile):
        p.error('Use a simple lowercase profile name.')
    root = owned_root(a.root)
    home = root/'hermes'
    target = home if a.profile == 'default' else home/'profiles'/a.profile
    overlay = json.loads((REPO/'configs'/f'{a.template}.json').read_text())
    commands = [[a.hermes,'-p',a.profile,'config','set',key,json.dumps(value)] for key,value in overlay.items()]
    if not a.apply:
        for command in commands:
            print('HERMES_HOME='+shlex.quote(str(home))+' '+shlex.join(command))
        return
    if not target.is_dir() or target.is_symlink():
        p.error('Create the native profile first. Symlinked profile directories are refused.')
    target.resolve().relative_to(root)
    config = target/'config.yaml'
    if config.is_symlink(): p.error('Refusing a symlinked configuration file.')
    if config.exists():
        backup = root/'backups'/str(time.time_ns())/a.profile
        backup.mkdir(parents=True)
        shutil.copy2(config, backup/'config.yaml')
        print('Configuration backup:', backup)
    env = os.environ.copy(); env['HERMES_HOME'] = str(home)
    for command in commands:
        subprocess.run(command, env=env, check=True, timeout=60)
    print('Native overlay applied. Model login and connector authorization remain native interactive steps.')


if __name__ == '__main__': main()
