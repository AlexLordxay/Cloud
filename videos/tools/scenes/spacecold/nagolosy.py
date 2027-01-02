# усі форми слів із voice_text.txt за goroh.pp.ua: чи збігається поставлений наголос, де є кілька варіантів
import re,html,sys,urllib.request,urllib.parse
from concurrent.futures import ThreadPoolExecutor as P
A='\u0301'; t=open(sys.argv[1]).read(); V='аеєиіїоуюяАЕЄИІЇОУЮЯ'
W=list(dict.fromkeys(w.lower() for w in re.findall("[а-яіїєґА-ЯІЇЄҐ'"+A+"]+",t)))
def q(s):
    try:
        r=urllib.request.Request('https://goroh.pp.ua/'+urllib.parse.quote(s),headers={'User-Agent':'Mozilla/5.0'})
        return re.sub(r'<[^>]*>','',re.sub(r'(?s)<(script|style).*?</\1>','',html.unescape(urllib.request.urlopen(r,timeout=15).read().decode('utf8','ignore'))))
    except Exception as e: return ''
def f(w):
    b=w.replace(A,'')
    if sum(c in V for c in b)<2: return
    x=q('Словозміна/'+b)+' '+q('Тлумачення/'+b)
    o={z.lower().replace('’',"'") for z in re.findall("[а-яіїєґА-ЯІЇЄҐ'’"+A+"]+",x) if A in z}
    return w,sorted(z for z in o if z.replace(A,'')==b)
for r in P(8).map(f,W):
    if r: print('OK ' if r[1]==[r[0]] else ('?? ' if not r[1] else ('!! ' if A in r[0] or len(r[1])>1 else '-- ')),r[0],'→',*r[1])
