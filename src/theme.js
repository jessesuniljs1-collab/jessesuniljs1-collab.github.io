// The light/dark button. It stays hidden without JavaScript, and the system setting then applies.
(function () {
  var root = document.documentElement;
  var button = document.getElementById("theme");
  var system = matchMedia("(prefers-color-scheme: dark)");
  function current() { return root.dataset.theme || (system.matches ? "dark" : "light"); }
  function other() { return current() === "dark" ? "light" : "dark"; }
  function label() { button.textContent = other() === "dark" ? "Dark mode" : "Light mode"; }
  button.addEventListener("click", function () {
    root.dataset.theme = other();
    try { localStorage.setItem("research-homepage-theme", root.dataset.theme); } catch (e) { /* Not saved. */ }
    label();
  });
  system.addEventListener("change", label);
  label();
  button.hidden = false;
})();
