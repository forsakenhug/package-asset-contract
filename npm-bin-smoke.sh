#!/usr/bin/env bash
# Run only artifacts built from code you trust.
set -euo pipefail
if [[ $# != 4 || ! -f $1 || ! $2 =~ ^[a-zA-Z0-9][a-zA-Z0-9._-]*$ ||
      ! $4 =~ ^[a-zA-Z0-9][a-zA-Z0-9._-]*$ ]]; then
  echo 'usage: bash npm-bin-smoke.sh PACKAGE.tgz BIN EXACT_VERSION SUBCOMMAND' >&2
  exit 2
fi
archive="$(cd -- "$(dirname -- "$1")" && pwd -P)/$(basename -- "$1")"
base="$(cd -- "${TMPDIR:-/tmp}" && pwd -P)"
sandbox="$(mktemp -d "$base/npm-bin-smoke.XXXXXXXX")"
cleanup() {
  if [[ $sandbox == "$base"/npm-bin-smoke.* && -d $sandbox && ! -L $sandbox ]]; then
    rm -rf -- "$sandbox"
  fi
}
trap cleanup EXIT
cd -- "$sandbox"
printf '{"name":"cli-smoke-consumer","version":"0.0.0","private":true}\n' > package.json
touch user.npmrc global.npmrc
npm --userconfig="$PWD/user.npmrc" --globalconfig="$PWD/global.npmrc" \
    install --offline --ignore-scripts --no-audit --no-fund --no-package-lock \
    --cache "$PWD/npm-cache" --no-save -- "$archive"
mkdir outside
cd outside
bin="../node_modules/.bin/$2"
if [[ ! -x $bin ]]; then
  printf 'missing installed executable: %s\n' "$2" >&2
  exit 1
fi
if ! global_help="$("$bin" --help)" || [[ -z $global_help ]]; then
  echo 'global help failed or printed nothing' >&2
  exit 1
fi
if ! command_help="$("$bin" "$4" --help)" || [[ $command_help != *"$4"* ]]; then
  echo 'subcommand help failed or omitted the command name' >&2
  exit 1
fi
if ! version="$("$bin" --version)"; then
  echo 'version command failed' >&2
  exit 1
fi
version="${version%$'\r'}"
if [[ $version != "$3" ]]; then
  printf 'version mismatch: wanted %s; got %s\n' "$3" "$version" >&2
  exit 1
fi
status=0
"$bin" __npm_bin_smoke_unknown_command__ >invalid.log 2>&1 || status=$?
if (( status == 0 || status >= 126 )); then
  printf 'invalid command should be rejected by the CLI; got exit %s\n' "$status" >&2
  exit 1
fi
printf 'Installed %s: global help, %s help, exact version %s, invalid command rejected.\n' "$2" "$4" "$3"
