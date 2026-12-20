#!/usr/bin/env python3
"""Inspect or suspend/resume this experiment's local Ninja and compiler processes only."""
from pathlib import Path
from collections import Counter
import argparse
import os
import signal
import subprocess as sp

cli = argparse.ArgumentParser(description=__doc__)
cli.add_argument('action', choices=['status', 'pause', 'resume'])
cli.add_argument('session', help='the tmux build session, e.g. gen61-build2')
args = cli.parse_args()
root = Path.cwd().parent / 'b61-stage/build/blink/out'
leader = int(sp.check_output(['tmux', 'display-message', '-p', '-t', '=' + args.session + ':0.0',
                              '#{pane_pid}']))


def processes():
    lines = sp.check_output(['ps', '-eo', 'pid=,ppid=,stat=,comm='], text=True).splitlines()
    return {int(p): (int(parent), state[0], cmd.strip()) for p, parent, state, cmd
            in (line.split(None, 3) for line in lines)}


def descendants(rows, start):
    seen = {start}
    while True:
        new = {pid for pid, (parent, _, _) in rows.items() if parent in seen} - seen
        if not new:
            return seen - {start}
        seen.update(new)


def operate():
    rows = processes()
    schedulers = [pid for pid in descendants(rows, leader) if rows[pid][2] == 'ninja'
                  and (Path('/proc') / str(pid) / 'cwd').resolve() == root.resolve()]
    if len(schedulers) != 1:
        raise SystemExit('expected a single Ninja for the GENODE-061 Blink output tree')
    ninja, = schedulers
    if args.action == 'pause':
        os.kill(ninja, signal.SIGSTOP)
    rows = processes()
    compilers = {'cc1', 'cc1plus', 'lto1', 'ld', 'as', 'g++', 'c++', 'cc', 'gcc',
                 'clang', 'clang++', 'nasm', 'collect2', 'genode-x86-g++', 'genode-x86-gcc'}
    if args.action != 'status':
        wanted = signal.SIGCONT if args.action == 'resume' else signal.SIGSTOP
        for pid in descendants(rows, ninja):
            if rows[pid][2] not in compilers:
                continue
            try:
                os.kill(pid, wanted)
            except ProcessLookupError:
                pass
    if args.action == 'resume':
        os.kill(ninja, signal.SIGCONT)
    rows = processes()
    children = [rows[pid][1:] for pid in descendants(rows, ninja) if rows[pid][2] in compilers]
    print('scheduler', ninja, rows[ninja][1], 'compiler count by state and name', Counter(children))


if __name__ == '__main__':
    operate()
