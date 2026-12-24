#!/usr/bin/env python3
"""Check that closing the window, Ctrl-C and a termination signal each end the desktop.

usage: 14-stop.py (run from the checkout)
"""
from pathlib import Path
import os, shutil, signal, subprocess, time
from Xlib import X, display, protocol

local = Path(__file__).resolve().parents[1] / 'sources/local'
run, name = local / 'run-stop', ':232'

def close():
    d = display.Display(name)
    window = next(w for w in d.screen().root.query_tree().children if w.get_attributes().map_state == X.IsViewable)
    protocols, delete = d.intern_atom('WM_PROTOCOLS'), d.intern_atom('WM_DELETE_WINDOW')
    window.send_event(protocol.event.ClientMessage(window=window, client_type=protocols, data=(32, [delete, 0, 0, 0, 0])))
    d.flush()

def group():
    out = subprocess.run(['ps', '-eo', 'pid,args'], capture_output=True, text=True).stdout.splitlines()
    args = [l.split(None, 1)[-1] for l in out]
    return [a for a in args if a.startswith(('[Genode]', './core', f'Xvfb {name}'))]

for what in ('close', 'interrupt', 'terminate'):
    for old in ('state-stop', 'run-stop'): # also the log of the previous run
        shutil.rmtree(local / old, ignore_errors=True)
    tool = subprocess.Popen(['tool/fleet-linux', 'start', '--build', local / 'build', '--depot', local / 'desktop/depot',
                             '--state', local / 'state-stop', '--run', run, '--headless', name], stdout=subprocess.DEVNULL,
                            preexec_fn=lambda: signal.signal(signal.SIGINT, signal.default_int_handler))
    for _ in range(100):
        if (run / 'log').exists() and 'DESK frame=1 ' in (run / 'log').read_text(errors='replace'): break
        time.sleep(0.1)
    before, begin = len(group()), time.time()
    if what == 'close': close()
    else: tool.send_signal(signal.SIGINT if what == 'interrupt' else signal.SIGTERM)
    try:
        code = tool.wait(5)
        print(f'{what}: ended after {time.time() - begin:.2f} s, exit {code}, processes {before} -> {len(group())}')
    except subprocess.TimeoutExpired:
        print(f'{what}: FAIL, still running'); tool.terminate(); tool.wait()
