// Bipagem: Enter envia, limpa e volta o foco; leituras em sequência entram numa fila.
(function () {
  var campo = document.getElementById("bip");
  if (!campo) return;
  var msg = document.getElementById("bip-msg"), total = document.getElementById("total"),
      lista = document.getElementById("lista"), url = campo.dataset.url, fila = [], enviando = false, audio;

  function som(ok) {
    try {
      audio = audio || new (window.AudioContext || window.webkitAudioContext)();
      var o = audio.createOscillator(), g = audio.createGain();
      o.frequency.value = ok ? 1200 : 220; o.type = ok ? "sine" : "square";
      g.gain.value = 0.15; o.connect(g); g.connect(audio.destination);
      o.start(); o.stop(audio.currentTime + (ok ? 0.12 : 0.45));
    } catch (e) { /* sem áudio */ }
  }

  function mostrar(r) {
    msg.textContent = r.mensagem;
    msg.className = "bip-msg " + (r.ok ? "ok" : "erro");
    som(r.ok);
    if (r.ok) {
      total.textContent = r.total;
      var tr = document.createElement("tr");
      [r.nota.numero, r.nota.emitente, r.nota.horario].forEach(function (v) {
        var td = document.createElement("td"); td.textContent = v; tr.appendChild(td);
      });
      var td = document.createElement("td");
      td.innerHTML = '<form method="post" class="inline" action="' + url.replace(/bipar$/, "notas/" + r.nota.id + "/remover") +
                     '"><button class="btn pequeno">Remover</button></form>';
      tr.appendChild(td);
      var cab = lista.querySelector("tr");
      cab.parentNode.insertBefore(tr, cab.nextSibling);
    }
  }

  function proxima() {
    if (enviando || !fila.length) return;
    enviando = true;
    var chave = fila.shift();
    fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ chave: chave }) })
      .then(function (resp) {
        if (resp.redirected || resp.status === 401 || resp.status === 403) throw new Error("sessao");
        return resp.json();
      })
      .then(mostrar)
      .catch(function () { mostrar({ ok: false, mensagem: "Falha de comunicação. Verifique a rede e bipe de novo." }); })
      .finally(function () { enviando = false; proxima(); });
  }

  campo.addEventListener("keydown", function (e) {
    if (e.key !== "Enter") return;
    e.preventDefault();
    var v = campo.value.trim();
    campo.value = "";
    campo.focus();
    if (!v) return;
    fila.push(v);
    proxima();
  });
  // Mantém o foco no campo, a menos que o usuário esteja usando outro campo do formulário.
  document.addEventListener("click", function (e) {
    if (!e.target.closest("input, textarea, select, button, a")) campo.focus();
  });
})();
