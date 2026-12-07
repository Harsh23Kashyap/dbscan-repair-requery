import "./base.css";
import "./site.css";
import { loadData, type StudyData } from "./data";
import { readPrefs, writePrefs } from "./prefs";
import { Playback } from "./playback";
import { downloadJson } from "./export";

interface Run {
  id: string;
  name: string;
  what: string;
  alpha: string;
  claim_ids: string[];
  evidence: string[];
  recovery_share: number;
  display: Record<string, string>;
}
interface Data extends StudyData {
  runs: Run[];
  pool: { points: number; lost_points: number; useful_share: number; no_effect_share: number };
}

const PREFS_KEY = "laf-repair-runs";
const SVG = "http://www.w3.org/2000/svg";
const status = document.querySelector<HTMLElement>("#status")!;
const errorBox = document.querySelector<HTMLElement>("#error")!;
const app = document.querySelector<HTMLElement>("#app")!;

function el(tag: string, attrs: Record<string, string | number> = {}, parent?: Element): SVGElement {
  const node = document.createElementNS(SVG, tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, String(v));
  if (parent) parent.appendChild(node);
  return node;
}

// Schematic neighbourhood in SVG units. F is the skipped core point the repair flags; L1 and L2 lie only inside its ring.
const F = { x: 210, y: 150 };
const EXECUTED = [{ x: 150, y: 110 }, { x: 160, y: 200 }, { x: 255, y: 92 }, { x: 140, y: 158 }, { x: 205, y: 222 }];
const SKIPPED = [{ x: 330, y: 240 }, { x: 92, y: 62 }];
const LOST = [{ x: 268, y: 186 }, { x: 278, y: 160 }];
const R = 62;

function drawPlate(host: HTMLElement, label: string): SVGElement {
  const svg = el("svg", { viewBox: "0 0 400 300", role: "img", "aria-label": label });
  const rings = el("g", { class: "rings" }, svg);
  for (const p of EXECUTED) el("circle", { cx: p.x, cy: p.y, r: R, class: "ring ran" }, rings);
  for (const p of SKIPPED) el("circle", { cx: p.x, cy: p.y, r: R, class: "ring skipped" }, rings);
  el("circle", { cx: F.x, cy: F.y, r: R, class: "ring flagged-ring" }, rings);
  const dots = el("g", {}, svg);
  for (const p of [...EXECUTED, ...SKIPPED]) el("circle", { cx: p.x, cy: p.y, r: 5, class: "pt" }, dots);
  for (const p of LOST) el("circle", { cx: p.x, cy: p.y, r: 6, class: "pt lost" }, dots);
  el("circle", { cx: F.x, cy: F.y, r: 7, class: "pt flagged" }, dots);
  host.replaceChildren(svg);
  return svg;
}

function drawChart(host: HTMLElement, data: Data): void {
  const max = 0.22;
  const pct = (v: number) => `${(v / max) * 100}%`;
  const list = document.createElement("ul");
  list.className = "bars";
  list.setAttribute("aria-label", "Recovery share of the lost points for each run, with the sealed thresholds");
  const scale = document.createElement("li");
  scale.className = "bar-row scale";
  scale.setAttribute("aria-hidden", "true");
  scale.innerHTML = `<span></span><span class="track"><span class="tick" style="left:${pct(data.pool.no_effect_share)}">0.05</span><span class="tick end" style="left:${pct(data.pool.useful_share)}">0.20</span></span><span></span>`;
  list.appendChild(scale);
  for (const r of data.runs) {
    const li = document.createElement("li");
    li.className = "bar-row";
    const name = document.createElement("span");
    name.className = "row-label";
    name.textContent = r.name;
    const track = document.createElement("span");
    track.className = "track";
    for (const v of [data.pool.no_effect_share, data.pool.useful_share]) {
      const rule = document.createElement("span");
      rule.className = "threshold";
      rule.style.left = pct(v);
      track.appendChild(rule);
    }
    const bar = document.createElement("span");
    bar.className = r.id === "extension" ? "bar ext" : "bar";
    bar.style.width = `max(2px, ${pct(r.recovery_share)})`;
    track.appendChild(bar);
    const val = document.createElement("span");
    val.className = "value";
    val.textContent = `${r.display.recovery_share}, ${r.display.recovered} of ${data.pool.lost_points.toLocaleString("en-US")}`;
    li.append(name, track, val);
    list.appendChild(li);
  }
  host.replaceChildren(list);
}

const MEASURES: [string, string][] = [
  ["recovered", "Lost points recovered, of 614, evaluation pool"],
  ["recovery_share", "Recovery share, evaluation pool"],
  ["pool_ari", "ARI against exact DBSCAN, evaluation pool"],
  ["pool_ami", "AMI against exact DBSCAN, evaluation pool"],
  ["skipped_queries", "Range queries skipped, full split"],
  ["extra_queries", "Extra range queries over the control, full split"],
];

function render(data: Data): void {
  const byId = new Map(data.runs.map((r) => [r.id, r]));
  const claims = new Map(data.claims.map((c) => [c.id, c]));
  drawPlate(document.querySelector("#hero-plate")!, "Schematic: five executed range queries reach a skipped core point, which the repair flags; two lost points lie only inside its ring").setAttribute("data-step", "2");
  const walkSvg = drawPlate(document.querySelector("#walk-plate")!, "Schematic of the four walkthrough steps");
  drawChart(document.querySelector("#chart")!, data);
  document.querySelector("#data-hash")!.textContent = data.data_sha256;

  const steps = Array.from(document.querySelectorAll<HTMLElement>("#walk-steps li"));
  const playstate = document.querySelector<HTMLElement>("#playstate")!;
  const showStep = (i: number) => {
    steps.forEach((li, j) => (j === i ? li.setAttribute("aria-current", "step") : li.removeAttribute("aria-current")));
    walkSvg.setAttribute("data-step", String(i));
  };
  const playback = new Playback(steps.length, 1800, showStep, (s) => (playstate.textContent = s));
  document.querySelector("#play")!.addEventListener("click", () => playback.play());
  document.querySelector("#pause")!.addEventListener("click", () => playback.pause());
  document.querySelector("#reset")!.addEventListener("click", () => playback.reset());
  showStep(0);

  const prefs = readPrefs(PREFS_KEY, { run: "extension", cmp: "budget" });
  if (!byId.has(prefs.run)) prefs.run = "extension";
  if (!byId.has(prefs.cmp)) prefs.cmp = "budget";

  const cmpInputs = Array.from(document.querySelectorAll<HTMLInputElement>("input[name=cmp]"));
  const update = () => {
    // A run compared with itself says nothing, so the inspected run is disabled under "Compare with".
    if (prefs.cmp === prefs.run) {
      prefs.cmp = prefs.run === "control" ? "extension" : "control";
      writePrefs(PREFS_KEY, prefs);
    }
    cmpInputs.forEach((input) => {
      input.disabled = input.value === prefs.run;
      input.checked = input.value === prefs.cmp;
    });
    const a = byId.get(prefs.run)!, b = byId.get(prefs.cmp)!;
    document.querySelector("#evidence-title")!.textContent = a.name;
    document.querySelector("#evidence-what")!.textContent = `${a.name}: ${a.what}, alpha ${a.alpha}.`;
    document.querySelector("#evidence-label")!.textContent = a.claim_ids.map((id) => claims.get(id)?.label).filter((v, i, xs) => v && xs.indexOf(v) === i).join("; ");
    document.querySelector("#evidence-files")!.textContent = a.evidence.join(", ");
    const list = document.querySelector("#evidence-claims")!;
    list.replaceChildren(...a.claim_ids.map((id) => {
      const li = document.createElement("li");
      li.textContent = `${id}: ${claims.get(id)?.text ?? ""}`;
      return li;
    }));
    document.querySelector("#cmp-head")!.textContent = `${a.name} compared with ${b.name.toLowerCase()}`;
    document.querySelector("#col-a")!.textContent = a.name;
    document.querySelector("#col-b")!.textContent = b.name;
    document.querySelector("#compare-body")!.replaceChildren(...MEASURES.map(([key, label]) => {
      const tr = document.createElement("tr");
      const th = document.createElement("th");
      th.scope = "row";
      th.textContent = label;
      const ca = document.createElement("td"), cb = document.createElement("td");
      ca.textContent = a.display[key];
      cb.textContent = b.display[key];
      tr.append(th, ca, cb);
      return tr;
    }));
  };
  for (const name of ["run", "cmp"] as const) {
    document.querySelectorAll<HTMLInputElement>(`input[name=${name}]`).forEach((input) => {
      input.checked = input.value === prefs[name];
      input.addEventListener("change", () => {
        prefs[name] = input.value;
        writePrefs(PREFS_KEY, prefs);
        update();
      });
    });
  }
  update();

  document.querySelector("#export")!.addEventListener("click", () => {
    const a = byId.get(prefs.run)!, b = byId.get(prefs.cmp)!;
    const ids = [...new Set([...a.claim_ids, ...b.claim_ids])];
    downloadJson(`laf-repair-${a.id}-vs-${b.id}.json`, {
      kind: "laf-repair-run-comparison",
      run_a: a.id,
      run_b: b.id,
      rows: MEASURES.map(([key, label]) => ({ measure: key, label, a: a.display[key], b: b.display[key] })),
    }, data, ids);
    document.querySelector("#export-note")!.textContent = `Exported ${a.name} against ${b.name.toLowerCase()}. Check it with python3 website/tools/check_export.py <file>.`;
  });
}

async function start(): Promise<void> {
  status.setAttribute("aria-busy", "true");
  status.textContent = "Loading saved results";
  errorBox.hidden = true;
  try {
    const data = (await loadData()) as Data;
    render(data);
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
