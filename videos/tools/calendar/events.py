import astronomy as A, math, json, datetime as dt
OBS=A.Observer(50.45,30.52,170)   # Kyiv
T0=A.Time.Make(2026,12,12,0,0,0); T1=A.Time.Make(2027,4,1,0,0,0)
def loc(t):
    u=t.Utc(); u=dt.datetime(u.year,u.month,u.day,u.hour,u.minute,int(u.second))
    off=3 if u>=dt.datetime(2027,3,28,1) else 2
    return u+dt.timedelta(hours=off)
def fmt(t): l=loc(t); return l.strftime('%Y-%m-%d %H:%M')
def alt(body,t):
    e=A.Equator(body,t,OBS,True,True); h=A.Horizon(t,OBS,e.ra,e.dec,A.Refraction.Normal); return h.altitude,h.azimuth
def compass(az):
    n=['пн','пн-сх','сх','пд-сх','пд','пд-зх','зх','пн-зх']; return n[int((az+22.5)//45)%8]
out=[]
def add(kind,t,text,**k): out.append(dict(kind=kind,local=fmt(t),text=text,**k))
# Moon phases
mq=A.SearchMoonQuarter(T0); names=['Молодик','Перша чверть','Повня','Остання чверть']
while mq.time.ut<T1.ut:
    add('phase',mq.time,names[mq.quarter]); mq=A.NextMoonQuarter(mq)
# Lunar apsides
ap=A.SearchLunarApsis(T0)
while ap.time.ut<T1.ut:
    add('apsis',ap.time,('Перигей' if ap.kind==A.ApsisKind.Pericenter else 'Апогей')+f' {ap.dist_km:.0f} км'); ap=A.NextLunarApsis(ap)
s26=A.Seasons(2026); s27=A.Seasons(2027)
add('season',s26.dec_solstice,'Зимове сонцестояння'); add('season',s27.mar_equinox,'Весняне рівнодення')
pe=A.SearchPlanetApsis(A.Body.Earth,T0); add('season',pe.time,f'Перигелій Землі {pe.dist_au*149597870.7:.0f} км')
# Eclipses
le=A.SearchLunarEclipse(T0)
while le.peak.ut<T1.ut:
    a,_=alt(A.Body.Moon,le.peak); add('ecl',le.peak,f'Місячне затемнення {le.kind} obsc={le.obscuration:.3f} penum_min={le.sd_penum:.1f} moon_alt_kyiv={a:.1f}'); le=A.NextLunarEclipse(le.peak)
se=A.SearchGlobalSolarEclipse(T0)
while se.peak.ut<T1.ut:
    add('ecl',se.peak,f'Сонячне затемнення {se.kind} lat={se.latitude} lon={se.longitude}'); se=A.NextGlobalSolarEclipse(se.peak)
# Oppositions / conjunctions / elongations
for b in [A.Body.Mars,A.Body.Jupiter,A.Body.Saturn,A.Body.Uranus,A.Body.Neptune]:
    for rl,nm in [(0,'Протистояння'),(180,'Сполучення з Сонцем')]:
        t=A.SearchRelativeLongitude(b,rl,T0)
        if t.ut<T1.ut:
            el=A.Elongation(b,t).elongation; il=A.Illumination(b,t)
            add('planet',t,f'{nm}: {b.name} elong={el:.1f} mag={il.mag:.2f} dist_au={il.geo_dist:.3f}')
for b in [A.Body.Mercury,A.Body.Venus]:
    t=T0
    for _ in range(4):
        e=A.SearchMaxElongation(b,t)
        if e.time.ut>T1.ut: break
        add('planet',e.time,f'Найбільша елонгація {b.name} {e.visibility} {e.elongation:.1f}°'); t=e.time.AddDays(10)
    for rl,nm in [(0,'Нижнє сполучення'),(180,'Верхнє сполучення')]:
        t=A.SearchRelativeLongitude(b,rl,T0)
        if t.ut<T1.ut: add('planet',t,f'{nm} {b.name}')
try:
    pm=A.SearchPeakMagnitude(A.Body.Venus,T0)
    if pm.time.ut<T1.ut: add('planet',pm.time,f'Венера найяскравіша mag={pm.mag:.2f}')
except Exception as ex: print('peak',ex)
# Stars
A.DefineStar(A.Body.Star1, 4.5987, 16.5093, 65)    # Aldebaran
A.DefineStar(A.Body.Star2, 10.1395, 11.9672, 79)   # Regulus
A.DefineStar(A.Body.Star3, 13.4199, -11.1613, 250) # Spica
A.DefineStar(A.Body.Star4, 16.4901, -26.4320, 550) # Antares
A.DefineStar(A.Body.Star5, 3.7914, 24.1051, 444)   # Pleiades (Alcyone)
A.DefineStar(A.Body.Star6, 7.7553, 28.0262, 34)    # Pollux
targets=[(A.Body.Mercury,'Меркурій',4),(A.Body.Venus,'Венера',5),(A.Body.Mars,'Марс',5),(A.Body.Jupiter,'Юпітер',5),(A.Body.Saturn,'Сатурн',5),
 (A.Body.Star1,'Альдебаран',3),(A.Body.Star2,'Регул',3),(A.Body.Star3,'Спіка',3),(A.Body.Star4,'Антарес',3),(A.Body.Star5,'Плеяди',2),(A.Body.Star6,'Поллукс',3)]
def sep(a,b,t):
    va=A.GeoVector(a,t,True); vb=A.GeoVector(b,t,True); return A.AngleBetween(va,vb)
def best_view(a,b,tmin):
    best=None
    for h in range(-20,21):
        t=tmin.AddDays(h/24); sa,_=alt(A.Body.Sun,t)
        if sa>-7: continue
        a1,az=alt(a,t); a2,_=alt(b,t)
        if a1<8 or a2<8: continue
        s=sep(a,b,t); key=abs(h)
        if best is None or s<best[1]-0.05 or (abs(s-best[1])<0.05 and key<best[3]): best=(t,s,(a1,az),key)
    return best
for bd,nm,lim in targets:
    step=1/24; t=T0; prev=None; pprev=None
    while t.ut<T1.ut:
        s=sep(A.Body.Moon,bd,t)
        if prev is not None and pprev is not None and prev[1]<s and prev[1]<pprev:
            if prev[1]<lim:
                bv=best_view(A.Body.Moon,bd,prev[0])
                if bv: add('conj',bv[0],f'Місяць біля: {nm} sep={bv[1]:.1f}° (min {prev[1]:.1f}° at {fmt(prev[0])}) alt={bv[2][0]:.0f} {compass(bv[2][1])}')
                else: add('conj_invisible',prev[0],f'Місяць біля: {nm} min {prev[1]:.1f}° — не видно з Києва')
        pprev=prev[1] if prev else None; prev=(t,s); t=t.AddDays(step)
# planet-planet
P=[(A.Body.Mercury,'Меркурій'),(A.Body.Venus,'Венера'),(A.Body.Mars,'Марс'),(A.Body.Jupiter,'Юпітер'),(A.Body.Saturn,'Сатурн')]
for i in range(len(P)):
    for j in range(i+1,len(P)):
        a,na=P[i]; b,nb=P[j]; t=T0; prev=None; pprev=None
        while t.ut<T1.ut:
            s=sep(a,b,t)
            if prev and pprev is not None and prev[1]<s and prev[1]<pprev and prev[1]<4:
                bv=best_view(a,b,prev[0])
                add('pp',prev[0],f'{na}–{nb} min {prev[1]:.2f}° '+(f'видно {fmt(bv[0])} alt={bv[2][0]:.0f} {compass(bv[2][1])}' if bv else 'не видно'))
            pprev=prev[1] if prev else None; prev=(t,s); t=t.AddDays(0.25)
out.sort(key=lambda e:e['local'])
for e in out: print(e['local'],e['kind'],e['text'])
json.dump(out,open('/tmp/claude-0/s/419786314978/scratchpad/cal/calc/events.json','w'),ensure_ascii=False,indent=1)
