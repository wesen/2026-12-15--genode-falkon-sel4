# Genode and Sculpt research

The user authorizes network access for these prototype builds and guest tests. The Sculpt guest running on seL4 in QEMU may go online, load public websites and exercise networked HTML applications. Use the existing QEMU user-mode network and Sculpt network service for those tests. No separate user confirmation is needed for ordinary guest Internet access or fetching build dependencies.

This permission covers the project experiments. Keep credentials and unrelated host data out of guest tests. Continue to ask before reading environment variables or secrets.

Keep the implementation diary, test evidence and working reports in the relevant docmgr ticket under `ttmp/`. Use tmux for long builds and QEMU sessions. Record which engine came from source and which came from a package in each run.

Keep generated disk images, extracted partitions and large build trees on disk in ignored ticket sources/local or source build directories. Check archival experiments for old /dev/shm paths before rerunning them. Preserve any retained qcow2 backing chain when removing build intermediates.

## Storage after each experiment

Clean up after a run or build once you have verified the result. Treat this lab as a prototype. Keep the current runnable desktop and the evidence needed to reproduce it.

- Use a run-specific directory on disk for large temporary files. Keep generated disks, extracted filesystems, transfer bundles and builds out of `/dev/shm`. QEMU may use a memfd for live guest RAM.
- Save the exact source revision, patches, build flags, commands, compact measurements and selected screenshots in the ticket. Preserve human-written files even when a build put them in an ignored tree.
- Stop your guests and wait for recorders and builds to finish. Check for other worktrees or running jobs using the same files. For every retained qcow2 image, check `qemu-img info --backing-chain` and keep its complete backing chain.
- Delete the run's disposable overlays, obsolete test images, extracted partitions, scratch archives, duplicate transfer bundles, intermediates, link maps and superseded trial binaries. Clean temporary copies on any build or test host you used as well. Avoid broad deletion of a depot or an entire ignored directory. Those can contain source checkouts, toolchains or application state.
- Preserve launcher dependencies, current deliverables and persistent user data. If a large intermediate must survive for a follow-up run, record its location, purpose and removal point in the diary.
- Compare `df -h` and allocated sizes from `du -sh` before and after. Check the retained launcher paths and disk chains again. Record what was removed, what remains, how much space was recovered and what will need rebuilding.
