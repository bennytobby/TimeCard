// The sandbox terminal: a tiny shell in xterm.js whose commands run the real
// timecard package inside Pyodide (see runtime.py).
import { FitAddon } from "/vendor/addon-fit.mjs";
import { Terminal } from "/vendor/xterm.mjs";

const PYODIDE_URL = "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/";
const TEXTUAL = "textual==8.2.8";
const STORAGE_KEY = "timecard-sandbox-v1";
const DASH_MIN = { cols: 70, rows: 22 };

const C = {
  dim: (s) => `\x1b[38;2;150;140;125m${s}\x1b[0m`,
  ok: (s) => `\x1b[38;2;169;176;138m${s}\x1b[0m`,
  err: (s) => `\x1b[38;2;240;120;100m${s}\x1b[0m`,
  bold: (s) => `\x1b[1m${s}\x1b[0m`,
};
const PROMPT = `${C.ok("~")} ${C.dim("$")} `;

const term = new Terminal({
  fontFamily: 'ui-monospace, SFMono-Regular, Menlo, Consolas, "Liberation Mono", monospace',
  fontSize: window.innerWidth < 720 ? 12 : 14,
  lineHeight: 1.15,
  cursorBlink: true,
  convertEol: false,
  scrollback: 2000,
  theme: {
    background: "#1c1a17",
    foreground: "#ece6da",
    cursor: "#ece6da",
    selectionBackground: "#5f5547",
  },
});
const fit = new FitAddon();
term.loadAddon(fit);
term.open(document.getElementById("terminal"));
fit.fit();

const out = (text) => term.write(text.replace(/\r?\n/g, "\r\n"));

// State

let py = null; // Pyodide
let rt = null; // runtime.py module
let mode = "loading"; // loading | shell | busy | dashboard
let line = "";
const history = [];
let historyAt = 0;
let textualReady = null; // Promise, started once Python is up
let matplotlibReady = null;
let dash = null;
let dashTimer = null;
let keyQueue = Promise.resolve();

// Boot

async function boot() {
  out(`${C.bold("TimeCard sandbox")}\n`);
  out(C.dim("Starting Python in your browser (about 8 MB the first time)…\n"));
  try {
    const { loadPyodide } = await import(`${PYODIDE_URL}pyodide.mjs`);
    py = await loadPyodide({ indexURL: PYODIDE_URL });
    const manifest = await (await fetch("/py/manifest.json")).json();
    py.FS.mkdirTree("/app/timecard");
    for (const file of manifest.files) {
      const text = await (await fetch(`/py/${file}`)).text();
      py.FS.writeFile(`/app/${file}`, text);
    }
    py.runPython("import sys; sys.path.insert(0, '/app')");
    rt = py.pyimport("tc_web");
    const saved = localStorage.getItem(STORAGE_KEY);
    if (saved) rt.restore(saved);
  } catch (err) {
    out(C.err(`\nCouldn't start Python: ${err.message || err}\n`));
    out("Check your connection and reload the page.\n");
    mode = "failed";
    return;
  }
  // The dashboard needs Textual; fetch it in the background.
  textualReady = py.loadPackage("micropip").then(() => py.pyimport("micropip").install(TEXTUAL));
  textualReady.catch(() => {});

  out(`Ready. This is the real ${C.bold("timecard")} CLI. Type ${C.bold("help")}, or try ${C.bold("demo")} then ${C.bold("timecard")}.\n\n`);
  mode = "shell";
  out(PROMPT);
  setChipsEnabled(true);
}

function save() {
  try {
    localStorage.setItem(STORAGE_KEY, rt.snapshot());
  } catch {
    // Storage full or blocked: the sandbox still works for this visit.
  }
}

// Shell

async function runLine(text) {
  mode = "busy";
  setChipsEnabled(false);
  try {
    const trimmed = text.trim();
    if (/^timecard\s+visualize\b/.test(trimmed) && !matplotlibReady) {
      out(C.dim("Loading matplotlib (about 12 MB, first time only)…\n"));
      matplotlibReady = py.loadPackage("matplotlib");
    }
    if (matplotlibReady && /^timecard\s+visualize\b/.test(trimmed)) await matplotlibReady;

    const result = rt.run(text);
    const [output, action] = result.toJs();
    result.destroy();
    if (output) out(output);
    save();

    if (action === "clear") term.clear();
    if (action === "chart") showChart();
    // A visualize that drew nothing (e.g. nothing logged today) must not
    // leave the previous range's chart on screen.
    else if (/^timecard\s+visualize\b/.test(trimmed)) hideChart();
    if (action === "dashboard") {
      await openDashboard();
      return;
    }
  } catch (err) {
    out(C.err(`${String(err.message || err).split("\n").slice(-2).join("\n")}\n`));
    if (/visualize/.test(text)) matplotlibReady = null;
  }
  backToPrompt();
}

function backToPrompt() {
  mode = "shell";
  setChipsEnabled(true);
  out(PROMPT);
}

function replaceLine(next) {
  // Erase the typed text, then write the new one.
  out("\b \b".repeat([...line].length));
  line = next;
  out(line);
}

function onShellKey(data) {
  if (data === "\r") {
    out("\r\n");
    const text = line;
    line = "";
    if (text.trim()) {
      history.push(text);
      historyAt = history.length;
      runLine(text);
    } else {
      out(PROMPT);
    }
  } else if (data === "\x7f" || data === "\b") {
    if (line) replaceLine([...line].slice(0, -1).join(""));
  } else if (data === "\x03") {
    out("^C\r\n");
    line = "";
    out(PROMPT);
  } else if (data === "\x0c") {
    term.clear();
  } else if (data === "\x1b[A") {
    if (historyAt > 0) replaceLine(history[--historyAt]);
  } else if (data === "\x1b[B") {
    if (historyAt < history.length) {
      historyAt++;
      replaceLine(history[historyAt] ?? "");
    }
  } else if (!data.startsWith("\x1b")) {
    // Typed or pasted text: keep the first line, drop control characters.
    const clean = data.split(/\r|\n/)[0].replace(/[\x00-\x1f\x7f]/g, "");
    line += clean;
    out(clean);
    if (data.includes("\r") && data.indexOf("\r") > 0) onShellKey("\r");
  }
}

// Dashboard

const KEYS = {
  "\r": "enter",
  "\x7f": "backspace",
  "\b": "backspace",
  "\x1b": "escape",
  "\t": "tab",
  " ": "space",
  "\x1b[A": "up",
  "\x1b[B": "down",
  "\x1b[C": "right",
  "\x1b[D": "left",
};

async function openDashboard() {
  if (term.cols < DASH_MIN.cols || term.rows < DASH_MIN.rows) {
    out(
      `The dashboard needs at least ${DASH_MIN.cols}×${DASH_MIN.rows} characters; this window is ${term.cols}×${term.rows}.\n` +
        "Try it on a wider screen. Every other command works here.\n",
    );
    backToPrompt();
    return;
  }
  out(C.dim("Opening the dashboard (loads Textual the first time)…\n"));
  try {
    await textualReady;
    dash = rt.Dashboard();
    await dash.open(term.cols, term.rows);
  } catch (err) {
    out(C.err(`Couldn't open the dashboard: ${String(err.message || err).split("\n").slice(-2).join(" ")}\n`));
    dash = null;
    backToPrompt();
    return;
  }
  mode = "dashboard";
  term.write("\x1b[?1049h\x1b[?25l"); // alternate screen, hide cursor
  draw();
  dashTimer = setInterval(draw, 1000);
}

function draw() {
  if (!dash) return;
  term.write(dash.frame());
}

function onDashboardKey(data) {
  if (data === "\x03") {
    keyQueue = keyQueue.then(() => closeDashboard());
    return;
  }
  const keys = KEYS[data] ? [KEYS[data]] : data.startsWith("\x1b") ? [] : [...data].map((ch) => KEYS[ch] ?? ch);
  for (const key of keys) {
    keyQueue = keyQueue.then(async () => {
      if (!dash) return;
      await dash.press(key);
      save();
      if (!dash.running) await closeDashboard();
      else draw();
    });
  }
}

async function closeDashboard() {
  if (!dash) return;
  clearInterval(dashTimer);
  const closing = dash;
  dash = null;
  await closing.close();
  closing.destroy();
  save();
  term.write("\x1b[?1049l\x1b[?25h");
  out(C.dim("Left the dashboard. Anything still running keeps its time; check with timecard status.\n"));
  backToPrompt();
}

// Page wiring

term.onData((data) => {
  if (mode === "shell") onShellKey(data);
  else if (mode === "dashboard") onDashboardKey(data);
});

let resizeTimer = null;
window.addEventListener("resize", () => {
  clearTimeout(resizeTimer);
  resizeTimer = setTimeout(async () => {
    fit.fit();
    updateNarrowNote();
    if (dash) {
      await dash.resize(term.cols, term.rows);
      draw();
    }
  }, 120);
});

function updateNarrowNote() {
  document.getElementById("narrow-note").hidden = term.cols >= DASH_MIN.cols;
}

const chips = [...document.querySelectorAll(".chip")];
function setChipsEnabled(on) {
  for (const chip of chips) chip.disabled = !on;
}
setChipsEnabled(false);
for (const chip of chips) {
  chip.addEventListener("click", () => {
    if (mode !== "shell") return;
    replaceLine(chip.dataset.cmd);
    term.focus();
    onShellKey("\r");
  });
}

let chartUrl = null;
function showChart() {
  const bytes = rt.chart_bytes().toJs();
  if (chartUrl) URL.revokeObjectURL(chartUrl);
  chartUrl = URL.createObjectURL(new Blob([bytes], { type: "image/png" }));
  document.getElementById("chart-img").src = chartUrl;
  const figure = document.getElementById("chart");
  figure.hidden = false;
  figure.scrollIntoView({ behavior: "smooth", block: "nearest" });
  out(C.dim("The chart is below the terminal.\n"));
}
function hideChart() {
  document.getElementById("chart").hidden = true;
}

document.getElementById("chart-close").addEventListener("click", () => {
  hideChart();
  term.focus();
});

document.getElementById("copy-install").addEventListener("click", async () => {
  const text = document.getElementById("install-cmd").textContent;
  const status = document.getElementById("copied");
  try {
    await navigator.clipboard.writeText(text);
    status.textContent = "Copied. Paste it in your terminal.";
  } catch {
    status.textContent = "Couldn't copy here; select the command above instead.";
  }
});

updateNarrowNote();
term.focus();
boot();
