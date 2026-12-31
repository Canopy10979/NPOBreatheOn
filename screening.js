"use strict";
// Browser-only inference; model constants match the pinned GitHub artifact.
function scoreVector(vector, model) {
  if (vector.length !== model.features.length)
    throw Error("Expected exactly 64 features.");
  let value = model.bias,
    missing = 0;
  vector.forEach((entry, j) => {
    if (entry === null) missing++;
    const x = entry === null ? model.median[j] : entry;
    if (!Number.isFinite(x)) throw Error("Invalid numeric feature.");
    value += (model.weights[j] * (x - model.mean[j])) / model.scale[j];
  });
  if (missing === vector.length || !Number.isFinite(value))
    throw Error("Empty or out-of-range feature vector.");
  return { score: value, missing };
}
function sampleVectors(model, scenario) {
  const center = model.mean;
  if (scenario === "center") return [center.slice()];
  return Array.from({ length: 30 }, (_, i) =>
    center.map((x, j) => {
      if (scenario === "perturb")
        return (
          x +
          (model.features[j] === "r_hf"
            ? ((i - 14.5) / 10) * model.scale[j]
            : 0)
        );
      return (
        x +
        Math.min(Math.abs(x), model.scale[j]) *
          (0.3 * Math.sin(i * 0.35 + j * 1.7) + 0.1 * Math.cos(i + j))
      );
    }),
  );
}
function scoreCsv(text, model) {
  const lines = text
    .trim()
    .replace(/^\uFEFF/, "")
    .split(/\r?\n/);
  const header = lines
    .shift()
    .split(",")
    .map((s) => s.trim());
  const columns = model.features.map((name) => header.indexOf(name));
  if (
    header.length !== 64 ||
    columns.includes(-1) ||
    new Set(header).size !== 64
  )
    throw Error(
      "Expected exactly the 64 model feature columns, without extra data.",
    );
  if (!lines.length || lines.length > 15000)
    throw Error("Choose a file containing 1–15,000 synthetic rows.");
  return lines.map((line, i) => {
    const fields = line.split(",");
    if (fields.length !== 64)
      throw Error("Wrong column count on row " + (i + 2) + ".");
    return scoreVector(
      columns.map((col) => {
        const raw = fields[col].trim();
        if (!raw) return null;
        if (!/^[+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?$/i.test(raw))
          throw Error("Invalid value on row " + (i + 2) + ".");
        return Number(raw);
      }),
      model,
    );
  });
}
function initResearch(model) {
  const el = (id) => document.getElementById(id);
  const file = el("file"),
    status = el("status"),
    result = el("result"),
    waiting = el("waiting"),
    canvas = el("plot"),
    table = result.querySelector("tbody");
  let version = 0;
  let url = null;
  const initial = status.textContent;
  function template() {
    if (url) URL.revokeObjectURL(url);
    const rows = sampleVectors(model, "wave").map((x) => x.join(","));
    url = URL.createObjectURL(
      new Blob([[model.features.join(","), ...rows].join("\n")], {
        type: "text/csv",
      }),
    );
    el("template").href = url;
  }
  template();
  function clear() {
    version++;
    status.textContent = initial;
    result.hidden = true;
    waiting.hidden = false;
    el("reset").hidden = true;
    table.replaceChildren();
    file.value = "";
  }
  function draw(scores) {
    const ctx = canvas.getContext("2d");
    const W = canvas.width,
      H = canvas.height;
    const min = Math.min(0, ...scores.map((r) => r.score)),
      max = Math.max(0, ...scores.map((r) => r.score)),
      span = Math.max(max - min, 0.5);
    const lo = min - span * 0.12,
      hi = max + span * 0.12;
    const top = 20,
      bottom = H - 35,
      left = 63;
    const y = (v) => top + ((hi - v) / (hi - lo)) * (bottom - top);
    const zero = y(0);
    ctx.clearRect(0, 0, W, H);
    ctx.font = "14px Arial";
    ctx.fillStyle = "#b8c1dc";
    ctx.strokeStyle = "#353945";
    for (let i = 0; i <= 4; i++) {
      const v = lo + ((hi - lo) * i) / 4,
        yy = y(v);
      ctx.beginPath();
      ctx.moveTo(left, yy);
      ctx.lineTo(W - 15, yy);
      ctx.stroke();
      ctx.fillText(v.toFixed(2), 8, yy + 5);
    }
    ctx.strokeStyle = "#9aa7be";
    ctx.beginPath();
    ctx.moveTo(left, zero);
    ctx.lineTo(W - 15, zero);
    ctx.stroke();
    const step = (W - left - 15) / scores.length;
    scores.forEach(({ score }, i) => {
      const yv = y(score);
      ctx.fillStyle = score >= 0 ? "#a6b4ff" : "#7dc9d6";
      ctx.fillRect(
        left + i * step + step * 0.07,
        Math.min(yv, zero),
        Math.max(0.75, step * 0.86),
        Math.max(1, Math.abs(yv - zero)),
      );
    });
    ctx.fillStyle = "#b8c1dc";
    ctx.fillText("Synthetic feature vectors in order", left, H - 8);
  }
  function render(scores, title) {
    el("source").textContent = title;
    el("row-count").textContent = scores.length + " vectors";
    status.textContent =
      "Completed locally. " +
      scores.filter((r) => r.missing).length +
      " rows used median imputation.";
    waiting.hidden = true;
    result.hidden = false;
    el("reset").hidden = false;
    const rows = document.createDocumentFragment();
    scores.forEach(({ score, missing }, i) => {
      const row = document.createElement("tr");
      row.insertCell().textContent = String(i + 1);
      row.insertCell().textContent = score.toFixed(4);
      row.insertCell().textContent = String(missing);
      rows.append(row);
    });
    table.replaceChildren(rows);
    draw(scores);
  }
  function fail(e) {
    clear();
    status.textContent = e.message || "Unable to score this file.";
  }
  el("sample").addEventListener("click", () => {
    clear();
    try {
      const scenario = el("scenario").value;
      render(
        sampleVectors(model, scenario).map((v) => scoreVector(v, model)),
        el("scenario").selectedOptions[0].textContent,
      );
    } catch (e) {
      fail(e);
    }
  });
  el("reset").addEventListener("click", clear);
  el("synthetic-confirm").addEventListener("change", () => {
    el("choose").disabled = !el("synthetic-confirm").checked;
  });
  el("choose").addEventListener("click", () => {
    if (el("synthetic-confirm").checked) file.click();
  });
  file.addEventListener("change", async () => {
    const csv = file.files[0];
    if (!csv) return;
    clear();
    if (!el("synthetic-confirm").checked) {
      status.textContent = "Confirm the file contains only synthetic data.";
      return;
    }
    if (csv.size > 20000000 || !/\.csv$/i.test(csv.name)) {
      status.textContent = "Choose a CSV smaller than 20 MB.";
      return;
    }
    const token = version;
    status.textContent = "Reading synthetic file locally…";
    el("reset").hidden = false;
    try {
      const text = await csv.text();
      if (token === version) render(scoreCsv(text, model), "Synthetic CSV");
    } catch (e) {
      if (token === version) fail(e);
    }
  });
  window.addEventListener("pagehide", () => {
    if (url) URL.revokeObjectURL(url);
  });
}
if (typeof document !== "undefined" && document.getElementById("sample"))
  initResearch(ecgModel);
