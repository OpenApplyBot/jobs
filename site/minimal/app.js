(() => {
  "use strict";

  const apiBase = String(window.OPENAPPLYBOT_API_BASE || "").replace(/\/+$/, "");
  const form = document.getElementById("search-form");
  const queryInput = document.getElementById("query");
  const jobsElement = document.getElementById("jobs");
  const statusElement = document.getElementById("status");
  const loadMoreButton = document.getElementById("load-more");

  let currentQuery = "";
  let nextCursor = null;
  let isLoading = false;

  function setStatus(message) {
    statusElement.textContent = message;
  }

  function safeApplyUrl(value) {
    try {
      const url = new URL(value);
      return url.protocol === "https:" ? url.href : null;
    } catch {
      return null;
    }
  }

  function renderJobs(jobs, append) {
    if (!append) jobsElement.replaceChildren();

    for (const job of jobs) {
      const applyUrl = safeApplyUrl(job.apply_url);
      if (!applyUrl || typeof job.title !== "string" || !job.title.trim()) continue;

      const row = document.createElement("article");
      row.className = "job";

      const title = document.createElement("h2");
      title.textContent = job.title;

      const apply = document.createElement("a");
      apply.className = "apply-link";
      apply.textContent = "Apply ↗";
      apply.href = applyUrl;
      apply.target = "_blank";
      apply.rel = "noopener noreferrer";

      row.append(title, apply);
      jobsElement.append(row);
    }
  }

  async function loadJobs({ append = false } = {}) {
    if (isLoading) return;
    isLoading = true;
    loadMoreButton.disabled = true;
    setStatus(append ? "Loading more jobs…" : "Loading jobs…");

    const params = new URLSearchParams({ limit: "25" });
    if (currentQuery) params.set("q", currentQuery);
    if (append && nextCursor) params.set("cursor", nextCursor);

    try {
      const response = await fetch(apiBase + "/api/jobs?" + params.toString(), {
        headers: { Accept: "application/json" },
      });
      if (!response.ok) throw new Error("Job search is temporarily unavailable.");

      const data = await response.json();
      const jobs = Array.isArray(data.jobs) ? data.jobs : [];
      renderJobs(jobs, append);
      nextCursor = typeof data.next_cursor === "string" ? data.next_cursor : null;
      loadMoreButton.hidden = !nextCursor;

      const count = jobsElement.childElementCount;
      setStatus(count ? "" : "No matching jobs were found.");
    } catch (error) {
      if (!append) jobsElement.replaceChildren();
      loadMoreButton.hidden = true;
      setStatus(error instanceof Error ? error.message : "Unable to load jobs. Please try again.");
    } finally {
      isLoading = false;
      loadMoreButton.disabled = false;
    }
  }

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    currentQuery = queryInput.value.trim();
    nextCursor = null;
    loadJobs();
  });

  loadMoreButton.addEventListener("click", () => loadJobs({ append: true }));
  loadJobs();
})();
