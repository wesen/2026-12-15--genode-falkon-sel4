# Genode and Sculpt research

The user authorizes network access for these prototype builds and guest tests. The Sculpt guest running on seL4 in QEMU may go online, load public websites and exercise networked HTML applications. Use the existing QEMU user-mode network and Sculpt network service for those tests. No separate user confirmation is needed for ordinary guest Internet access or fetching build dependencies.

This permission covers the project experiments. Keep credentials and unrelated host data out of guest tests. Continue to ask before reading environment variables or secrets.

Keep the implementation diary, test evidence and working reports in the relevant docmgr ticket under `ttmp/`. Use tmux for long builds and QEMU sessions. Record which engine came from source and which came from a package in each run.
