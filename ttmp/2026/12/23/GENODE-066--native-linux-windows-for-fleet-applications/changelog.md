# Changelog

## 2026-12-23

- Window program, sandbox and launcher, tested with a stand-in for Blink (e26d2cb)
- Blink compiled for Linux. Five applications run as native windows
- One application can no longer block the input of the others (4ebe382)
- The launcher ends when a window fails before it connects (bd52229) and removes its temporary folder after an error (f423fca)
- Report for the Obsidian vault
- Trial for the next step: the worker runtime runs in our own V8 as a small program
- Found: records.mjs lets one application open the database of another with ATTACH. Genode's database.h forbids it. Not fixed yet
