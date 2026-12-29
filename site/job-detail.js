(() => {
  const root = document.getElementById("job");
  const save = document.getElementById("save-job");
  const copy = document.getElementById("copy-job");
  const feedback = document.getElementById("job-feedback");
  const key = "oab:bookmark:" + root.dataset.id;
  const url = location.origin + location.pathname;
  const title = root.querySelector("h1").textContent;
  let timer;
  function announce(message) {
    clearTimeout(timer);
    feedback.textContent = message;
    timer = setTimeout(() => { feedback.textContent = ""; }, 3000);
  }
  function sync() {
    try {
      const saved = !!localStorage.getItem(key);
      save.setAttribute("aria-pressed",String(saved));
      save.querySelector("span").textContent = saved ? "Saved" : "Save";
      save.hidden = false;
    } catch { save.hidden = true; }
  }
  sync();
  window.addEventListener("pageshow",sync);
  window.addEventListener("storage",sync);
  save.onclick = () => {
    try {
      const saved = !!localStorage.getItem(key);
      if (saved) localStorage.removeItem(key);
      else localStorage.setItem(key,JSON.stringify({title,url}));
      sync();
      announce(saved ? "Removed from saved jobs." : "Saved on this device.");
    } catch { announce("This browser could not save the job."); }
  };
  copy.hidden = false;
  copy.onclick = async () => {
    try {
      await navigator.clipboard.writeText(url);
      announce("Job link copied.");
    } catch {
      clearTimeout(timer);
      const input = document.createElement("input");
      input.readOnly = true;
      input.value = url;
      input.setAttribute("aria-label","Job link");
      feedback.replaceChildren(input);
      input.select();
    }
  };
})();
