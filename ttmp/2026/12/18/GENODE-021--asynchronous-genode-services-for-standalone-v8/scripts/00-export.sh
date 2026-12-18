#!/bin/bash
# From the development checkout, pass the publication workspace as argument.
set -euo pipefail
pub=$(realpath "$1")
here=$(dirname "$(realpath "$0")")
repo=$(git -C "$here" rev-parse --show-toplevel)
up=$(git rev-parse 'sculpt-26.10^{}')
git merge-base --is-ancestor "$up" HEAD
test -z "$(git diff --name-only --diff-filter=D --no-renames "$up" HEAD)"
mkdir -p "$pub/genode" "$pub/images" "$pub/guides"
echo "$up" > "$pub/UPSTREAM"
git rev-parse 'HEAD^{tree}' > "$pub/TREE"
git show "$up:LICENSE" > "$pub/UPSTREAM-LICENSE"
mapfile -d '' files < <(git diff --no-renames --name-only -z "$up" HEAD)
git archive HEAD -- "${files[@]}" | tar -x -C "$pub/genode"
for id in 21 22 23 24 25; do
    cp "$here"/../../GENODE-0$id--*/design-doc/01-* "$pub/guides/$id.md"
done
# Reconstruct a Git tree against the original upstream index without altering HEAD.
temp=$(mktemp -d)
trap 'rm -rf -- "$temp"' EXIT
git clone -q --no-local --single-branch --branch sculpt-26.10 --depth 1 "file://$PWD" "$temp/check"
"$pub/apply.sh" "$temp/check"
printf 'Mapped %d upstream differences\n' "${#files[@]}"
