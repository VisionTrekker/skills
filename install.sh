#!/usr/bin/env bash
# Link the skills in this repo into each agent's personal skills directory.
# Safe to re-run: only links pointing into this repo are ever removed.
set -euo pipefail

usage() {
  echo "Usage: ./install.sh [--dry-run]"
  echo "  --dry-run  show what would change"
}

dry=0
for arg in "$@"; do
  case $arg in
    --dry-run) dry=1 ;;
    -h|--help) usage; exit 0 ;;
    *) usage >&2; exit 2 ;;
  esac
done

repo=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)
src=$repo/skills
problems=0

# Read the whole manifest first, so a typo stops the run before any change.
scopes=" "
while read -r name scope extra || [ -n "$name" ]; do
  case $name in ''|'#'*) continue ;; esac
  case $scope in claude|agents) ;; *) echo "targets.txt: bad scope for $name: '$scope'" >&2; exit 2 ;; esac
  [ -z "$extra" ] || { echo "targets.txt: extra text after $name" >&2; exit 2; }
  [ -f "$src/$name/SKILL.md" ] || { echo "targets.txt: no such skill: $name" >&2; exit 2; }
  scopes+="$name=$scope "
done < <(tr -d '\r' < "$repo/targets.txt")

wanted() { # skill, group
  case $scopes in
    *" $1=$2 "*) return 0 ;;
    *" $1="*) return 1 ;;
    *) return 0 ;;
  esac
}

run() { [ "$dry" = 1 ] || "$@"; }

install_into() { # directory, group
  local dir=$1 group=$2 link target skill name
  echo "$dir"

  # Remove our links whose skill was deleted, renamed or re-scoped.
  for link in "$dir"/*; do
    [ -L "$link" ] || continue
    target=$(readlink "$link")
    case $target in "$src"/*) ;; *) continue ;; esac
    name=${target#"$src"/}
    if [ "$name" != "${link##*/}" ] || [ ! -f "$src/$name/SKILL.md" ] || ! wanted "$name" "$group"; then
      echo "  remove  ${link##*/}"
      run rm -- "$link"
    fi
  done

  run mkdir -p "$dir"
  for skill in "$src"/*/; do
    skill=${skill%/} name=${skill##*/} link=$dir/${skill##*/}
    [ -f "$skill/SKILL.md" ] && wanted "$name" "$group" || continue
    if [ -L "$link" ] && [ "$(readlink "$link")" = "$skill" ]; then
      echo "  ok      $name"
    elif [ -e "$link" ] || [ -L "$link" ]; then
      echo "  SKIP    $name (already exists, not from this repo)"
      problems=1
    else
      echo "  link    $name"
      run ln -s "$skill" "$link"
    fi
  done
}

install_into "$HOME/.claude/skills" claude
install_into "$HOME/.agents/skills" agents

if [ "$problems" = 1 ]; then
  echo "Some skills were skipped. Compare them with this repo, move them away, then re-run." >&2
  exit 1
fi
