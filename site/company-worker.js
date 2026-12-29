// The release builder supplies the site's branded head, navigation and footer.
const frame = /*FRAME*/[];
const countryNames = new Intl.DisplayNames(["en"], {type: "region"});
const regionName = code => /^[A-Z]{2}$/.test(code) ? countryNames.of(code) : "";
const anchor = (href, text) => href ? '<a href="' + escape(href) + '" target="_blank" rel="noopener noreferrer">' + escape(text) + ' ↗</a>' : "";
const field = (title, body) => body ? '<div><dt>' + title + '</dt><dd>' + body + '</dd></div>' : "";

function officeList(record, location) {
  const groups = Object.entries(record.offices || {});
  if (!groups.length) return location ? '<section class="panel"><h2>Location</h2><p>' + escape(location) + '</p></section>' : "";
  const columns = (items, limit) => items.map(([country, addresses]) =>
    '<div><h3>' + escape(country) + '</h3>' +
    addresses.slice(0, limit).map(a => '<p>' + escape(a) + '</p>').join("") + '</div>').join("");
  const preview = groups.slice(0,4);
  const india = groups.find(([country]) => country === "India");
  if (india && !preview.includes(india)) preview[1] = india;
  return '<section class="panel"><h2>Locations</h2><div class="places">' + columns(preview, 3) +
    '</div><button type="button" id="showOffices">Show all locations →</button>' +
    '<dialog aria-labelledby="officeTitle"><form method="dialog"><h2 id="officeTitle">Locations</h2><button aria-label="Close locations">×</button></form>' +
    '<div class="places">' + columns(groups, Infinity) + '</div></dialog><p class="source">' +
    anchor(record.officeSource,"Office directory") + '</p></section>';
}

function companyHtml(slug, r, jobs, bucket, page) {
  const count = r.count || 0;
  const name = escape(r.name), base = "https://openapplybot.pages.dev/jobs/companies/" + slug + "/";
  const industry = r.industry ? r.industry[0].toUpperCase() + r.industry.slice(1) : "";
  const location = r.headquarters || [...new Set([r.city,r.state,regionName(r.country)].filter(Boolean))].join(", ");
  const summary = [industry, location, r.size && r.size + " employees (2023)"].filter(Boolean).join(" · ");
  const query = encodeURIComponent(r.name);
  const linkedin = r.linkedin || "https://www.linkedin.com/search/results/companies/?keywords=" + query;
  const linkedSection = section => r.linkedin.replace(/\/$/, "") + "/" + section + "/";
  const jobSearch = r.linkedin ? linkedSection("jobs") : "https://www.linkedin.com/jobs/search/?keywords=" + query;
  const website = anchor(r.website,"Visit website");
  const careers = anchor(r.careers,"Careers");
  const logo = r.domain ? '<img width="90" height="90" referrerpolicy="no-referrer" alt="" src="https://www.google.com/s2/favicons?sz=128&amp;domain=' + escape(r.domain) + '">' : "";
  const badge = '<span class="emblem"><span aria-hidden="true">' + escape(Array.from(r.name)[0]) + '</span>' + logo + '</span>';
  const summaryText = r.description ? r.name + " · " + r.description : "";
  const info = r.overview || summaryText || (industry ? r.name + " works in " + industry.toLowerCase() + (location ? " and lists a location in " + location : "") + "." : "");
  const description = info || "Explore " + r.name + " on OpenApplyBot. " + count + " indexed jobs.";
  const schema = {"@context":"https://schema.org", "@type":"Organization", name:r.name, url:r.website || base,
    sameAs:r.linkedin ? [r.linkedin] : undefined, description:info || undefined};
  const heading = '<title>' + name + ' · Company profile and jobs | OpenApplyBot</title><link rel="canonical" href="' + base +
    '"><meta property="og:url" content="' + base + '"><meta property="og:title" content="' + name +
    ' · OpenApplyBot"><meta name="description" content="' + escape(description) + '"><meta property="og:description" content="' +
    escape(description) + '"><script type="application/ld+json">' + jsonText(schema) + '</script>';
  const facts = field("Website", anchor(r.website, r.domain || r.website)) + field("Industry",escape(industry)) +
    field("Company size (2023)", r.size && escape(r.size) + " employees") +
    field(r.headquarters ? "Headquarters" : "Listed location",escape(location)) + field("Type",escape(r.type)) +
    field("Founded",escape(r.founded)) + field("Specialties",escape(r.specialties?.join(", "))) +
    field("LinkedIn", anchor(r.linkedin ? linkedSection("about") : linkedin, r.linkedin ? "Full company details" : "Search companies")) +
    field("Indexed jobs", '<a href="#jobs">' + count.toLocaleString("en-US") + '</a>');
  const jobRows = jobs.map(([id,title,place,date,mode]) => {
    const when = /^\d{4}-\d\d-\d\d/.test(date) ? date.slice(0,10) : "";
    const details = [place, mode && mode !== "Unknown" && mode, when].filter(Boolean).join(" · ");
    return '<article class="position"><div><a href="/jobs/' + escape(id) + '/">' + escape(title) + '</a><small>' +
      escape(details || r.name) + '</small></div><button type="button" data-save="' + escape(id) +
      '" aria-label="Save ' + escape(title) + '" aria-pressed="false"><svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><path d="M6 3h12v18l-6-4-6 4Z"/></svg></button></article>';
  }).join("");
  const jump = (n, label) => '<a href="?page=' + n + '#jobs">' + label + '</a>';
  const pages = Math.ceil(count / 40);
  const pager = pages > 1 ? '<div class="actions">' + (page > 1 ? jump(page-1, "← Previous") : "") +
    'Page ' + page + ' of ' + pages + (page < pages ? jump(page+1,"Next →") : "") + '</div>' : "";
  const noJobs = '<p>OpenApplyBot has no current listings for ' + name + '.</p>' +
    (careers || website || '<a href="/jobs/">Browse all jobs →</a>');
  const people = r.linkedin ? linkedSection("people") : "https://www.linkedin.com/search/results/people/?keywords=" + query;
  return frame[0] + heading + frame[1] + '<main id="company" style="--tone:' + (bucket % 360) + '"><a class="back" href="/jobs/companies/">← All companies</a>' +
    '<section class="panel mast"><div class="banner"></div>' + badge + '<h1>' + name + '</h1><p>' + escape(summary) + '</p>' +
    '<div class="actions">' + website + careers + anchor(linkedin,r.linkedin ? "LinkedIn" : "Search LinkedIn") +
    '</div><nav aria-label="Company sections"><a href="#about">About</a><a href="#jobs">Jobs (' + count.toLocaleString("en-US") + ')</a><a href="#people">People</a></nav></section>' +
    '<div id="about"><section class="panel"><h2>Overview</h2>' +
    (info ? '<p>' + escape(info) + '</p>' : '') +
    (r.past ? '<p>Previously listed on OpenApplyBot with ' + escape(r.past) + ' archived jobs.</p>' : '') +
    '<dl>' + facts + '</dl>' + '</section>' + officeList(r,location) + '</div>' +
    '<section class="panel" id="jobs"><h2>' + (count ? "Recent job listings" : "Jobs") + '</h2>' +
    (jobRows || noJobs) + pager + '<div class="actions">' +
    anchor(jobSearch, r.linkedin ? "View jobs on LinkedIn" : "Search jobs on LinkedIn") + '</div><p role="status" id="saveStatus"></p></section>' +
    '<section class="panel" id="people"><h2>People at ' + name + '</h2><p>Explore employee profiles and hiring teams on LinkedIn.</p><div class="actions">' +
    anchor(people,r.linkedin ? "View people" : "Search people") +
    anchor("https://www.linkedin.com/search/results/people/?keywords=" + query + "%20recruiter","Search recruiters") +
    '</div></section><script src="/directory/profile.js" defer></script>' + frame[2];
}

async function companyPage(request, env, url, slug) {
  if (!["GET", "HEAD"].includes(request.method)) return new Response(null,{status:405});
  if (!url.pathname.endsWith("/")) {
    url.pathname += "/";
    return Response.redirect(url.href,301);
  }
  const loadAsset = async file => {
    const res = await env.ASSETS.fetch(new URL("/directory/" + file + ".json",url).href);
    if (!res.ok) throw Error("Missing company data");
    return res.json();
  };
  let bucket = 0;
  for (const c of slug) bucket = (bucket * 31 + c.charCodeAt(0)) % 1024;
  const records = await loadAsset("records-" + bucket);
  if (!Object.hasOwn(records,slug)) return new Response('<h1>Company unavailable</h1><a href="/jobs/companies/">All companies</a>',
    {status:404,headers:{"content-type":"text/html; charset=utf-8"}});
  const r = records[slug];
  const requested = Number(url.searchParams.get("page"));
  const page = Number.isSafeInteger(requested) && requested > 0 && requested <= Math.ceil(r.count / 40) ? requested : 1;
  const jobs = r.count ? await loadAsset("jobs/" + slug + "-" + page) : [];
  return new Response(request.method === "HEAD" ? null : companyHtml(slug, r, jobs, bucket, page),
    {headers:{"content-type":"text/html; charset=utf-8","cache-control":"public, max-age=300"}});
}
