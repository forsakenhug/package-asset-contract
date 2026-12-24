#!/usr/bin/env bash
set -euo pipefail
check="$(cd -- "$(dirname -- "$0")" && pwd -P)/npm-bin-smoke.sh"
base="$(cd -- "${TMPDIR:-/tmp}" && pwd -P)"
fixture="$(mktemp -d "$base/npm-bin-fixture.XXXXXXXX")"
cleanup() {
  if [[ $fixture == "$base"/npm-bin-fixture.* && -d $fixture && ! -L $fixture ]]; then
    rm -rf -- "$fixture"
  fi
}
trap cleanup EXIT
cd -- "$fixture"
cat > package.json <<'JSON'
{"name":"fixture-cli","version":"1.2.3","bin":{"fixture-cli":"cli.cjs"},"files":["cli.cjs"]}
JSON
cat > cli.cjs <<'JS'
#!/usr/bin/env node
const args = process.argv.slice(2);
if (args[0] === '--version') console.log(require('./package.json').version);
else if (args.join(' ') === 'list --help') console.log('Usage: fixture-cli list');
else if (args[0] === '--help') console.log('Usage: fixture-cli [command]');
else process.exitCode = 2;
JS
npm pack --offline --ignore-scripts --cache "$fixture/cache" >/dev/null
bash "$check" fixture-cli-1.2.3.tgz fixture-cli 1.2.3 list
if bash "$check" fixture-cli-1.2.3.tgz fixture-cli 1.2.4 list >mismatch.log 2>&1; then
  echo 'wrong version unexpectedly passed' >&2
  exit 1
fi
grep -F 'version mismatch' mismatch.log
{ printf '#!/usr/bin/env node\n'; cat cli.cjs; } >broken.cjs
mv -- broken.cjs cli.cjs
npm pack --offline --ignore-scripts --cache "$fixture/cache" >/dev/null
if bash "$check" fixture-cli-1.2.3.tgz fixture-cli 1.2.3 list >broken.log 2>&1; then
  echo 'broken executable unexpectedly passed' >&2
  exit 1
fi
grep -F 'global help failed' broken.log
