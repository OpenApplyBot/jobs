(() => {
  const get = id => document.getElementById(id);
  const search = get("orgsearch"), region = get("region"), hiring = get("hiring");
  const labels = new Intl.DisplayNames(["en"], {type:"region"});
  const normalize = s => s.normalize("NFKD").replace(/\p{M}/gu,"").toLowerCase().trim();
  const {iconBase, defaultIcon} = get("directory").dataset;
  const pageSize = 48;
  let rows, filtered, letter, page;
  function button(text, click, selected=false) {
    const b = document.createElement("button");
    b.textContent = text;
    b.type = "button";
    b.onclick = click;
    if (selected) b.setAttribute("aria-current","true");
    return b;
  }
  function restore() {
    const p = new URLSearchParams(location.search);
    search.value = p.get("q") || "";
    region.value = p.get("country") || "";
    hiring.checked = p.has("jobs");
    letter = p.get("letter") || "";
    page = Math.max(1,parseInt(p.get("page"),10) || 1);
    filter(false);
  }
  function save(push=false) {
    const p = new URLSearchParams();
    if (search.value.trim()) p.set("q",search.value.trim());
    if (region.value) p.set("country",region.value);
    if (hiring.checked) p.set("jobs","1");
    if (letter) p.set("letter",letter);
    if (page > 1) p.set("page",page);
    history[push ? "pushState" : "replaceState"](null,"",location.pathname + (p.size ? "?" + p : ""));
  }
  function render() {
    const pages = Math.max(1,Math.ceil(filtered.length / pageSize));
    page = Math.min(page,pages);
    get("featured").hidden = !!(search.value || region.value || hiring.checked || letter || page !== 1);
    get("matches").textContent = filtered.length ? filtered.length.toLocaleString("en-US") + " companies" : "No companies match these filters.";
    const items = filtered.slice((page-1)*pageSize,page*pageSize).map(([slug,name,count,country,domain]) => {
      const a = document.createElement("a"), tile = document.createElement("img");
      const title = document.createElement("span"), meta = document.createElement("small");
      a.className = "org";
      a.href = "/jobs/companies/" + slug + "/";
      tile.className = "tile";
      tile.alt = "";
      tile.width = tile.height = 44;
      tile.loading = "lazy";
      tile.decoding = "async";
      tile.referrerPolicy = "no-referrer";
      if (domain) tile.onerror = () => {
        tile.onerror = null;
        tile.src = defaultIcon;
      };
      tile.src = domain ? iconBase + encodeURIComponent(domain) : defaultIcon;
      title.textContent = name;
      meta.textContent = [country && labels.of(country),count === 1 ? "1 job" : count ? count.toLocaleString("en-US") + " jobs" : "No indexed jobs"].filter(Boolean).join(" · ");
      title.append(meta);
      a.append(tile,title);
      return a;
    });
    get("results").replaceChildren(...items);
    function move(n) {
      page = n;
      save(true);
      render();
      get("matches").focus();
      get("matches").scrollIntoView();
    }
    const prev = button("← Previous",()=>move(page-1)), next = button("Next →",()=>move(page+1));
    prev.disabled = page === 1;
    next.disabled = page === pages;
    get("pager").replaceChildren(prev,"Page " + page + " of " + pages.toLocaleString("en-US"),next);
    get("pager").hidden = pages === 1;
  }
  function filter(reset=true) {
    if (!rows) return;
    if (reset) page = 1;
    const q = normalize(search.value);
    const country = region.value, active = hiring.checked;
    filtered = rows.filter(([, , count,code, ,name]) => (!active || count) && (!country || country === code)
      && (!letter || (letter === "#" ? !/^[a-z]/.test(name) : name.startsWith(letter))) && name.includes(q));
    if (q) {
      const rank = name => name === q ? 0 : name.startsWith(q) ? 1 : 2;
      filtered.sort((a,b)=>rank(a[5])-rank(b[5]));
    }
    for (const b of get("letters").children) b.setAttribute("aria-pressed",String(b.value === letter));
    render();
    if (reset) save();
  }
  async function load() {
    get("matches").textContent = "Loading companies…";
    try {
      const res = await fetch(get("directory").dataset.index);
      if (!res.ok) throw Error();
      rows = await res.json();
      const countries = new Set();
      for (const r of rows) {
        if (!/^[A-Z]{2}$/.test(r[3])) r[3] = "";
        if (r[3]) countries.add(r[3]);
        r.push(normalize(r[1]));
      }
      for (const c of [...countries].sort((a,b)=>labels.of(a).localeCompare(labels.of(b)))) {
        region.add(new Option(labels.of(c),c));
      }
      for (const ch of ["",..."abcdefghijklmnopqrstuvwxyz#"]) {
        const b = button(ch.toUpperCase() || "All",()=>{ letter = ch; filter(); });
        b.value = ch;
        get("letters").append(b);
      }
      const typed = search.value;
      restore();
      if (typed && typed !== search.value) { search.value = typed; filter(); }
      let timer;
      search.oninput = () => { clearTimeout(timer); timer = setTimeout(()=>filter(),100); };
      region.onchange = hiring.onchange = () => filter();
      window.onpopstate = restore;
    } catch {
      get("matches").replaceChildren("Couldn’t load companies. ",button("Retry",load));
    }
  }
  load();
})();
