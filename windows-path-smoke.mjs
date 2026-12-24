import assert from "node:assert/strict";
import { lstat, mkdir, mkdtemp, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { basename, dirname, join, resolve } from "node:path";

const exe = "fixture-helper.exe";
const names = ["ASCII", "Café com espaço", "資料 com espaço"];

// Only test trusted resolver code. The marker is not executable and is never run.
export async function windowsPathSmoke(find, { root = tmpdir() } = {}) {
  const base = resolve(root);
  const scratch = await mkdtemp(join(base, "package-path-smoke-"));
  try {
    const results = [];
    for (const name of names) {
      const directory = join(scratch, name);
      await mkdir(directory);
      const expected = join(directory, exe);
      await writeFile(expected, "synthetic path marker\n", {flag:"wx"});
      const received = await find({ executable:exe, directories:[join(directory, "missing"), directory] });
      const pass = typeof received === "string" &&
        resolve(received) === expected && (await lstat(expected)).isFile();
      results.push({name,pass});
    }
    return results;
  } finally {
    assert.equal(dirname(scratch), base);
    assert.ok(basename(scratch).startsWith("package-path-smoke-"));
    assert.ok(!(await lstat(scratch)).isSymbolicLink());
    await rm(scratch,{recursive:true});
  }
}
