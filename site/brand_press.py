"""Brand kit publishing and press-page content."""
from html import escape
from pathlib import Path
import shutil
def publish_kit(site,out):
    kit=site/"brand-kit"
    if not (kit/"OpenApplyBot-Brand-and-Press-Kit.zip").is_file():return False
    shutil.copytree(kit,out/"press/downloads")
    # Repackage the published kit to include current product tokens and documentation.
    from zipfile import ZipFile, ZIP_DEFLATED
    dest=out/"press/downloads"
    archive=dest/"OpenApplyBot-Brand-and-Press-Kit.zip"
    with ZipFile(archive,"w",ZIP_DEFLATED) as z:
        for f in sorted(dest.rglob("*")):
            if f.is_file() and f!=archive:z.write(f,f.relative_to(dest))
    return True
def press_page(full):
    head='<div class="content press-page"><p class="eyebrow">MEDIA RESOURCES / V1.0</p><h1>Press &amp; brand kit</h1><p class="press-lead">Find your next opportunity.</p><p>OpenApplyBot is an independent job discovery website that brings recently observed employer listings into one searchable place. Browse jobs and internships, save opportunities, and track applications locally without a mandatory account. Apply through the original employer listing.</p><p><a class="primary" href="mailto:openapplybot@gmail.com">Media contact ↗</a> <a class="secondary" href="https://github.com/OpenApplyBot/jobs">GitHub ↗</a></p><h2>Brand identity</h2><div class="press-logos"><div class="press-swatch light"><img src="/assets/brand/symbol-primary.svg" alt="OpenApplyBot symbol on light background"><strong>Primary</strong><a href="/assets/brand/symbol-primary.svg" download>SVG</a></div><div class="press-swatch dark"><img src="/assets/brand/symbol-reverse.svg" alt="OpenApplyBot symbol on dark background"><strong>Reverse</strong><a href="/assets/brand/symbol-reverse.svg" download>SVG</a></div></div><p>Preserve proportions and clear space. Use the light or dark variant for the appropriate background.</p><h2>Color palette</h2><div class="press-colors">'
    colors=[("Violet","#6246F5"),("Indigo","#4338CA"),("Ink","#131416"),("Soft violet","#F5F4FF"),("White","#FFFFFF"),("Dark surface","#14131B"),("Violet on dark","#A99BFF")]
    head+="".join('<div><span style="background:'+color+'"></span><strong>'+name+'</strong><code>'+color+'</code></div>' for name,color in colors)+'</div>'
    if full:
        root="/press/downloads/"
        def dl(path,label):return '<a class="secondary" href="'+root+escape(path,quote=True)+'" download>'+escape(label)+' ↓</a>'
        head+='<h2>Download media assets</h2><p>'+dl("OpenApplyBot-Brand-and-Press-Kit.zip","Complete brand and press kit")+'</p><div class="press-downloads">'
        for title,items in [
          ("Guidelines and press",[("01-brand/Brand-Guidelines.pdf","Brand guidelines PDF"),("02-press/Press-Fact-Sheet.pdf","Press fact sheet PDF"),("02-press/copy/press-copy.md","Press copy"),("02-press/copy/launch-announcement.md","Launch announcement"),("02-press/copy/brand-voice.md","Brand voice")]),
          ("Logo files",[("01-brand/logos/horizontal-primary.svg","Primary horizontal SVG"),("01-brand/logos/horizontal-reverse.svg","Reverse horizontal SVG"),("01-brand/logos/horizontal-primary.png","Primary transparent PNG"),("01-brand/logos/horizontal-reverse.png","Reverse transparent PNG"),("01-brand/logos/stacked-primary.svg","Stacked SVG"),("01-brand/icons/favicon.ico","Favicon ICO"),("01-brand/tokens/brand-tokens.json","Brand identity tokens JSON"),("01-brand/tokens/product-tokens.json","Product design tokens JSON"),("01-brand/tokens/product-guidelines.md","Product UI guidelines")]),
          ("Social graphics",[("02-press/social/"+n+".png",label) for n,label in [("og-default-dark","Default dark OG"),("og-default-light","Default light OG"),("internships-og","Internships OG"),("companies-og","Companies OG"),("tracker-og","Tracker OG"),("github-social-preview","GitHub social preview"),("linkedin-cover","LinkedIn cover"),("x-header","X header"),("product-hunt-thumbnail","Product Hunt thumbnail"),("launch-post-square","Square launch post"),("launch-post-landscape","Landscape launch post"),("social-avatar","Social avatar"),("story-portrait","Portrait story")]])]:
            head+='<section><h3>'+title+'</h3>'+''.join(dl(p,l) for p,l in items)+'</section>'
        head+='</div><h2>Social previews</h2><div class="press-preview-grid">'+''.join('<img loading="lazy" width="1200" height="630" src="'+root+'02-press/social/'+n+'.png" alt="'+label+' promotional artwork">' for n,label in [("og-default-dark","OpenApplyBot"),("internships-og","Internships"),("companies-og","Companies"),("tracker-og","Application tracker")])+'</div>'
    else:head+='<p>For the full original media package, contact <a href="mailto:openapplybot@gmail.com">openapplybot@gmail.com</a>.</p>'
    return head+'<h2>Editorial notes</h2><p>Listings may change; candidates should verify availability and eligibility with the original employer. OpenApplyBot is independent and not endorsed by employers it indexes. Promotional artwork is not a product screenshot. No award, traffic, user total or advertising approval is claimed.</p></div>'
