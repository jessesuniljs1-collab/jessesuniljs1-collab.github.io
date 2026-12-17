// Light and dark mode, shared by the homepage and the paper pages.
// Loaded in <head> without defer, so that a saved choice applies before the page is drawn.
// Without a saved choice the system setting applies. Without JavaScript the button stays hidden.
(function () {
  var KEY = "research-homepage-theme";
  var root = document.documentElement;
  var system = matchMedia("(prefers-color-scheme: dark)");
  function current() { return root.dataset.theme || (system.matches ? "dark" : "light"); }
  function other() { return current() === "dark" ? "light" : "dark"; }
  try {
    var saved = localStorage.getItem(KEY);
    if (saved === "light" || saved === "dark") root.dataset.theme = saved;
  } catch (e) { /* Storage is blocked: keep the system setting. */ }

  document.addEventListener("DOMContentLoaded", function () {
    var button = document.getElementById("theme");
    if (!button) return;
    function label() { button.textContent = other() === "dark" ? "Dark mode" : "Light mode"; }
    button.addEventListener("click", function () {
      root.dataset.theme = other();
      try { localStorage.setItem(KEY, root.dataset.theme); } catch (e) { /* Not saved. */ }
      label();
    });
    system.addEventListener("change", label);
    label();
    button.hidden = false;
  });
})();
