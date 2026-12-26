"""Public product homepage and consent-based email waitlist."""
from html import escape
from html import escape as e
from collections import Counter
from datetime import datetime, timezone, timedelta

def _world_dots():
    # Coarse pixel-art world silhouette, clipped to a dotted globe.
    rows = [
        "000000000000000000000000000000000000000000000000",
        "000000000000000000000000000000000000000000000000",
        "000000000000000000000000000000000000000000000000",
        "000000000000000000000000000000000000000000000000",
        "000000000000000000000000000000000000000000000000",
        "000000000000000000000000000000000000000000000000",
        "000000000000000000000000000000000000000000000000",
        "000000000000000000000000000000000000000000000000",
        "000000000000000000000000000000000000000000000000",
        "000000000000000000000000000000000000000000000000",
        "000000000000000000000000000000000000000000000000",
        "000000000000000000000000000000000000000000000000",
    ]
    # Generate a spherical pixel field; the subtle continent clusters create the map texture.
    dots = []
    for y in range(-11, 12):
        for x in range(-23, 24):
            if (x / 23) ** 2 + (y / 11) ** 2 > 1:
                continue
            nx, ny = (x + 23) / 46, (y + 11) / 22
            land = (
                (0.08 < nx < 0.38 and 0.20 < ny < 0.76 and
                 (nx < 0.29 or ny < 0.43 or nx > 0.33)) or
                (0.27 < nx < 0.47 and 0.48 < ny < 0.92 and
                 (nx < 0.40 or ny < 0.72)) or
                (0.43 < nx < 0.72 and 0.18 < ny < 0.62 and
                 (ny < 0.43 or nx > 0.54)) or
                (0.57 < nx < 0.73 and 0.55 < ny < 0.90 and
                 (nx < 0.68 or ny > 0.70)) or
                (0.76 < nx < 0.92 and 0.34 < ny < 0.62)
            )
            if land:
                dots.append(f'<circle cx="{x*5+120}" cy="{y*5+120}" r="1.65"/>')
    return "".join(dots)

def _market_counts():
    try:
        from snapshot_store import read_snapshot
        from job_classification import classify
        from growth_metadata import normalize
        snapshot = read_snapshot(__import__("pathlib").Path(__file__).resolve().parents[1] / "data")
        cutoff = datetime.now(timezone.utc) - timedelta(hours=72)
        counts = Counter()
        for job in snapshot.get("jobs", []):
            if job.get("demo"):
                continue
            try:
                seen = datetime.fromisoformat(job.get("last_seen", ""))
                if seen.tzinfo is None:
                    seen = seen.replace(tzinfo=timezone.utc)
                if seen < cutoff:
                    continue
                country = normalize(classify(job)).get("country")
                if country and country not in ("Unknown", "Remote"):
                    counts[country] += 1
            except (TypeError, ValueError, KeyError):
                continue
        return counts
    except Exception:
        return Counter()

def home(count, companies, refresh, recent=""):
    globe = _world_dots()
    market_counts = _market_counts()
    market_cards = "".join(
        f'<a class="market-card" href="/jobs/?location={escape(country, quote=True)}"><div><b>{escape(country)}</b><br><span>Recently observed listings</span></div><strong>{number:,}</strong></a>'
        for country, number in market_counts.most_common(6)
    )
    if not market_cards:
        market_cards = """<a class="market-card" href="/jobs/?location=India"><div><b>India</b><br><span>Explore opportunities</span></div><b>↗</b></a><a class="market-card" href="/jobs/remote/"><div><b>Remote worldwide</b><br><span>Explore opportunities</span></div><b>↗</b></a>"""
    return f\'''<style>
.landing-page{{--oa-bg:#fbfbfd;--oa-panel:#fff;--oa-ink:#171821;--oa-muted:#777987;--oa-line:#e9e9ef;--oa-purple:#6254f5;--oa-purple2:#9a8cff;--oa-soft:#f3f1ff;background:var(--oa-bg);color:var(--oa-ink)}}
html[data-theme="dark"] .landing-page{{--oa-bg:#090a10;--oa-panel:#11131d;--oa-ink:#f5f5fb;--oa-muted:#a2a4b4;--oa-line:#272938;--oa-purple:#9488ff;--oa-purple2:#b7aaff;--oa-soft:#1a1930}}
.landing-page main{{max-width:1320px;padding:28px clamp(18px,4vw,58px) 70px}}
.landing-page .landing-hero{{position:relative;isolation:isolate;display:grid;grid-template-columns:1fr 1fr;gap:clamp(30px,6vw,84px);align-items:center;padding:clamp(48px,8vw,108px) 0 72px;min-height:610px}}
.landing-page .landing-hero:before{{content:"";position:absolute;z-index:-1;inset:0 -5vw auto 35%;height:570px;background:radial-gradient(ellipse at 65% 35%,color-mix(in srgb,var(--oa-purple) 13%,transparent),transparent 62%);pointer-events:none}}
.landing-page .landing-kicker,.landing-page .eyebrow{{display:flex;align-items:center;gap:9px;color:var(--oa-purple);font-size:11px;font-weight:800;letter-spacing:.16em;text-transform:uppercase}}
.landing-page .landing-kicker span{{width:8px;height:8px;border-radius:50%;background:var(--oa-purple);box-shadow:0 0 0 5px color-mix(in srgb,var(--oa-purple) 14%,transparent);animation:oa-pulse 2.4s infinite}}
.landing-page .landing-copy h1{{max-width:690px;font-size:clamp(52px,7vw,94px);line-height:.99;letter-spacing:-.078em;margin:24px 0 22px;font-weight:760}}
.landing-page .landing-copy h1 em{{font-style:normal;background:linear-gradient(105deg,var(--oa-purple),var(--oa-purple2));background-clip:text;-webkit-background-clip:text;color:transparent}}
.landing-page .landing-copy>p:not(.landing-kicker){{max-width:540px;color:var(--oa-muted);font-size:clamp(16px,1.5vw,19px);line-height:1.7}}
.landing-page .hero-search{{display:grid;grid-template-columns:1.2fr 1fr;gap:7px 10px;padding:10px;margin:30px 0 15px;border:1px solid var(--oa-line);border-radius:17px;background:var(--oa-panel);box-shadow:0 18px 55px #332b6810;max-width:640px}}
.landing-page .hero-search label{{font-size:10px!important;color:var(--oa-muted);font-weight:700;letter-spacing:.04em;padding:4px 8px 0}}
.landing-page .hero-search input{{min-width:0;border:0!important;background:transparent!important;box-shadow:none!important;padding:8px!important;color:var(--oa-ink)}}
.landing-page .hero-search button{{grid-column:1/-1;min-height:49px;border-radius:11px;background:var(--oa-purple);color:white;font-weight:700;transition:transform .22s,box-shadow .22s}}
.landing-page .hero-search button:hover{{transform:translateY(-2px);box-shadow:0 9px 24px color-mix(in srgb,var(--oa-purple) 30%,transparent)}}
.landing-page .hero-links{{display:flex;flex-wrap:wrap;gap:17px;font-size:13px}}
.landing-page .hero-links a{{color:var(--oa-muted);text-decoration:none;transition:color .2s,transform .2s}}
.landing-page .hero-links a:hover{{color:var(--oa-purple);transform:translateX(3px)}}
.landing-page .landing-preview{{position:relative;min-height:470px;border:1px solid var(--oa-line);border-radius:28px;background:linear-gradient(145deg,var(--oa-panel),color-mix(in srgb,var(--oa-soft) 60%,var(--oa-panel)));box-shadow:0 35px 100px #27204c18;overflow:hidden;transform:translateZ(0)}}
.landing-page .landing-preview:before,.landing-page .landing-preview:after{{content:"";position:absolute;border:1px solid color-mix(in srgb,var(--oa-purple) 20%,transparent);border-radius:50%;width:390px;height:390px;left:50%;top:50%;transform:translate(-50%,-50%);animation:oa-orbit 32s linear infinite}}
.landing-page .landing-preview:after{{width:310px;height:310px;animation-direction:reverse;animation-duration:24s}}
.landing-page .globe-wrap{{position:absolute;inset:20px 0 0;display:grid;place-items:center}}
.landing-page .pixel-globe{{width:min(90%,420px);overflow:visible;filter:drop-shadow(0 12px 28px color-mix(in srgb,var(--oa-purple) 20%,transparent));animation:oa-float 7s ease-in-out infinite}}
.landing-page .pixel-globe circle{{fill:var(--oa-purple);opacity:.82;transition:opacity .3s}}
.landing-page .globe-ring{{fill:none;stroke:var(--oa-purple);stroke-opacity:.2;stroke-width:1;stroke-dasharray:3 7}}
.landing-page .globe-label{{position:absolute;padding:10px 13px;border:1px solid var(--oa-line);border-radius:12px;background:color-mix(in srgb,var(--oa-panel) 88%,transparent);backdrop-filter:blur(12px);box-shadow:0 10px 30px #17152b12;font-size:12px;animation:oa-float 5s ease-in-out infinite}}
.landing-page .globe-label b{{display:block;font-size:14px;color:var(--oa-ink)}}
.landing-page .globe-label small{{color:var(--oa-muted)}}
.landing-page .globe-label.one{{left:5%;top:24%}}.landing-page .globe-label.two{{right:4%;top:37%;animation-delay:-2s}}.landing-page .globe-label.three{{left:12%;bottom:14%;animation-delay:-3s}}
.landing-page .globe-center-tag{{position:absolute;bottom:25px;left:50%;transform:translateX(-50%);font-size:10px;letter-spacing:.16em;text-transform:uppercase;color:var(--oa-muted);white-space:nowrap}}
.landing-page .landing-stats{{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;padding:18px 0 34px;border-block:1px solid var(--oa-line)}}
.landing-page .landing-stats div{{padding:20px 22px;border:1px solid var(--oa-line);border-radius:16px;background:var(--oa-panel);transition:transform .25s,border-color .25s}}
.landing-page .landing-stats div:hover{{transform:translateY(-5px);border-color:var(--oa-purple)}}
.landing-page .landing-stats strong{{display:block;font-size:clamp(30px,4vw,46px);letter-spacing:-.06em}}
.landing-page .landing-stats span{{font-size:12px;color:var(--oa-muted)}}
.landing-page .landing-freshness{{color:var(--oa-muted);font-size:12px;margin:12px 0 0}}
.landing-page .coverage-section,.landing-page .landing-section{{padding:80px 0}}
.landing-page .coverage-head{{display:flex;justify-content:space-between;align-items:end;gap:24px;margin-bottom:28px}}
.landing-page .coverage-head h2,.landing-page .landing-section h2,.landing-page .landing-early h2{{font-size:clamp(32px,4.4vw,54px);line-height:1.05;letter-spacing:-.06em;margin:12px 0}}
.landing-page .coverage-head p{{max-width:420px;color:var(--oa-muted);line-height:1.7}}
.landing-page .market-grid{{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}}
.landing-page .market-card{{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:19px 20px;border:1px solid var(--oa-line);border-radius:14px;background:var(--oa-panel);color:var(--oa-ink);text-decoration:none;transition:transform .22s,border-color .22s,background .22s}}
.landing-page .market-card:hover{{transform:translateY(-4px);border-color:var(--oa-purple);background:var(--oa-soft)}}
.landing-page .market-card span{{color:var(--oa-muted);font-size:12px}}.landing-page .market-card b{{font-size:14px}}
.landing-page .recent-opportunities .recent-grid{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}}
.landing-page .recent-opportunities .job{{border:1px solid var(--oa-line);border-radius:15px;background:var(--oa-panel);padding:18px;transition:transform .22s,border-color .22s,box-shadow .22s}}
.landing-page .recent-opportunities .job:hover{{transform:translateY(-4px);border-color:var(--oa-purple);box-shadow:0 15px 38px #2d245012}}
.landing-page .landing-features{{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}}
.landing-page .landing-features a{{border:1px solid var(--oa-line);border-radius:17px;padding:26px;background:var(--oa-panel);color:var(--oa-ink);text-decoration:none;transition:transform .25s,border-color .25s,box-shadow .25s}}
.landing-page .landing-features a:hover{{transform:translateY(-6px);border-color:var(--oa-purple);box-shadow:0 18px 40px #2d245012}}
.landing-page .landing-features span,.landing-page .landing-features b{{color:var(--oa-purple);font-size:11px;letter-spacing:.06em}}
.landing-page .landing-features h3{{font-size:22px;letter-spacing:-.04em}}.landing-page .landing-features p{{color:var(--oa-muted);line-height:1.65}}
.landing-page .landing-early{{display:flex;justify-content:space-between;align-items:center;gap:25px;padding:clamp(25px,5vw,58px);border:1px solid var(--oa-line);border-radius:22px;background:var(--oa-soft)}}
.landing-page .landing-early>div{{max-width:690px}}.landing-page .landing-early p:not(.eyebrow){{color:var(--oa-muted);line-height:1.7}}
.landing-page .landing-early .primary{{white-space:nowrap;border-radius:999px;padding:14px 22px;background:var(--oa-purple);color:white}}
.landing-page .landing-last{{border-top:1px solid var(--oa-line)}}
.landing-page .landing-last p{{color:var(--oa-muted)}}
@keyframes oa-float{{0%,100%{{transform:translateY(0)}}50%{{transform:translateY(-10px)}}}}
@keyframes oa-pulse{{0%,100%{{box-shadow:0 0 0 5px color-mix(in srgb,var(--oa-purple) 14%,transparent)}}50%{{box-shadow:0 0 0 9px color-mix(in srgb,var(--oa-purple) 5%,transparent)}}}}
@keyframes oa-orbit{{to{{transform:translate(-50%,-50%) rotate(360deg)}}}}
@media(max-width:900px){{.landing-page .landing-hero{{grid-template-columns:1fr;min-height:0;padding-top:55px}}.landing-page .landing-preview{{min-height:420px}}}}
@media(max-width:620px){{.landing-page main{{padding-inline:15px}}.landing-page .landing-copy h1{{font-size:clamp(48px,13vw,68px)}}.landing-page .landing-stats{{grid-template-columns:1fr;gap:8px}}.landing-page .landing-stats div{{padding:14px 17px}}.landing-page .coverage-section,.landing-page .landing-section{{padding:48px 0}}.landing-page .coverage-head{{display:block}}.landing-page .market-grid,.landing-page .recent-opportunities .recent-grid,.landing-page .landing-features{{grid-template-columns:1fr}}.landing-page .landing-early{{display:block}}.landing-page .landing-early .primary{{display:inline-flex;margin-top:12px}}.landing-page .landing-preview{{min-height:350px}}.landing-page .pixel-globe{{width:95%}}.landing-page .globe-label{{padding:7px 9px;font-size:10px}}.landing-page .globe-label b{{font-size:12px}}}}
@media(prefers-reduced-motion:reduce){{.landing-page *, .landing-page *:before,.landing-page *:after{{animation:none!important;transition:none!important;scroll-behavior:auto!important}}}}
</style>
<section class="landing-hero">
 <div class="landing-copy">
  <p class="landing-kicker"><span></span> OPEN SOURCE · EMPLOYER-DIRECT JOB DISCOVERY</p>
  <h1>Find work that<br><em>moves you forward.</em></h1>
  <p>One place to discover opportunities from real employer career sites. Search globally, apply at the source, and keep your next move organized.</p>
  <form class="hero-search" action="/jobs/" method="get">
   <label for="hero-query">ROLE, SKILL OR COMPANY</label><label for="hero-location">LOCATION</label>
   <input id="hero-query" name="q" type="search" placeholder="e.g. Software engineer, Python…">
   <input id="hero-location" name="location" placeholder="City, country or remote">
   <button class="primary" type="submit">Explore opportunities <span aria-hidden="true">↗</span></button>
  </form>
  <div class="hero-links"><a href="/jobs/internships/">Explore internships →</a><a href="/jobs/remote/">Remote opportunities →</a><a href="/sign-in/">Get early access →</a></div>
 </div>
 <div class="landing-preview" aria-label="Pixel globe showing global job discovery">
  <div class="globe-wrap">
   <svg class="pixel-globe" viewBox="0 0 240 240" role="img" aria-label="Dotted globe representing global employer coverage">
    <circle class="globe-ring" cx="120" cy="120" r="112"/><circle class="globe-ring" cx="120" cy="120" r="83"/>
    <ellipse class="globe-ring" cx="120" cy="120" rx="48" ry="112"/><ellipse class="globe-ring" cx="120" cy="120" rx="88" ry="112"/>
    <g>{globe}</g>
   </svg>
   <div class="globe-label one"><b>{count:,}+</b><small>recent listings</small></div>
   <div class="globe-label two"><b>{companies:,}</b><small>employers tracked</small></div>
   <div class="globe-label three"><b>Global</b><small>discover by location</small></div>
   <div class="globe-center-tag">Opportunities without borders</div>
  </div>
 </div>
</section>
<section class="landing-stats" aria-label="Current job discovery snapshot">
 <div><strong>{count:,}</strong><span>Recently observed listings</span></div>
 <div><strong>{companies:,}</strong><span>Employers with recent listings</span></div>
 <div><strong>Free</strong><span>No account needed to browse</span></div>
</section>
<p class="landing-freshness">Snapshot updated: {escape(refresh)} · Always verify availability on the employer website.</p>
<section class="coverage-section">
 <div class="coverage-head"><div><p class="eyebrow">GLOBAL COVERAGE</p><h2>Opportunities, from every direction.</h2></div><p>Explore employer-direct roles by location. Job availability changes, so every opportunity links back to its original employer source.</p></div>
 <div class="market-grid">{market_cards}</div>
</section>
<section class="landing-section recent-opportunities"><p class="eyebrow">FRESH FROM EMPLOYERS</p><h2>Recently discovered opportunities.</h2><p>Browse recently observed roles and confirm the latest details with the employer.</p><div class="recent-grid">{recent or "<p>No recent listings yet. Explore monitored employers.</p>"}</div><a class="secondary" href="/jobs/">Browse all jobs →</a></section>
<section class="landing-section"><p class="eyebrow">A CLEARER WAY TO MOVE FORWARD</p><h2>From discovery to your next step.</h2><div class="landing-features">
 <a href="/jobs/"><span>01 / DISCOVER</span><h3>Find relevant roles</h3><p>Search by role, skills, company, location and workplace. Explore direct employer listings.</p><b>Browse jobs →</b></a>
 <a href="/tracker/"><span>02 / ORGANIZE</span><h3>Keep every application in view</h3><p>Save opportunities, manage stages, and keep your notes locally on your device.</p><b>Open tracker →</b></a>
 <a href="/tools/"><span>03 / PREPARE</span><h3>Make informed decisions</h3><p>Use free career tools to compare resume keywords and estimate compensation.</p><b>Explore career tools →</b></a>
</div></section>
<section class="landing-early"><div><p class="eyebrow">EARLY ACCESS · IN DEVELOPMENT</p><h2>Your next step, with less busywork.</h2><p>Join the waitlist for personalized resume matching, advanced recommendations and consent-based application assistance. No automatic submissions without your approval.</p></div><a class="primary" href="/sign-in/">Join early access ↗</a></section>
<section class="landing-section landing-last"><h2>Built in the open.</h2><p>Independent, AGPL-3.0 licensed software. No sponsored job ranking. No mandatory account for discovery.</p><a href="https://github.com/OpenApplyBot/jobs">Explore the source ↗</a></section>\'\'\'

def waitlist():
    return \'\'\'<section class="waitlist-shell"><div class="waitlist-copy"><p class="eyebrow">OPENAPPLYBOT / EARLY ACCESS</p><h1>Your next opportunity, with less busywork.</h1><p>Advanced features are in development. Request an invitation to be notified when they become available.</p><ul><li>Personalized resume-to-job matching</li><li>Relevant job recommendations</li><li>Application assistance and reviewed submissions</li><li>Optional account and sync</li></ul><a href="/jobs/">Continue browsing without an account →</a></div><div class="waitlist-card"><h2>Request early access</h2><p>Sign-in is not available yet. This is an email-based invitation request, not account creation.</p><form id="waitlist-form"><label for="waitlist-email">Email address</label><input id="waitlist-email" type="email" required maxlength="254" autocomplete="email" placeholder="you@example.com"><fieldset><legend>I'm interested in</legend><label class="check"><input type="checkbox" name="interest" value="Resume matching" checked> Resume matching</label><label class="check"><input type="checkbox" name="interest" value="Recommendations"> Recommendations</label><label class="check"><input type="checkbox" name="interest" value="Application assistance"> Application assistance</label></fieldset><label class="check"><input type="checkbox" id="waitlist-consent" required> I agree to send my email and selected interests to OpenApplyBot for early-access updates.</label><button class="primary" type="submit">Open invitation email ↗</button><p id="waitlist-status" role="status" class="small muted"></p></form><p class="small muted">Your email stays in this form until you send the draft through your email app. No resume, password or account credentials are collected. <a href="/privacy/">Privacy</a>.</p><noscript><p>Email <a href="mailto:openapplybot@gmail.com?subject=Early%20access%20request">openapplybot@gmail.com</a> to request an invitation.</p></noscript></div></section>\'\'\'
