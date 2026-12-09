// Ordena tabelas .ordenavel ao clicar no título da coluna (clicar de novo inverte).
// Cada célula pode ter data-ordem com o valor usado para ordenar; <th data-tipo="numero"> compara como número.
document.querySelectorAll("table.ordenavel").forEach(function (tabela) {
  var titulos = tabela.querySelectorAll("thead th");
  titulos.forEach(function (th, coluna) {
    var botao = th.querySelector("button");
    if (!botao) return;
    botao.addEventListener("click", function () {
      var crescente = th.getAttribute("aria-sort") !== "ascending";
      var numero = th.dataset.tipo === "numero";
      var corpo = tabela.tBodies[0];
      var linhas = Array.prototype.slice.call(corpo.rows);
      function valor(tr) {
        var td = tr.cells[coluna];
        var v = td.dataset.ordem !== undefined ? td.dataset.ordem : td.textContent.trim();
        return numero ? parseFloat(v) || 0 : v.toLocaleUpperCase("pt-BR");
      }
      linhas.sort(function (a, b) {
        var x = valor(a), y = valor(b);
        var r = numero ? x - y : x.localeCompare(y, "pt-BR", { numeric: true });
        return crescente ? r : -r;
      });
      linhas.forEach(function (tr) { corpo.appendChild(tr); });
      titulos.forEach(function (outro) { outro.removeAttribute("aria-sort"); });
      th.setAttribute("aria-sort", crescente ? "ascending" : "descending");
    });
  });
});
