// The release builder injects the ordered shard paths and company directory.
const files = /*FILES*/[];
const companies = /*COMPANIES*/{};
const companyMeta = /*COMPANY_META*/{};
const entities = {"&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;"};
const escape = value => String(value ?? "").replace(/[&<>"']/g, c => entities[c]);
const jsonText = value => JSON.stringify(value).replace(/</g, "\\u003c");

export function render(job, rows) {
  const { id } = job;
  const title = escape(job.title), company = escape(job.company), location = escape(job.location);
  const slug = companies[job.company] ?? job.company.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g,"");
  const dateLabel = job.date_basis === "created_at" ? "Created" : job.date_basis !== "estimated_from_relative_age" ? "Listing date" : "Estimated posting date";
  const fields = [job.is_internship && "Internship",job.employment_type,job.work_mode,job.level,
    job.department,job.compensation,job.skills?.join(", ")];
  const tags = [...new Set(fields.filter(v => v && v !== "Unknown"))].join(" · ");
  const meta = companyMeta[slug] ?? {};
  const companyLogo = job.favicon_url ? '<img class="company-logo" src="'+escape(job.favicon_url)+'" alt="" width="48" height="48" loading="lazy">' : "";
  const companyLinks = (meta.website ? '<a class="row" href="'+escape(meta.website)+'" rel="noopener noreferrer">Official company website ↗</a>' : "") +
    (meta.linkedin_company ? '<a class="row" href="'+escape(meta.linkedin_company)+'" rel="noopener noreferrer">LinkedIn company page ↗</a>' : "");
  const related = rows.filter(r => r.company === job.company && r.id !== id && r.title !== job.title).slice(0,4)
    .map(r => '<a class="row" href="/jobs/'+r.id+'/">'+escape(r.title)+'<small>'+escape(r.location)+'</small></a>').join("");
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${title} at ${company}${location ? " – "+location : ""} | OpenApplyBot</title><link rel="canonical" href="https://openapplybot.pages.dev/jobs/${id}/"><meta name="description" content="View ${title} at ${company}${location ? " – "+location : ""}. Check role requirements and apply on the employer’s career site."><meta property="og:title" content="${title} at ${company}${location ? " – "+location : ""}"><meta property="og:url" content="https://openapplybot.pages.dev/jobs/${id}/"><meta property="og:description" content="View ${title} at ${company}${location ? " – "+location : ""}. Check role requirements and apply on the employer’s career site."><link rel="stylesheet" href="/styles/site-v2.css"><script type="application/ld+json">{"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":1,"name":"Jobs","item":"https://openapplybot.pages.dev/jobs/"},{"@type":"ListItem","position":2,"name":${jsonText(job.company)},"item":"https://openapplybot.pages.dev/jobs/companies/${slug}/"},{"@type":"ListItem","position":3,"name":${jsonText(job.title)},"item":"https://openapplybot.pages.dev/jobs/${id}/"}]}</script></head><body class="inside catalog"><div class="oab-top" role="banner" id="site-top"><div><a class="oab-logo" href="/"><i></i>OpenApplyBot</a><div role="navigation" aria-label="Primary"><a href="/jobs/companies/">Companies</a><a href="/#coverage">Coverage</a><a href="/setup/">MCP Setup</a></div><a class="oab-btn" href="/jobs/">Browse jobs  ↗</a></div></div><main><p><a href="/jobs/">Jobs</a> / <a href="/jobs/companies/${slug}/">${company}</a></p><h1>${title}</h1><div class="job-company-head">${companyLogo}<h2>${company}</h2></div><nav class="company-links">${companyLinks}</nav><p>${location}</p><p>${escape(tags)}</p><p>${job.posted_at ? dateLabel+" · "+escape(job.posted_at) : ""}</p><a class="cta" href="${escape(job.url)}" rel="noopener noreferrer">Apply at ${company} ↗</a><p>Check requirements and availability on the employer’s site. Listing text may be translated.</p><footer><a href="/jobs/companies/${slug}/">More jobs at ${company}</a></footer>${related}</main><div class="oab-bottom" role="contentinfo"><div><div><a class="oab-logo" href="/"><i></i>OpenApplyBot</a><p>Job listings for people and AI assistants.</p></div><div><b>Find work</b><a href="/jobs/">All jobs</a><a href="/jobs/internships/">Internships</a><a href="/jobs/?q=Remote+jobs">Remote jobs</a></div><div><b>Developers</b><a href="/setup/">Setup guide</a><a href="/setup/#rest">REST API</a><a href="/#compatibility">MCP connection</a></div><div><b>Explore</b><a href="/jobs/companies/">Companies</a><a href="/#coverage">Coverage</a><a href="/#global-coverage">Locations</a></div></div><div class="oab-end">© 2026 OpenApplyBot<a href="#site-top">Back to top ↑</a></div><svg aria-label="openapply.bot" class="w-full h-auto" role="img" viewbox="0 0 1200 170">
<defs>
<lineargradient id="wordmarkGrad" x1="0" x2="0" y1="0" y2="1">
<stop offset="0%" stop-color="#B90538"></stop>
<stop offset="55%" stop-color="#DC2C4F"></stop>
<stop offset="100%" stop-color="#D97722"></stop>
</lineargradient>
<pattern height="8" id="pixelGrid" patternunits="userSpaceOnUse" width="8">
<rect fill="white" height="6" width="6" x="0" y="0"></rect>
</pattern>
<mask id="pixelMask">
<rect fill="url(#pixelGrid)" height="170" width="1200"></rect>
</mask>
</defs>
<text fill="url(#wordmarkGrad)" font-family="Spline Sans, sans-serif" font-size="156" font-weight="700" letter-spacing="-3" mask="url(#pixelMask)" x="0" y="142">openapply.bot</text>
</svg></div></body></html>`;
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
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
