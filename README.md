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

Tests: `python -m unittest -v`.
