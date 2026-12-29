(() => {
  const root = document.getElementById("company");
  const logo = root.querySelector(".emblem img");
  if (logo) {
    logo.onerror = () => logo.remove();
    if (logo.complete && !logo.naturalWidth) logo.remove();
  }
  const sections = ["about","jobs","people"];
  function showSection() {
    const id = sections.includes(location.hash.slice(1)) ? location.hash.slice(1) : "about";
    for (const name of sections) {
      document.getElementById(name).hidden = name !== id;
      const link = root.querySelector('nav a[href="#' + name + '"]');
      if (name === id) link.setAttribute("aria-current","page");
      else link.removeAttribute("aria-current");
    }
  }
  root.querySelector("nav").addEventListener("click", event => {
    const a = event.target.closest("a");
    if (!a || event.metaKey || event.ctrlKey || event.shiftKey) return;
    event.preventDefault();
    history.pushState(null,"",a.hash);
    showSection();
  });
  window.addEventListener("hashchange",showSection);
  window.addEventListener("popstate",showSection);
  showSection();
  const offices = root.querySelector("#showOffices");
  if (offices) offices.onclick = () => root.querySelector("dialog").showModal();
  const status = document.getElementById("saveStatus");
  let toast;
  for (const button of root.querySelectorAll("[data-save]")) {
    const key = "oab:bookmark:" + button.dataset.save;
    const link = button.closest("article").querySelector("a");
    function update(saved) {
      button.setAttribute("aria-pressed",String(saved));
      button.title = saved ? "Remove bookmark" : "Save on this device";
    }
    try { update(!!localStorage.getItem(key)); } catch { update(false); }
    button.onclick = () => {
      try {
        const saved = !localStorage.getItem(key);
        if (saved) localStorage.setItem(key,JSON.stringify({title:link.textContent,url:link.href}));
        else localStorage.removeItem(key);
        update(saved);
        status.textContent = saved ? "Saved on this device." : "Bookmark removed.";
      } catch { status.textContent = "Your browser blocked local storage."; }
      clearTimeout(toast);
      toast = setTimeout(() => { status.textContent = ""; }, 2500);
    };
  }
})();
