from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
import json
root=Path('dist')
class Links(HTMLParser):
    def handle_starttag(self,tag,attrs):
        for key,value in attrs:
            if key not in ('href','src') or not value or not value.startswith('/') or value.startswith('//'): continue
            path=root / unquote(urlsplit(value).path).lstrip('/')
            if path.is_dir(): path=path/'index.html'
            assert path.is_file(), f'Missing local link: {value}'
for page in root.rglob('*.html'): Links().feed(page.read_text())
assert 'jahresendspurt-2026.webp' in (root/'index.html').read_text()
assert '20 %' in (root/'monatsaktionen/index.html').read_text()
assert 'dezember-aktion' in (root/'kontakt/index.html').read_text()
assert all('november' not in p.read_text().lower() for p in root.rglob('*.html'))
for route in ('angebot','en/angebot','en','en/monatsaktionen','en/kontakt'):
    assert (root/route/'index.html').is_file(), route
assert '31.12.2026' in (root/'monatsaktionen/index.html').read_text()
assert 'Book up to and including 31 December 2026' in (root/'en/monatsaktionen/index.html').read_text()
assert 'hreflang="en"' in (root/'index.html').read_text()
print(f'{len(list(root.rglob("*.html")))} pages, bilingual navigation, legacy offer routes and year-end promotion checked.')
