#!/bin/bash
# Memory, mappings and open files of every running Genode process of this user.
# "ram" is memory from core (dataspaces), "anon" is private memory, "files" is program and ROM pages.
# usage: 04-processes.sh
printf '%8s %8s %8s %6s %6s %4s  %s\n' ram_KiB anon_KiB file_KiB maps fds thr name
for pid in $(pgrep -u "$USER" -f '^\[Genode\] |^\./core$' | sort -n); do
    name=$(tr '\0' ' ' </proc/$pid/cmdline 2>/dev/null) || continue
    read -r ram anon file <<<"$(awk '/^RssShmem/{s=$2} /^RssAnon/{a=$2} /^RssFile/{f=$2} END{print s,a,f}' /proc/$pid/status)"
    printf '%8s %8s %8s %6s %6s %4s  %s\n' "$ram" "$anon" "$file" "$(wc -l </proc/$pid/maps)" \
        "$(ls /proc/$pid/fd | wc -l)" "$(ls /proc/$pid/task | wc -l)" "$name"
done
