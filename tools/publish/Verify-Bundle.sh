#!/usr/bin/env bash
# Offline Git object and history check. No GitHub traffic.
set -euo pipefail
for name in GIT_DIR GIT_WORK_TREE GIT_COMMON_DIR GIT_CONFIG_COUNT GIT_CONFIG_PARAMETERS GIT_TEMPLATE_DIR GIT_TRACE GIT_TRACE_PACKET GIT_TRACE_PACK_ACCESS GIT_TRACE_CURL GIT_TRACE_CURL_NO_DATA GIT_TRACE2 GIT_TRACE2_EVENT GIT_TRACE2_PERF GIT_CURL_VERBOSE; do
  [[ -z "${!name-}" ]] || { printf 'Unsafe Git environment: %s is set. Use a fresh shell.\n' "$name" >&2; exit 2; }
done
script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
bundle="${1:-"$script_dir/../../Rakurs-Lab10.bundle"}"
[[ -f "$bundle" ]] || { printf 'Bundle not found: %s\n' "$bundle" >&2; exit 2; }
bundle="$(cd -- "$(dirname -- "$bundle")" && pwd -P)/$(basename -- "$bundle")"
tmp="$(mktemp -d)"
trap 'rm -rf -- "$tmp"' EXIT
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
git bundle list-heads "$bundle"
git -c core.hooksPath=/dev/null clone --template= --branch main --single-branch -- "$bundle" "$tmp/lab"
git -C "$tmp/lab" bundle verify "$bundle"
git -C "$tmp/lab" fsck --strict
git init --template= --bare --initial-branch=main "$tmp/remote.git"
git -C "$tmp/lab" -c core.hooksPath=/dev/null push "$tmp/remote.git" refs/heads/main:refs/heads/main
tip="$(git -C "$tmp/lab" rev-parse refs/heads/main)"
test "$tip" = "$(git --git-dir="$tmp/remote.git" rev-parse refs/heads/main)"
diff <(git -C "$tmp/lab" rev-list main) <(git --git-dir="$tmp/remote.git" rev-list main)
printf 'Verified tip %s, %s commits. No external writes.\n' "$tip" "$(git -C "$tmp/lab" rev-list --count main)"
