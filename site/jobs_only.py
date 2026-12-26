"""Build a jobs-only Pages directory from the validated static snapshot."""
from pathlib import Path
from html import escape as esc
import json
import shutil

root = Path(__file__).parent
dist = root / 'dist'
import sys
out = Path(sys.argv[1])
out.mkdir(exist_ok=True)
if any(out.iterdir()):
    raise SystemExit('Use an empty output directory')
index = max((dist/'immutable/data').glob('index.*.json'), key=lambda p:p.stat().st_mtime)
meta = json.loads(index.read_text())
index_url = '/' + index.relative_to(dist).as_posix()

def copy(path):
    target = out/path.lstrip('/')
    target.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(dist/path.lstrip('/'),target)

for path in [index_url,*meta['files'],*meta.get('search',{}).get('records',[]),*meta.get('search',{}).get('buckets',[])]:
    if (dist/path.lstrip('/')).exists():
        copy(path)
if (dist/'immutable/assets/company-icons').exists():
    shutil.copytree(dist/'immutable/assets/company-icons',out/'immutable/assets/company-icons')
# Publish the actual rendered homepage (landing.py), not the legacy static template.
shutil.copyfile(dist/'index.html',out/'index.html')
shutil.copytree(dist/'assets',out/'assets',dirs_exist_ok=True)

# Mix companies so a single large employer cannot fill the opening screen.
first = {}
for path in reversed(meta['files']):
    for j in json.loads((dist/path.lstrip('/')).read_text()):
        if j['url'].startswith(('https://','http://')):
            first.setdefault(j['company'],j)
        if len(first)>=18:
            break
    if len(first)>=18:
        break
def card(j):
    title,company,location,url,icon=[esc(j.get(k) or '') for k in ['title','company','location','url','favicon_url']]
    return f'<article data-id="{j["id"]}"><img alt="" src="{icon}" width="38" height="38"><div><h2>{title}</h2><span>{company}</span></div><div class="location">{location}</div><a href="{url}" target="_blank" rel="noopener noreferrer">Apply ↗</a></article>'

html=(root/'board.html').read_text().replace('@INDEX@',index_url).replace('@DATE@',meta['generated_at'][:10]).replace('@TOTAL@',f"{meta['count']:,}").replace('@ROWS@',''.join(map(card,first.values())))
html=html.replace('@PARSER@',(root.parent/'agents/search.mjs').read_text().replace('export function','function'))
(out/'setup').mkdir()
shutil.copyfile(root/'setup.html',out/'setup/index.html')
shutil.copyfile(root/'openapplybot.postman_collection.json',out/'setup/openapplybot.postman_collection.json')
for path in ['jobs/index.html','jobs/internships/index.html']:
    (out/path).parent.mkdir(parents=True,exist_ok=True)
    (out/path).write_text(html)
(out/'_redirects').write_text('/jobs/* /jobs/index.html 200\n')

