#!/usr/bin/env bash
# Restores only approved bytes into this qualification work area's host/ directory.
# Arguments: qualification work area, unpacked verified LANE archive, existing command + args.
set -euo pipefail
w=$(realpath "$1"); a=$(realpath "$2"); shift 2
test "$#" -gt 0
test "$(uname -m)" = x86_64
mkdir -p "$w/host/"{local/pyvenv/bin,local/pyvenv/lib,opt-view/pyvenv}
printf '%s  %s\n' 17b78e0a93175e86f9ac03141924fd7a7f0c0c52e66b34bfa0de20ffef989df1 "$a/candidate/tool-evidence/python" \
 121ea00cd7ad3567f8a2d23370807c924f40ad4352733120cf9b150ed33e978f "$a/candidate/tool-evidence/patch" | sha256sum -c
install -m 755 "$a/candidate/tool-evidence/python" "$w/host/local/pyvenv/bin/python"
install -m 755 "$a/candidate/tool-evidence/patch" "$w/host/local/patch"
test -d /usr/lib/python3.13
ln -sfn /usr/lib/python3.13 "$w/host/local/pyvenv/lib/python3.13"
exec unshare --user --map-root-user --mount --fork /bin/bash -c '
 set -euo pipefail
 w=$1; shift
 mount --make-rprivate /
 mount --bind "$w/host/opt-view" /opt
 mount --bind "$w/host/local/pyvenv" /opt/pyvenv
 mount --bind "$w/host/local/patch" /usr/bin/patch
 exec "$@"
' _ "$w" "$@"
