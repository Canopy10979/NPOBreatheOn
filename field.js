// The hero illustrations are procedural artwork, independent of the ECG model.
(() => {
  const canvas = document.querySelector("[data-field]");
  if (!canvas) return;
  const ctx = canvas.getContext("2d"),
    kind = canvas.dataset.field,
    tau = 2 * Math.PI;
  const button = canvas.parentNode.querySelector("button");
  const motion = matchMedia("(prefers-reduced-motion: reduce)");
  let paused = motion.matches,
    visible = false,
    frame,
    elapsed = 0,
    last = 0;
  let seed = 44;
  function rand() {
    seed = (seed * 16807) % 2147483647;
    return seed / 2147483647;
  }
  const points = [];
  function point(x, y, z, c) {
    points.push([x, y, z, c]);
  }
  if (kind === "lungs") {
    // Curved surfaces swept around a central axis, one section per ring.
    for (const side of [-1, 1]) {
      for (let r = 1; r <= 104; r++) {
        const v = r / 105;
        for (let a = 0; a < 144; a++) {
          const u = (a * tau) / 144 + 0.55 * v;
          const width =
            186 * Math.pow(Math.sin(v * Math.PI), 0.31) * (0.63 + 0.58 * v);
          const outer = Math.cos(u);
          const x =
            side *
            (43 +
              width * (1 + outer) +
              48 * (1 - v) ** 4 +
              12 * Math.sin(5 * v) +
              (side === 1
                ? 34 * Math.exp(-((v - 0.68) ** 2) / 0.018) * (1 - outer)
                : 0));
          const y =
            -288 +
            580 * v +
            v * v * (55 * outer + 42 * Math.sin(u)) +
            10 * Math.sin(5 * v + u);
          point(
            x,
            y,
            Math.sin(u) * width * 0.82,
            0.14 +
              0.61 * Math.pow(Math.abs(outer), 5) +
              0.2 * Math.sin(8 * u + 12 * v) +
              0.14 * rand(),
          );
        }
      }
      function branch(x, y, z, dx, dy, depth) {
        const dz = (rand() - 0.5) * 95;
        for (let k = 0; k < depth * 10; k++) {
          const t = k / (10 * depth),
            w = depth * 2.2;
          const px = x + t * dx + w * (rand() - 0.5),
            py = y + t * dy + w * (rand() - 0.5);
          const boundary =
            side === 1 ? 52 + 59 * Math.exp(-((py - 100) ** 2) / 6800) : 48;
          if (
            depth === 6 ||
            (side * px > boundary && side * px < 301 + py * 0.28 && py < 234)
          )
            point(px, py, z + dz * t, 0.6 + rand() * 0.35);
        }
        if (depth < 2) return;
        for (const sign of [-1, 1]) {
          const a = Math.atan2(dy, dx) + sign * (0.32 + rand() * 0.65),
            l = Math.hypot(dx, dy) * 0.72;
          branch(
            x + dx,
            y + dy,
            z + dz,
            l * Math.cos(a),
            l * Math.sin(a),
            depth - 1,
          );
        }
      }
      branch(0, -97, 0, side * 112, 76, 6);
      branch(side * 112, -21, 0, side * 33, 116, 5);
    }
    for (let i = 0; i < 55; i++)
      for (let j = 0; j < 42; j++) {
        const u = (tau * j) / 42;
        point(
          20 * Math.sin(u),
          -360 + i * 5,
          20 * Math.cos(u),
          0.15 + 0.5 * rand(),
        );
      }
  } else {
    for (let j = 0; j < 78; j++)
      for (let i = 0; i < 136; i++) {
        const u = (tau * i) / 136,
          v = (tau * j) / 78;
        if (kind === "resources" || kind === "contact") {
          const x = (i - 68) * 5.9;
          point(
            x,
            Math.sin(0.019 * x + v * 0.48) *
              (kind === "contact" ? 180 : 95) *
              Math.exp(-(x * x) / 120000) +
              Math.cos(0.009 * x + v) * 90,
            80 * Math.sin(v),
            0.55 + 0.3 * Math.sin(u + v),
          );
        } else if (kind === "tracker" || kind === "programs") {
          const t = v / 2,
            r = 298 + (kind === "programs" ? 42 * Math.cos(u * 4 + t * 6) : 0);
          point(
            r * Math.cos(u) * Math.sin(t),
            r * Math.cos(t),
            r * Math.sin(u) * Math.sin(t),
            0.48 + 0.34 * Math.sin(u * 3 + t),
          );
        } else {
          const r = 215 + 93 * Math.cos(v + 3 * u);
          point(
            r * Math.cos(u),
            r * Math.sin(u) * 0.86,
            130 * Math.sin(v + 3 * u),
            0.5 + 0.32 * Math.cos(u + v),
          );
        }
      }
  }
  const palette = Array.from(
    { length: 32 },
    (_, i) =>
      "rgba(" +
      (113 + i * 4) +
      "," +
      (134 + i * 3) +
      ",255," +
      (0.08 + i * 0.029) +
      ")",
  );
  function draw() {
    const t = elapsed / 1000,
      lungs = kind === "lungs",
      breath = (1 - Math.cos(t * 1.15)) / 2;
    const angle = lungs ? 0.073 * Math.sin(0.74 * t) : 0.25 * t + 0.32,
      sa = Math.sin(angle),
      ca = Math.cos(angle);
    ctx.clearRect(0, 0, 1000, 820);
    ctx.globalCompositeOperation = "lighter";
    for (const [x, y, z, c] of points) {
      const signal = kind === "resources" || kind === "contact";
      const a = signal ? x : x * ca - z * sa,
        b = signal ? z * Math.sin(angle * 3) : x * sa + z * ca;
      const d = 1 + b / 2000;
      const X = 500 + a * d * (lungs ? 0.94 + 0.06 * breath : 1),
        Y =
          403 +
          (lungs ? y + (y + 310) * 0.035 * breath : y * 0.94 + b * 0.32) * d;
      const shade = Math.min(31, Math.max(0, Math.round(c * 27 + b / 20)));
      ctx.fillStyle = palette[shade];
      const w = shade > 21 ? 3 : 2;
      ctx.fillRect(X, Y, w, w);
    }
    ctx.globalCompositeOperation = "source-over";
  }
  function loop(time) {
    if (!last || time - last >= 40) {
      elapsed += last ? Math.min(80, time - last) : 0;
      last = time;
      draw();
    }
    frame = requestAnimationFrame(loop);
  }
  function sync() {
    cancelAnimationFrame(frame);
    last = 0;
    button.textContent = paused ? "▶︎" : "Ⅱ";
    button.setAttribute(
      "aria-label",
      paused ? "Play animation" : "Pause animation",
    );
    if (visible && !paused && !document.hidden)
      frame = requestAnimationFrame(loop);
  }
  button.onclick = () => {
    paused = !paused;
    sync();
  };
  motion.addEventListener("change", () => {
    paused = motion.matches;
    sync();
  });
  document.addEventListener("visibilitychange", sync);
  draw();
  sync();
  new IntersectionObserver(([e]) => {
    visible = e.isIntersecting;
    sync();
  }).observe(canvas);
})();
