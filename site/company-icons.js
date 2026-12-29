// Start with the local brand. Only swap it out once the provider has
// returned a usable icon. Its missing-site globe can load successfully.
(() => {
  function loadIcon(img) {
    const src = img.dataset.companyIcon;
    if (!src || src.startsWith("/identity/")) return;
    const candidate = new Image();
    candidate.referrerPolicy = "no-referrer";
    candidate.onload = () => {
      if (candidate.naturalWidth <= 16 && candidate.naturalHeight <= 16) return;
      img.onerror = () => {
        img.onerror = null;
        img.src = "/identity/icon-192.png";
      };
      img.src = src;
    };
    candidate.src = src;
  }
  const observer = "IntersectionObserver" in window && new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (!entry.isIntersecting) continue;
      observer.unobserve(entry.target);
      loadIcon(entry.target);
    }
  }, {rootMargin:"180px"});
  function watch(root) {
    for (const img of root.querySelectorAll("img[data-company-icon]")) {
      if (observer) observer.observe(img);
      else loadIcon(img);
    }
  }
  watch(document);
  const results = document.getElementById("results");
  if (results) new MutationObserver(changes => {
    for (const change of changes) {
      for (const node of change.removedNodes) {
        if (observer && node.querySelectorAll) {
          node.querySelectorAll("img").forEach(img => observer.unobserve(img));
        }
      }
    }
    watch(results);
  }).observe(results, {childList:true});
})();
