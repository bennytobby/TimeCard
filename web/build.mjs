// Builds the static sandbox site into web/dist.
// The Python is copied from ../src/timecard unchanged, so the site always
// runs the same code as the CLI.
import { cpSync, mkdirSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const dist = join(here, "dist");
const pkg = join(here, "..", "src", "timecard");

rmSync(dist, { recursive: true, force: true });
mkdirSync(join(dist, "vendor"), { recursive: true });
mkdirSync(join(dist, "py", "timecard"), { recursive: true });

cpSync(join(here, "src"), dist, { recursive: true, filter: (p) => !p.endsWith("runtime.py") });
cpSync(join(here, "node_modules/@xterm/xterm/lib/xterm.mjs"), join(dist, "vendor/xterm.mjs"));
cpSync(join(here, "node_modules/@xterm/xterm/css/xterm.css"), join(dist, "vendor/xterm.css"));
cpSync(join(here, "node_modules/@xterm/addon-fit/lib/addon-fit.mjs"), join(dist, "vendor/addon-fit.mjs"));

const files = ["tc_web.py"];
cpSync(join(here, "src", "runtime.py"), join(dist, "py", "tc_web.py"));
for (const name of readdirSync(pkg).filter((n) => n.endsWith(".py"))) {
  cpSync(join(pkg, name), join(dist, "py", "timecard", name));
  files.push(`timecard/${name}`);
}
writeFileSync(join(dist, "py", "manifest.json"), JSON.stringify({ files }, null, 2));

console.log(`Built web/dist with ${files.length} Python files.`);
