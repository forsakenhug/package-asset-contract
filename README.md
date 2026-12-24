# Package Asset Contract

Check the actual npm tarball for required generated browser assets before releasing.
A source build and a manifest can both look fine while the tarball is missing a script.

```sh
python check_package.py candidate.tgz dist/settings.js dist/coach.js
```

List required paths explicitly, relative to the standard npm `package/` prefix.
Exit 0 means all requested assets are present once as nonempty regular entries.
Exit 1 reports missing, duplicate, empty or non-regular entries as JSON. Exit 2
means the archive or arguments could not be checked. No install, extraction,
third-party dependencies or package-code execution. Does not check imports,
runtime behavior, or any asset not listed.

For [Den #3318](https://github.com/Monster-Orange/den/issues/3318), the public
npm tarball `@monster-orange/den@0.4.127` is missing all three paths below;
a synthetic tarball with the corresponding regular files passes.

```sh
python check_package.py den-0.4.127.tgz src/ui/server/public/islands/query.js src/ui/server/public/islands/settings.js src/ui/server/public/islands/coach.js
```

### Rust crates and source distributions

Use the actual top-level folder name inside the compressed release archive.
For example, `cargo package` produces a gzip-compressed `.crate` with a
versioned root:

```sh
python check_package.py --root iresiphi-0.1.0 iresiphi-0.1.0.crate docs/quickstart.md docs/authoring.md
```

The same option works for a gzip-compressed source distribution with a known
top-level folder. Pass each required file explicitly; this is not a README link
crawler, a glob matcher, or proof the packaged tests run. It checks the bytes
of the distributed archive, not the source tree. The default remains npm's
`package/` prefix. The tests include a synthetic missing-docs crate based on
[the packaging failure class](https://github.com/andrew3stedall/iresiphi/issues/280).

Tests: `python -m unittest -v`.

### Python wheels

Required wheel members are exact paths from the archive root (no --root):

    python check_package.py my_project-1.0-py3-none-any.whl my_project/mapping/seed_registry.json

A reference in RECORD or a similarly named source-tree path is not enough.
This checks central-directory entries, not integrity or installation. Pair it
with an isolated install and a resource-load test from outside the checkout.

### Smoke-test an installed npm executable

After building, run **npm pack** in your trusted source checkout (no publish).
Then run the artifact from a fresh temporary installation:

    bash npm-bin-smoke.sh ./my-cli-1.2.3.tgz my-cli 1.2.3 list

This runs the installed .bin entry from outside the checkout and checks help,
a named subcommand's help, exact version, and rejection of an invalid command.
Install is local/offline with lifecycle scripts disabled; a package that needs
uncached dependencies or install scripts will not pass in this empty cache.
Run only trusted packages: the executable itself is not sandboxed. Git Bash on
Windows exercises the npm shim, not the kernel's POSIX shebang handling. Run the
same check on your release CI platform. The script is separate from the
read-only archive inventory above.

Fixture test: bash test-npm-bin-smoke.sh (good artifact, wrong version, duplicate shebang).

### Verify a Windows helper resolver on Unicode paths

```js
import { windowsPathSmoke } from "./windows-path-smoke.mjs";

const results = await windowsPathSmoke(({executable, directories}) =>
  myTrustedResolver(executable, directories));
if (results.some(result => !result.pass)) throw new Error(JSON.stringify(results));
```

Use a resolver that returns the full selected path, preserving the supplied
spelling. The fixture makes temporary marker files under ASCII, accented
and CJK directories and passes the resolver an explicit search list. It
writes no system PATH settings and never executes the marker. If the temp
root itself is non-ASCII or contains spaces, supply a disposable ASCII,
space-free root for a clean control. Use only trusted resolver code.

Run `node --test windows-path-smoke.test.mjs`. The negative controls simulate
a CP850 `é` byte decoded as UTF-8 and a path split at spaces; they do not run
`where.exe`, install Go, or test an actual upgrade.
