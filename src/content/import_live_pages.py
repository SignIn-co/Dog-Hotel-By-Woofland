import json,re,html
from bs4 import BeautifulSoup, NavigableString, Comment
BOOK='{BOOK}'
RE={'/free-trial-doggy-daycare-session':BOOK,'/book-online':BOOK,'/assesment-free-trial-booking':BOOK,'/dog-boarding-registration':BOOK,'/dog-daycare-auckland':'/dog-daycare','/dog-boarding-farm-stay':'/dog-boarding','/event-list':'/blog','/takapuna-dog-day-out':'/dog-daycare-takapuna'}
def link(h):
    h=(h or '').strip()
    m=re.match(r'(?:https?://)?(?:www\.)?woofland\.co\.nz(/.*)?$',h)
    if m: h=m.group(1) or '/'
    if h.startswith('/'):
        p=h.split('?')[0].rstrip('/') or '/'
        return RE.get(p,h if '#' in h else p)
    if h.startswith('www.'): return 'https://'+h
    return h
def inl(e,skip=()):
    out=''
    for c in e.children:
        if isinstance(c,Comment): continue
        if isinstance(c,NavigableString): out+=html.escape(re.sub(r'\s+',' ',str(c).replace('\u200b','')),quote=False); continue
        if c in skip: continue
        t=inl(c)
        if c.name in('strong','b') and t.strip(): out+='<strong>'+t.strip()+'</strong>'+(' ' if t.endswith(' ') else '')
        elif c.name in('em','i') and t.strip(): out+='<em>'+t+'</em>'
        elif c.name=='a' and c.get('href') and t.strip(): out+=f'<a href="{html.escape(link(c["href"]))}">{t}</a>'
        elif c.name=='br': out+=' '
        else: out+=t
    return re.sub(r'\s+',' ',out)
def T(e): return inl(e).strip()
P=lambda e:'' if e is None else re.sub(r'\s+',' ',e.get_text(' ',strip=True)).strip()
EMOJI=re.compile('[\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F\u23F0-\u23FF]+')
BLOCK=['div','p','h1','h2','h3','h4','ul','ol','table','section','article','details','button','img','header','main','aside']
def parse(src):
    i=src.find('<!DOCTYPE')
    if 0<i<400 and src[:i].strip().startswith('Yes.'): src=src[i:].rsplit('```',1)[0]
    s=BeautifulSoup(src,'html.parser')
    for c in s.find_all(string=lambda t:isinstance(t,Comment)): c.extract()
    for x in s(['style','script','link','meta','title','svg']): x.decompose()
    for x in s.find_all(class_=['expand-row','faq-ref-x']): x.decompose()
    tk=[]
    def cls(e): return set(e.get('class') or [])
    def card(e,href=None):
        c=e.find(class_=re.compile(r'(badge|label|number|icon|step-num)$')); badge=''
        if c: badge=EMOJI.sub('',P(c)).strip(); c.extract()
        h=e.find(['h3','h4']) or e.find(class_=re.compile(r'(title|head)$')) or e.find('strong')
        title=''
        if h: title=P(h); h.extract()
        a=[x for x in e.find_all('a')] if href is None else []
        tk.append(['card',badge,title,T(e),link(href) if href else ''])
    CARD={'feature-card','service-card','info-card','wf-card','wf-room','wf-step','rhythm-card','sum-card','text-card','related-link','link-item','quick-item','info-row','wf-list-item','wf-air-point'}
    def walk(e):
        for c in list(e.children):
            if isinstance(c,NavigableString):
                t=re.sub(r'\s+',' ',str(c)).strip()
                if t and e.name not in('html','body','[document]'): tk.append(['p',html.escape(t,quote=False)])
                continue
            k=cls(c); n=c.name
            if n in('img','hr','head') or (n=='button' and not c.find(class_='faq-q')): 
                if n=='img' and c.get('src'): tk.append(['img',c['src'],c.get('alt','')])
                continue
            if k&CARD or (n=='div' and 'c' in k): card(c,c.get('href') if n=='a' else None); continue
            if k&{'hero-eyebrow','eye','kicker','wf-kicker','tc-eyebrow','pp-eyebrow','eyebrow','card-label'}: tk.append(['eyebrow',P(c)]); continue
            if n=='h1' or k&{'tc-title','pp-title'} or (k=={'title'}): tk.append(['h1',P(c)]); continue
            if k&{'hero-desc','l','hero-answer','pp-intro','subtitle'}: tk.append(['lead',T(c)]); continue
            if k&{'tc-meta','pp-meta','tc-warning','disclaimer','read-time','answer-note'}: tk.append(['note',EMOJI.sub('',T(c)).strip()]); continue
            if k&{'trust-bar','bar'}: tk.append(['trust',[EMOJI.sub('',P(x)).strip() for x in (c.find_all(class_='trust-item') or c.find_all('span'))]]); continue
            if 'hero-panel' in k: tk.append(['panel',P(c.find(class_='hero-panel-title')),[P(x) for x in c.find_all(class_='hero-panel-item')]]); continue
            if k&{'areas-tags'}: tk.append(['tags',[[P(x),link(x['href']) if x.get('href') else ''] for x in c.find_all(class_='area-tag')]]); continue
            if 'areas-title' in k: tk.append(['h3',P(c)]); continue
            if 'review-card' in k: tk.append(['review',P(c.find(class_='review-text')),P(c.find(class_='review-author'))]); continue
            if n=='details':
                q=P(c.find('summary')); c.find('summary').extract(); tk.append(['faq',q,T(c)]); continue
            if 'clause' in k:
                num=P(c.find(class_='clause-num')); ti=P(c.find(class_='clause-title')); b=c.find(class_='clause-body'); sub=[]
                old=tk[:]; tk.clear(); walk(b); sub=tk[:]; tk.clear(); tk.extend(old); tk.append(['clause',num,ti,sub]); continue
            if 'part-header' in k: tk.append(['h2',P(c.find(class_='part-title')),P(c.find(class_='part-tag'))]); continue
            if n=='button' and c.find(class_='faq-q'):
                b=c.find_next_sibling(); r=b.find(class_='faq-ref'); rt=P(r) if r else ''; r and r.extract(); c['data-done']='1'
                ps=[T(x) for x in b.find_all('p')] or [T(b)]
                tk.append(['faq',P(c.find(class_='faq-q')),'</p><p>'.join(ps)+(f' <em>{rt}</em>' if rt else '')]); b.clear(); continue
            if 'part-tag' in k or 'expand-row' in k or 'point' in k and 0: continue
            if 'sub-clause-title' in k or 'content-block-title' in k or 'card-title' in k: tk.append(['h3',P(c)]); continue
            if 'point' in k:
                d=c.find(class_='dot'); d and d.extract(); tk.append(['li',T(c)]); continue
            if 'content-block-head-icon' in k or 'card-icon' in k: continue
            if n in('h2','h3','h4'): tk.append([ 'h2' if n=='h2' else 'h3',P(c)]); continue
            if n in('ul','ol'): tk.append([n,[T(x) for x in c.find_all('li',recursive=False)]]); continue
            if n=='table': tk.append(['table',[[T(x) for x in r.find_all(['td','th'])] for r in c.find_all('tr')]]); continue
            if n=='p' or k&{'faq-answer','card-sub'}:
                t=T(c); t and tk.append(['p',t]); continue
            if n=='a' and (any('btn' in x for x in k) or 'cta' in ' '.join(k)): tk.append(['btn',P(c),link(c.get('href'))]); continue
            if n in('span','strong','a') and not c.find(['div','p','h2','h3']):
                t=T(c); t and tk.append(['p',t if n!='a' else f'<a href="{link(c.get("href"))}">{t}</a>']); continue
            if n in('div','aside') and not c.find(BLOCK) and any(isinstance(z,NavigableString) and str(z).strip() for z in c.children):
                t=EMOJI.sub('',T(c)).strip(); t and tk.append(['p',t]); continue
            walk(c)
    walk(s); return tk
if __name__=='__main__':
    import os
    out={}
    for f in ['dog-daycare-wairau-valley','dog-boarding-auckland','dog-hotel-auckland','dog-transport-auckland','dog-daycare-and-boarding-auckland','dog-care-north-shore','dog-pick-up-and-drop-off-north-shore','dog-daycare-albany','dog-daycare-auckland-city','dog-daycare-north-shore','dog-daycare-takapuna','typical-day-at-dog-daycare','why-woofland-hotel-boarding-is-the-bes','privacy-policy','terms-conditions','quick-read-terms-conditions']:
        src=open(f'embeds/{f}.html').read().replace('transport is $8 per day','transport is $11 per day').replace('<div class="feature-badge">$8</div>','<div class="feature-badge">$11</div>')
        tk=parse(src); out[f]=tk
        full=re.sub(r'\W+','',BeautifulSoup(re.sub(r'<(style|script|title|button)\b.*?</\1>' if 'clause-btn' not in src else r'<(style|script|title)\b.*?</\1>|<!--.*?-->','',src,flags=re.S),'html.parser').get_text())
        full=EMOJI.sub('',full)
        got=re.sub(r'\W+','',html.unescape(re.sub('<[^>]+>','',json.dumps(tk,ensure_ascii=False).replace('\\"','"'))))
        from collections import Counter
        print(f,len(tk),Counter(t[0] for t in tk).most_common(12),'chars',len(full),len(got))
    json.dump(out,open('pages.json','w'),ensure_ascii=False,indent=0)
