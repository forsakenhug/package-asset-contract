import assert from "node:assert/strict";
import { lstat } from "node:fs/promises";
import { join } from "node:path";
import test from "node:test";
import { windowsPathSmoke } from "./windows-path-smoke.mjs";

async function walk({ directories, executable }) {
  for (const dir of directories) {
    const file = join(dir, executable);
    if (await lstat(file).catch(error => {
      if (error.code !== "ENOENT") throw error;
      return null;
    })) return file;
  }
}
test("resolves marker files through paths with accents, spaces and CJK", async () => {
  assert.deepEqual((await windowsPathSmoke(walk)).map(r => r.pass), [true,true,true]);
});
test("catches OEM bytes misread as UTF-8 even with a passing ASCII control", async () => {
  const broken = async args => {
    const path = await walk(args);
    const bytes = [...path].map(c => c === 'é' ? 0x82 : c.charCodeAt(0) < 128 ? c.charCodeAt(0) : 63);
    return Buffer.from(bytes).toString("utf8");
  };
  assert.deepEqual((await windowsPathSmoke(broken)).map(r => r.pass), [true,false,false]);
});
test("finds if a resolver breaks a directory into space-delimited tokens", async () => {
  const broken = async args => (await walk(args)).split(" ")[0];
  assert.deepEqual((await windowsPathSmoke(broken)).map(r => r.pass), [true,false,false]);
});
