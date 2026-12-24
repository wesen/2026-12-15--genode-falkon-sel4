#!/usr/bin/env python3
"""List the Chromium files that the configured build needs. Run from the checkout.

usage: 03-source-files.py OUTPUT

Headers do not appear in the build graph, so all of them are included. Large
projects that Blink does not use contribute only their headers and GN files.
"""
import os, subprocess, sys
from pathlib import Path

out = Path('build/blink/linux')
source = Path('build/native-v8/chromium/base').resolve().parent
graph = subprocess.run(['ninja', '-C', out, '-t', 'inputs', 'third_party/blink/genode:document'],
                       capture_output=True, text=True, check=True).stdout.splitlines()
graph += (out / 'build.ninja.d').read_text().replace('\\\n', ' ').split()
# Ninja quotes names with special characters.
wanted = {os.path.realpath(out / f.rstrip(':').strip("'")) for f in graph}
# Some projects also include source files.
keep = ('.json', '.json5', '.c', '.cc', '.cpp', '.cxx', '.S', '.asm', '.inl.h', '.h', '.hpp', '.hh', '.inc', '.inl', '.ipp', '.def', '.tcc', '.gn', '.gni', '.py', '.pyi', '.jinja', '.tmpl')
large = {'third_party/' + d for d in ('dawn', 'xnnpack', 'vulkan-deps', 'ffmpeg', 'nearby', 'webgpu-cts', 'catapult',
    'speedometer', 'google-closure-library', 'pdfium', 'libaom', 'libvpx', 'swiftshader', 'openscreen', 'mediapipe',
    'webxr_test_pages', 'breakpad', 'tflite_support', 'closure_compiler', 'win_build_output', 'dav1d', 'sentencepiece',
    'openh264', 'crashpad', 'webrtc', 'libc++', 'devtools-frontend')} | {'docs', 'chrome', 'ppapi', 'ios', 'infra', 'chromeos', 'ash', 'extensions', 'media/test', 'net/data'}
total = 0
with open(sys.argv[1], 'w') as listing:
    for folder, dirs, files in os.walk(source):
        rel = os.path.relpath(folder, source)
        # TypeScript's libraries and the templates of the generators are data of the build.
        tools = rel.startswith(('third_party/devtools-frontend/src/node_modules', 'third_party/devtools-frontend/src/front_end', 'third_party/dawn/generator'))
        heavy = any(rel == d or rel.startswith(d + '/') for d in large) and not tools
        for name in files:
            path = os.path.join(folder, name)
            if path in wanted or not heavy or name.endswith(keep) or '.' not in name:
                if os.path.lexists(path) and (path in wanted or tools or os.lstat(path).st_size < 4 << 20):
                    listing.write(path + '\n'); total += os.lstat(path).st_size
print(total >> 20, 'MiB')
