(() => {
  const canvas = document.getElementById("hero-scores"),
    ctx = canvas.getContext("2d"),
    input = document.getElementById("scrub");
  const pts = sampleVectors(ecgModel, "wave").map(
    (v) => scoreVector(v, ecgModel).score,
  );
  const min = Math.min(...pts),
    max = Math.max(...pts);
  const X = (i) => 10 + (940 * i) / (pts.length - 1),
    Y = (v) => 180 - (160 * (v - min)) / (max - min);
  function render(i) {
    ctx.clearRect(0, 0, 960, 200);
    ctx.strokeStyle = "#303341";
    ctx.lineWidth = 1;
    for (let j = 0; j < 6; j++) {
      ctx.beginPath();
      ctx.moveTo(0, 10 + 36 * j);
      ctx.lineTo(960, 10 + 36 * j);
      ctx.stroke();
    }
    ctx.beginPath();
    pts.forEach((v, k) => ctx.lineTo(X(k), Y(v)));
    ctx.strokeStyle = "#a7b5ff";
    ctx.lineWidth = 3;
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(X(i), 0);
    ctx.lineTo(X(i), 200);
    ctx.strokeStyle = "#899afd";
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(X(i), Y(pts[i]), 8, 0, 2 * Math.PI);
    ctx.fillStyle = "#eee";
    ctx.fill();
    document.getElementById("hero-score").textContent = pts[i].toFixed(3);
    document.getElementById("hero-vector").textContent =
      "Input " + (i + 1) + " / 30";
  }
  input.oninput = () => render(input.value - 1);
  canvas.onpointermove = (e) => {
    if (e.pointerType === "mouse") {
      input.value =
        1 + Math.round(((pts.length - 1) * e.offsetX) / canvas.clientWidth);
      render(input.value - 1);
    }
  };
  render(input.value - 1);
})();
