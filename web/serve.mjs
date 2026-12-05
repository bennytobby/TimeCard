// Serves web/dist locally with the same headers vercel.json sets in
// production, so tests catch a Content-Security-Policy that blocks Pyodide.
import { createReadStream, existsSync, readFileSync, statSync } from "node:fs";
import { createServer } from "node:http";
import { dirname, extname, join, normalize } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const dist = join(here, "dist");
const port = Number(process.env.PORT || 4317);
const vercel = JSON.parse(readFileSync(join(here, "..", "vercel.json"), "utf8"));
const headers = Object.fromEntries(vercel.headers.flatMap((rule) => rule.headers.map((h) => [h.key, h.value])));

const TYPES = {
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript",
  ".mjs": "text/javascript",
  ".css": "text/css",
  ".json": "application/json",
  ".py": "text/plain; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
};

createServer((req, res) => {
  let decoded;
  try {
    decoded = decodeURIComponent(new URL(req.url, "http://x").pathname);
  } catch {
    // Malformed percent-encoding such as /%E0%A4%A: answer, don't crash.
    res.writeHead(400, headers).end("Bad request");
    return;
  }
  const path = normalize(decoded).replace(/^(\.\.[/\\])+/, "");
  let file = join(dist, path);
  if (!file.startsWith(dist)) file = dist;
  if (existsSync(file) && statSync(file).isDirectory()) file = join(file, "index.html");
  if (!existsSync(file)) {
    res.writeHead(404, headers).end("Not found");
    return;
  }
  res.writeHead(200, { ...headers, "Content-Type": TYPES[extname(file)] || "application/octet-stream" });
  createReadStream(file).pipe(res);
}).listen(port, "127.0.0.1", () => console.log(`Serving web/dist on http://127.0.0.1:${port}`));
