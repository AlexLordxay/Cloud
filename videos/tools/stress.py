# Наголоси за словником goroh.pp.ua перед озвучкою: python3 stress.py вогняний засяяти …  (початкова форма слова)
import sys, re, html, urllib.request, urllib.parse
for w in sys.argv[1:]:
    try:
        r = urllib.request.Request('https://goroh.pp.ua/' + urllib.parse.quote('Словозміна/' + w), headers={'User-Agent': 'Mozilla/5.0'})
        t = html.unescape(urllib.request.urlopen(r, timeout=20).read().decode('utf8', 'ignore'))
        t = re.sub(r'<[^>]*>', '', re.sub(r'<(script|style).*?</\1>', '', t, flags=re.S))
        f = [x for x in re.findall("[а-яіїєґА-ЯІЇЄҐ'’\u0301-]+", t) if '\u0301' in x and x.replace('\u0301', '').lower()[:4] == w[:4]]
        print(w, '→', ' '.join(dict.fromkeys(f)) or 'нема')
    except Exception as e: print(w, '→', e)
