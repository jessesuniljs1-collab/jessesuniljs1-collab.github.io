// Apply the reader's saved choice before the page is drawn. Without one, the system setting applies.
try {
  var saved = localStorage.getItem("research-homepage-theme");
  if (saved === "light" || saved === "dark") document.documentElement.dataset.theme = saved;
} catch (e) { /* Storage is blocked: keep the system setting. */ }
