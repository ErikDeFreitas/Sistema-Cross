// Tema claro/escuro: aplica antes de pintar e alterna com animação.
(function () {
  var salvo = localStorage.getItem("cross-tema");
  if (salvo) document.documentElement.setAttribute("data-tema", salvo);
  document.addEventListener("click", function (e) {
    var btn = e.target.closest("[data-trocar-tema]");
    if (!btn) return;
    var novo = document.documentElement.getAttribute("data-tema") === "escuro" ? "claro" : "escuro";
    document.body.classList.add("trocando-tema");
    document.documentElement.setAttribute("data-tema", novo);
    localStorage.setItem("cross-tema", novo);
    setTimeout(function () { document.body.classList.remove("trocando-tema"); }, 350);
  });
})();
