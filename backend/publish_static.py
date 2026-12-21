"""Split the standalone file into assets for the portfolio's self-only CSP."""
import re
from pathlib import Path
root=Path(__file__).resolve().parents[1]
out=root/'site/cardlab'
out.mkdir(parents=True,exist_ok=True)
html=(root/'CardLab.html').read_text()
css='\n'.join(re.findall('<style>(.*?)</style>',html,re.S))
js=re.search('<script>(.*?)</script>',html,re.S)[1]
html=re.sub('<style>.*?</style>','',html,flags=re.S)
html=re.sub('<script>.*?</script>','<script src="./table.js"></script>',html,flags=re.S)
html=html.replace('<header>', '<link rel="stylesheet" href="./table.css"><div class="backlink"><a href="/projects/#cardlab">← Shishir Lohar · Projects</a><span>Practice table · Virtual chips</span></div><header>')
css+='\n.backlink{width:min(1160px,94%);margin:14px auto 0;display:flex;justify-content:space-between;color:#a7b9b2;font-size:12px;gap:14px}.backlink a{color:#edce92}'
js+="\nif (location.hash==='#poker') { const openPoker=()=>busy?requestAnimationFrame(openPoker):$('holdTab').click(); openPoker() }\n"
assert ' style=' not in js and ' style=' not in html
for f,s in [('index.html',html),('table.js',js),('table.css',css)]:
    (out/f).write_text(s)
