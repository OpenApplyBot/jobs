// The release builder injects the ordered shard paths and company directory.
const files = /*FILES*/[];
const companies = /*COMPANIES*/{};
const companyMeta = /*COMPANY_META*/{};
const entities = {"&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;"};
const escape = value => String(value ?? "").replace(/[&<>"']/g, c => entities[c]);
const jsonText = value => JSON.stringify(value).replace(/</g, "\\u003c");

function companyIcon(url, size, classes) {
  const fallback = "/identity/icon-192.png";
  return '<img class="' + classes + '" alt="" width="' + size + '" height="' + size +
    '" decoding="async" referrerpolicy="no-referrer" src="' + fallback + '" data-company-icon="' +
    escape(url || fallback) + '">';
}

export function render(job, rows) {
  const { id } = job;
  const title = escape(job.title), company = escape(job.company), location = escape(job.location);
  const slug = companies[job.company] ?? job.company.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g,"");
  const dateLabel = job.date_basis === "created_at" ? "Created" : job.date_basis !== "estimated_from_relative_age" ? "Listing date" : "Estimated posting date";
  const meta = companyMeta[slug] ?? {};
  const companyLogo = companyIcon(meta.logo || job.favicon_url, 52, "job-icon");
  const profile = "/jobs/companies/" + slug + "/";
  const external = (href, label) => href ? '<a target="_blank" rel="noopener noreferrer" href="' + escape(href) + '">' + label + ' ↗</a>' : "";
  const icons = {
    pin: '<path d="M20 10c0 5-8 12-8 12S4 15 4 10a8 8 0 1 1 16 0Z"/><circle cx="12" cy="10" r="2.8"/>',
    date: '<rect x="3" y="5" width="18" height="16" rx="3"/><path d="M7 3v4m10-4v4M3 11h18"/>',
    save: '<path d="M6 3h12v18l-6-4-6 4Z"/>',
    copy: '<rect x="8" y="8" width="13" height="13" rx="2"/><path d="M16 5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2"/>',
    arrow: '<path d="M5 12h14m-6-6 6 6-6 6"/>',
    out: '<path d="M6 18 18 6M6 6h12v12"/>'
  };
  const icon = key => '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + icons[key] + '</svg>';
  const known = v => v && !/^(unknown|not specified|n\/a)$/i.test(String(v).trim());
  const chips = [...new Set([job.is_internship && "Internship",job.employment_type,job.work_mode,job.level].filter(known))]
    .map(v => '<span>' + escape(v) + '</span>').join("");
  const facts = [["Team",job.department],["Compensation",job.compensation],["Skills",job.skills?.join(", ")]]
    .filter(([,value]) => known(value)).map(([label,value]) => '<div><dt>' + label + '</dt><dd>' + escape(value) + '</dd></div>').join("");
  const iso = String(job.posted_at || "").slice(0,10);
  const date = /^\d{4}-\d\d-\d\d$/.test(iso) && Number.isFinite(Date.parse(iso))
    ? '<span>' + icon("date") + dateLabel + ' <time datetime="' + iso + '">' +
      new Date(iso).toLocaleDateString("en-US",{month:"short",day:"numeric",year:"numeric",timeZone:"UTC"}) + '</time></span>' : "";
  const related = rows.filter(r => r.company === job.company && r.id !== id && r.title !== job.title)
    .sort((a,b) => Number(b.location === job.location) - Number(a.location === job.location))
    .slice(0,4).map(r => '<a class="opportunity" href="/jobs/' + r.id + '/"><span>' + escape(r.title) +
      (known(r.location) ? '<small>'+escape(r.location)+'</small>' : '') + '</span>' + icon("arrow") + '</a>').join("");
  const allJobs = '<a class="all-roles" href="' + profile + '#jobs">View all ' +
    (meta.count ? meta.count.toLocaleString("en-US") + ' ' : '') + company + ' jobs ' + icon("arrow") + '</a>';
  const destination = escape(new URL(job.url).hostname.replace(/^www\./,""));
  const content = `<main id="job" data-id="${id}">
    <nav class="job-trail" aria-label="Breadcrumb"><a href="/jobs/">Jobs</a><span aria-hidden="true">/</span><a href="${profile}">${company}</a><span aria-hidden="true">/</span><span aria-current="page">Job details</span></nav>
    <div class="job-layout">
      <div class="job-primary">
        <article class="job-card job-summary">
          <a href="${profile}" class="job-brand">${companyLogo}<span>${company}</span></a>
          <h1>${title}</h1>
          <div class="job-meta">${known(job.location) ? '<span>' + icon("pin") + location + '</span>' : ""}${date}</div>
          ${chips ? '<div class="job-tags">' + chips + '</div>' : ""}
          ${facts ? '<dl>' + facts + '</dl>' : ""}
          <div class="job-controls">
            <a class="cta" href="${escape(job.url)}" target="_blank" rel="noopener noreferrer">Apply now ${icon("out")}</a>
            <button type="button" id="save-job" aria-pressed="false" hidden>${icon("save")}<span>Save</span></button>
            <button type="button" id="copy-job" hidden>${icon("copy")}Copy link</button>
          </div>
          <p class="job-destination">Full job description and application on <strong>${destination}</strong></p>
          <div id="job-feedback" role="status"></div>
        </article>
        ${related ? '<section class="job-card related"><h2>More jobs at ' + company + '</h2>' + related + allJobs + '</section>' : ""}
      </div>
      <aside class="job-card job-employer">
        <h2>About ${company}</h2>
        ${meta.industry ? '<p class="sector">' + escape(meta.industry) + '</p>' : ""}
        ${meta.overview ? '<p>' + escape(meta.overview) + '</p>' : ""}
        <nav aria-label="Employer links">
          <a href="${profile}">Company profile ${icon("arrow")}</a>
          ${external(meta.website,"Company website")}
          ${external(meta.linkedin_company,"LinkedIn")}
          ${related ? "" : allJobs}
        </nav>
      </aside>
    </div>
  </main>`;
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${title} at ${company}${location ? " – "+location : ""} | OpenApplyBot</title><link rel="canonical" href="https://openapplybot.pages.dev/jobs/${id}/"><meta name="description" content="View ${title} at ${company}${location ? " – "+location : ""}. Check role requirements and apply on the employer career site."><meta property="og:title" content="${title} at ${company}${location ? " – "+location : ""}"><meta property="og:url" content="https://openapplybot.pages.dev/jobs/${id}/"><meta property="og:description" content="View ${title} at ${company}${location ? " – "+location : ""}. Check role requirements and apply on the employer career site."><link rel="stylesheet" href="/styles/site-v2.css"><link rel="stylesheet" href="/directory/job-detail.css"><script defer src="/directory/company-icons.js"></script><script defer src="/directory/job-detail.js"></script><script type="application/ld+json">{"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":1,"name":"Jobs","item":"https://openapplybot.pages.dev/jobs/"},{"@type":"ListItem","position":2,"name":${jsonText(job.company)},"item":"https://openapplybot.pages.dev/jobs/companies/${slug}/"},{"@type":"ListItem","position":3,"name":${jsonText(job.title)},"item":"https://openapplybot.pages.dev/jobs/${id}/"}]}</script></head><body class="inside catalog job-view"><div class="oab-top" role="banner" id="site-top"><div><a class="oab-logo" href="/"><i></i>OpenApplyBot</a><div role="navigation" aria-label="Primary"><a href="/jobs/companies/">Companies</a><a href="/#coverage">Coverage</a><a href="/setup/">MCP Setup</a></div><a class="oab-btn" href="/jobs/">Browse jobs  ↗</a></div></div>${content}<div class="oab-bottom" role="contentinfo"><div><div><a class="oab-logo" href="/"><i></i>OpenApplyBot</a><p>Job listings for people and AI assistants.</p></div><div><b>Find work</b><a href="/jobs/">All jobs</a><a href="/jobs/internships/">Internships</a><a href="/jobs/?q=Remote+jobs">Remote jobs</a></div><div><b>Developers</b><a href="/setup/">Setup guide</a><a href="/setup/#rest">REST API</a><a href="/#compatibility">MCP connection</a></div><div><b>Explore</b><a href="/jobs/companies/">Companies</a><a href="/#coverage">Coverage</a><a href="/#global-coverage">Locations</a></div></div><div class="oab-end">© 2026 OpenApplyBot<a href="#site-top">Back to top ↑</a></div></div><div class="oab-bottom" role="contentinfo"><svg aria-hidden="true"></svg></div></body></html>`;
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const profile = url.pathname.match(/^\/jobs\/companies\/([a-z0-9-]+)\/?$/);
    if (profile) return companyPage(request, env, url, profile[1]);
    const match = url.pathname.match(/^\/jobs\/([0-9a-f]{24})\/?$/);
    if (!match) return env.ASSETS.fetch(request);
    if (!["GET","HEAD"].includes(request.method)) return new Response(null,{status:405});
    if (!url.pathname.endsWith("/")) {
      url.pathname += "/";
      return Response.redirect(url.href, 301);
    }
    const id = match[1];
    async function load(path) {
      const res = await env.ASSETS.fetch(new URL(path, url).href);
      if (!res.ok) throw new Error("Missing release asset");
      return res.json();
    }
    const bucket = await load("/lookup/"+id.slice(0,2)+".json");
    const shard = files[bucket[id.slice(2)]];
    const rows = shard ? await load(shard) : [];
    const job = rows.find(r => r.id === id);
    if (!job) return new Response("<!doctype html><title>Listing unavailable</title><h1>Listing unavailable</h1><a href=\"/jobs/\">Find jobs</a>", {status:404});
    return new Response(request.method === "HEAD" ? null : render(job, rows), {
      headers: {"content-type":"text/html; charset=utf-8", "cache-control":"public, max-age=300"}
    });
  }
};
