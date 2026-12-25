"""Build static English pages with reciprocal language links and legacy offer URLs."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit
import html,json,re

class LocalizedHTML(HTMLParser):
 def __init__(self,translations,base,path,english):
  super().__init__(convert_charrefs=True);self.out=[];self.tr=translations;self.base=base;self.path=path;self.en=english;self.script=None
 def translate(self,text):
  if not self.en:return text
  stripped=html.unescape(text).strip()
  if not stripped:return text
  value=self.tr.get(stripped)
  if value is None and not re.search('[a-zA-ZäöüÄÖÜß]',stripped):value=stripped
  if value is None:raise ValueError('Missing translation: '+stripped)
  return text[:len(text)-len(text.lstrip())]+html.escape(value,quote=False)+text[len(text.rstrip()):]
 def route(self,url):
  if self.en and url.startswith('/') and not url.startswith('//') and not url.startswith(('/assets/','/style.css','/app.js')):return '/en'+url
  if self.en and url.startswith(self.base+'/') and '/assets/' not in url and not url.endswith('/#business'):return self.base+'/en'+url[len(self.base):]
  return url
 def schema(self,obj):
  if isinstance(obj,dict):return {k:('en-GB' if k=='inLanguage' else self.schema(v)) for k,v in obj.items()}
  if isinstance(obj,list):return [self.schema(v) for v in obj]
  if isinstance(obj,str):return self.route(self.tr.get(obj,obj))
  return obj
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag=='script':self.script=a.get('type','script')
  if tag=='html':a['lang']='en' if self.en else 'de'
  if tag=='option' and 'value' not in a:self.pending_option=len(self.out)
  if a.get('data-language'):
   lang=a['data-language'];a['href']=('/en' if lang=='en' else '')+self.path
   a.pop('aria-current',None)
   if (lang=='en')==self.en:a['aria-current']='true'
  else:
   for k in ('href','action'):
    if a.get(k):a[k]=self.route(a[k])
  if self.en:
   for k in ('alt','aria-label','placeholder'):
    if a.get(k):a[k]=html.unescape(self.translate(a[k]))
   if tag=='meta':
    if a.get('name')=='description' or a.get('property') in ('og:title','og:description'):a['content']=html.unescape(self.translate(a['content']))
    if a.get('property')=='og:locale':a['content']='en_GB'
    if a.get('property')=='og:url':a['content']=self.route(a['content'])
  self.out.append('<'+tag+''.join(' '+k+('="'+html.escape(v,quote=True)+'"' if v is not None else '') for k,v in a.items())+'>')
 def handle_endtag(self,tag):
  if tag=='script':self.script=None
  if tag=='head':
   for lang,p in [('de',self.path),('en','/en'+self.path),('x-default',self.path)]:self.out.append(f'<link rel="alternate" hreflang="{lang}" href="{self.base+p}">')
  self.out.append('</'+tag+'>')
 def handle_data(self,data):
  if self.script:
   self.out.append(json.dumps(self.schema(json.loads(data)),ensure_ascii=False) if self.en and self.script=='application/ld+json' else data);return
  if hasattr(self,'pending_option'):
   idx=self.pending_option;self.out[idx]=self.out[idx][:-1]+' value="'+html.escape(data,quote=True)+'">';del self.pending_option
  self.out.append(self.translate(data))
 def handle_entityref(self,name):self.out.append('&'+name+';')
 def handle_charref(self,name):self.out.append('&#'+name+';')
 def handle_decl(self,decl):self.out.append('<!'+decl+'>')
 def handle_comment(self,data):self.out.append('<!--'+data+'-->')

def localize(root,base,paths):
 tr=json.loads((Path(__file__).parent.parent/'content/en.json').read_text())
 # Local hosting copy differs only in this factual provider name.
 for key,value in list(tr.items()):
  if 'über Sites bereitgestellt' in key:tr[key.replace('über Sites bereitgestellt','über Hetzner bereitgestellt')]=value.replace('through Sites','through Hetzner')
 for path in paths:
  source=root/path.strip('/')/'index.html';raw=source.read_text()
  for english in (False,True):
   parser=LocalizedHTML(tr,base,path,english);parser.feed(raw)
   target=root/('en'+path if english else path).strip('/')/'index.html';target.parent.mkdir(parents=True,exist_ok=True);target.write_text(''.join(parser.out))
 # Static fallback serves the complete offer if a host does not support redirect rules.
 for prefix in ('','en/'):
  target=root/prefix/'angebot/index.html';target.parent.mkdir(parents=True,exist_ok=True);target.write_text((root/prefix/'monatsaktionen/index.html').read_text())
 (root/'_redirects').write_text('/angebot /monatsaktionen/ 301\n/angebot/ /monatsaktionen/ 301\n/en/angebot /en/monatsaktionen/ 301\n/en/angebot/ /en/monatsaktionen/ 301\n')
 return ['/en'+p for p in paths]
