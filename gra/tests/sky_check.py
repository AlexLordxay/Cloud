# звіряє висоту й азимут сузір'їв, пораховані грою (рядок AZ із tests/sky.js), із бібліотекою ephem:  node gra/tests/sky.js | python3 gra/tests/sky_check.py
import sys, json, math, datetime, ephem
for l in sys.stdin:
    if not l.startswith('AZ '): print(l.rstrip()); continue
    w = 0
    for d in json.loads(l[3:]):
        t = datetime.datetime.fromtimestamp(d['t'] / 1000, datetime.timezone.utc).replace(tzinfo=None); o = ephem.Observer(); o.lat, o.lon, o.pressure, o.date = '50.45', '30.52', 0, t; print(t, 'UTC')
        for i, ra, dec, a, z, s in d['c']:
            b = ephem.FixedBody(); b._ra, b._dec, b._epoch = math.radians(ra), math.radians(dec), ephem.J2000; b.compute(o); A, Z = math.degrees(b.alt), math.degrees(b.az); e = max(abs(A - a), abs((Z - z + 180) % 360 - 180) * math.cos(b.alt)); w = max(w, e); print(f'  {i} гра {a:6.1f} {z:6.1f}  ephem {A:6.1f} {Z:6.1f}  {s}')
    print(f'найбільша розбіжність {w:.2f}°')
