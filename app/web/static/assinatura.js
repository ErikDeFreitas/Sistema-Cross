// Quadro de assinatura (Pointer Events: dedo, caneta e mouse).
(function () {
  var canvas = document.getElementById("quadro"), btn = document.getElementById("confirmar"),
      limpar = document.getElementById("limpar"), msg = document.getElementById("ass-msg"),
      ctx = canvas.getContext("2d"), desenhando = false, temTraco = false, ultimo = null;

  function preparar() {
    var r = canvas.getBoundingClientRect(), escala = window.devicePixelRatio || 1;
    canvas.width = Math.round(r.width * escala);
    canvas.height = Math.round(r.height * escala);
    ctx.setTransform(escala, 0, 0, escala, 0, 0);
    ctx.fillStyle = "#FFFFFF";
    ctx.fillRect(0, 0, r.width, r.height);
    ctx.lineWidth = 3; ctx.lineCap = "round"; ctx.lineJoin = "round"; ctx.strokeStyle = "#111827";
    temTraco = false; btn.disabled = true;
  }
  function ponto(e) { var r = canvas.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; }

  canvas.addEventListener("pointerdown", function (e) {
    e.preventDefault(); canvas.setPointerCapture(e.pointerId); desenhando = true; ultimo = ponto(e);
    ctx.beginPath(); ctx.arc(ultimo.x, ultimo.y, 1.5, 0, Math.PI * 2); ctx.fillStyle = "#111827"; ctx.fill();
  });
  canvas.addEventListener("pointermove", function (e) {
    if (!desenhando) return;
    var p = ponto(e);
    ctx.beginPath(); ctx.moveTo(ultimo.x, ultimo.y); ctx.lineTo(p.x, p.y); ctx.stroke();
    ultimo = p; temTraco = true; btn.disabled = false;
  });
  ["pointerup", "pointercancel", "pointerleave"].forEach(function (ev) {
    canvas.addEventListener(ev, function () { desenhando = false; });
  });
  limpar.addEventListener("click", function () { preparar(); msg.textContent = ""; });

  btn.addEventListener("click", function () {
    if (!temTraco) return;
    btn.disabled = true; limpar.disabled = true;
    msg.className = "bip-msg"; msg.textContent = "Enviando...";
    fetch(btn.dataset.url, { method: "POST", headers: { "Content-Type": "application/json" },
                             body: JSON.stringify({ imagem: canvas.toDataURL("image/png"), versao: parseInt(btn.dataset.versao, 10) }) })
      .then(function (r) { return r.json(); })
      .then(function (r) {
        if (r.ok) {
          msg.className = "bip-msg ok"; msg.textContent = "Assinatura registrada";
          setTimeout(function () { location.href = "/tablet"; }, 2000);
        } else {
          msg.className = "bip-msg erro"; msg.textContent = r.mensagem; btn.disabled = false; limpar.disabled = false;
        }
      })
      .catch(function () {
        msg.className = "bip-msg erro"; msg.textContent = "Falha de comunicação. Tente de novo.";
        btn.disabled = false; limpar.disabled = false;
      });
  });
  window.addEventListener("resize", function () { if (!temTraco) preparar(); });
  preparar();
})();
