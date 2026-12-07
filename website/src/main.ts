import "./base.css";
import "./site.css";
import { loadData, type StudyData } from "./data";
import { downloadJson } from "./export";
import { Playback, reducedMotion } from "./playback";
import { readPrefs, writePrefs } from "./prefs";

type Arm = { full: number; mean: number; donor_same: number; donor_opposite: number; d: number };
type Case = { i: number; case: "singular" | "plural"; clean: string; patch: string; "303": Arm; "1013": Arm };
type Size = "303" | "1013";

const PREFS_KEY = "sparse-feature-circuits-bench";
const SVG_NS = "http://www.w3.org/2000/svg";
const status = document.querySelector<HTMLElement>("#status")!;
const errorBox = document.querySelector<HTMLElement>("#error")!;
const app = document.querySelector<HTMLElement>("#app")!;
const $ = <T extends Element>(s: string) => document.querySelector<T>(s)!;

let data: StudyData;
let cases: Case[] = [];
let prefs = { i: 0, size: "303" as Size };
let playback: Playback | undefined;

function claim(id: string): { text: string; display_values: string[] } {
  const c = data.claims.find((x) => x.id === id);
  if (!c) throw new Error(`claim ${id} missing`);
  return c;
}

const fmt = (x: number) => x.toFixed(3);
const tagFor = (c: Case, same: boolean) => ((c.case === "singular") === same ? "sg" : "pl");

function cohortFaith(size: Size): { mean: string; same: string; opp: string } {
  const v = size === "303" ? claim("C2").display_values : claim("C4").display_values;
  return size === "303" ? { mean: v[1], same: v[2], opp: v[3] } : { mean: v[0], same: v[2], opp: v[3] };
}

function renderBars(c: Case, size: Size): void {
  const a = c[size];
  const rows: [string, string, number, string][] = [
    ["Full model", "", a.full, "full"],
    ["Mean ablation", "mix", a.mean, "mean"],
    ["Same-number donor", tagFor(c, true), a.donor_same, "same"],
    ["Opposite-number donor", tagFor(c, false), a.donor_opposite, "opp"],
  ];
  const max = Math.max(1.2, ...rows.map((r) => r[2]));
  const box = $<HTMLElement>("#bars");
  box.replaceChildren();
  for (const [label, tag, value, kind] of rows) {
    const row = document.createElement("div");
    row.className = `bar-row ${kind}`;
    const name = document.createElement("span");
    name.className = "bar-label";
    if (tag) {
      const t = document.createElement("span");
      t.className = `tag ${kind === "opp" ? "opp" : kind === "mean" ? "mix" : ""}`;
      t.textContent = tag;
      name.append(t, " ");
    }
    name.append(label);
    const track = document.createElement("span");
    track.className = "bar-track";
    const fill = document.createElement("span");
    fill.className = "bar-fill";
    fill.style.width = `${(Math.max(0, value) / max) * 100}%`;
    track.append(fill);
    const num = document.createElement("span");
    num.className = "fig bar-value";
    num.textContent = fmt(value);
    row.append(name, track, num);
    box.append(row);
  }
}

function renderStrip(c: Case, size: Size): void {
  const svg = $<SVGSVGElement>("#strip");
  svg.replaceChildren();
  const ds = cases.map((x) => x[size].d);
  const lo = Math.min(-0.1, ...ds);
  const hi = Math.max(0.6, ...ds);
  const x = (v: number) => 16 + ((v - lo) / (hi - lo)) * 608;
  const el = (tag: string, attrs: Record<string, string | number>, text?: string) => {
    const n = document.createElementNS(SVG_NS, tag);
    for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, String(v));
    if (text) n.textContent = text;
    svg.append(n);
    return n;
  };
  el("line", { x1: 16, x2: 624, y1: 84, y2: 84, class: "axis" });
  for (const t of [0, 0.2, 0.4, 0.6]) {
    if (t < lo || t > hi) continue;
    el("line", { x1: x(t), x2: x(t), y1: 84, y2: 90, class: "axis" });
    el("text", { x: x(t), y: 108, class: "tick", "text-anchor": "middle" }, t.toFixed(1));
  }
  for (const v of ds) el("line", { x1: x(v), x2: x(v), y1: 40, y2: 76, class: "dtick" });
  const mean = size === "303" ? Number(claim("C1").display_values[1]) : Number(claim("C3").display_values[1]);
  el("line", { x1: x(mean), x2: x(mean), y1: 20, y2: 80, class: "meanline" });
  el("text", { x: x(mean) + 6, y: 30, class: "tick" }, `mean ${mean.toFixed(3)}`);
  el("line", { x1: x(c[size].d), x2: x(c[size].d), y1: 36, y2: 80, class: "selected" });
  $<HTMLElement>("#strip-desc").textContent =
    `${cases.length} test pairs at ${size} nodes, one tick each; the dark rule is the cohort mean, the accent tick is the selected pair at ${fmt(c[size].d)}.`;
}

function render(): void {
  const c = cases[prefs.i];
  const size = prefs.size;
  $<HTMLSelectElement>("#case-select").value = String(c.i);
  document.querySelectorAll<HTMLInputElement>("input[name=size]").forEach((r) => { r.checked = r.value === size; });
  $<HTMLElement>("#pair-text").textContent = `${c.clean}  /  ${c.patch}  (${c.case} subject)`;
  renderBars(c, size);
  const a = c[size];
  $<HTMLElement>("#result").textContent = `Donor gap for this pair at ${size} nodes: ${fmt(a.d)} (same-number ${fmt(a.donor_same)} minus opposite-number ${fmt(a.donor_opposite)}).`;
  const f = cohortFaith(size);
  $<HTMLElement>("#compare").textContent = `Cohort at ${size} nodes, ${cases.length} pairs: mean ablation ${f.mean}, same-number donor ${f.same}, opposite-number donor ${f.opp}.`;
  renderStrip(c, size);
  writePrefs(PREFS_KEY, prefs);
}

function tourOrder(size: Size): number[] {
  const sorted = [...cases].sort((p, q) => p[size].d - q[size].d);
  const n = 8;
  return Array.from({ length: n }, (_, k) => sorted[Math.round((k * (sorted.length - 1)) / (n - 1))].i);
}

function setup(): void {
  cases = data.cases as Case[];
  const saved = readPrefs(PREFS_KEY, prefs);
  prefs = {
    i: Number.isInteger(saved.i) && saved.i >= 0 && saved.i < cases.length ? saved.i : 0,
    size: saved.size === "1013" ? "1013" : "303",
  };
  const sel = $<HTMLSelectElement>("#case-select");
  sel.replaceChildren(...cases.map((c) => new Option(`${c.clean} / ${c.patch}`, String(c.i))));
  sel.addEventListener("change", () => { prefs.i = Number(sel.value); render(); });
  document.querySelectorAll<HTMLInputElement>("input[name=size]").forEach((r) =>
    r.addEventListener("change", () => { if (r.checked) { prefs.size = r.value as Size; render(); } }));

  const b = claim("C7").display_values;
  const list = $<HTMLElement>("#baseline-list");
  list.replaceChildren(...[
    `Mean-ablation faithfulness ${b[1]} at ${b[2]} nodes, ${b[3]} at ${b[4]} nodes and ${b[5]} at ${b[6]} nodes, on ${b[0]} development pairs.`,
    "Faithfulness rose with circuit size, the ordering in the paper's Figure 3, and stayed within the tolerance we wrote down before running.",
  ].map((t) => { const li = document.createElement("li"); li.textContent = t; return li; }));
  $<HTMLElement>("#hash-line").textContent = `Data file sha256 ${data.data_sha256}, package version ${data.package_version}.`;

  const play = $<HTMLButtonElement>("#play");
  const stateEl = $<HTMLElement>("#playstate");
  const syncMotion = () => { play.hidden = reducedMotion.matches; $<HTMLButtonElement>("#pause").hidden = reducedMotion.matches; };
  syncMotion();
  reducedMotion.addEventListener("change", syncMotion);
  let order = tourOrder(prefs.size);
  playback = new Playback(order.length, 1500, (k) => { prefs.i = order[k]; render(); }, (s) => { stateEl.textContent = s; });
  play.addEventListener("click", () => {
    if (stateEl.textContent === "done" || stateEl.textContent === "paused") { order = tourOrder(prefs.size); }
    if (stateEl.textContent === "done") playback!.reset();
    playback!.play();
  });
  $<HTMLButtonElement>("#pause").addEventListener("click", () => playback!.pause());

  $<HTMLButtonElement>("#export").addEventListener("click", () => {
    const c = cases[prefs.i];
    downloadJson(`sparse-feature-circuits-pair-${c.i}.json`, { pair: { i: c.i, case: c.case, clean: c.clean, patch: c.patch }, circuit_nodes: prefs.size, values: c[prefs.size] }, data, ["C1", "C2", "C3", "C4"]);
  });
  render();
}

async function start(): Promise<void> {
  status.hidden = false;
  status.setAttribute("aria-busy", "true");
  status.textContent = "Loading saved results";
  errorBox.hidden = true;
  try {
    data = await loadData();
    if (!Array.isArray(data.cases) || data.cases.length === 0) throw new Error("no cases");
    setup();
    app.hidden = false;
    app.setAttribute("data-ready", "");
    status.setAttribute("aria-busy", "false");
    status.textContent = "Saved results loaded";
  } catch {
    status.setAttribute("aria-busy", "false");
    status.textContent = "";
    errorBox.hidden = false;
  }
}

document.querySelector("#retry")!.addEventListener("click", () => void start());
void start();
