# The sky calendar on the site: events_data.json (data.py) → planetarium/calendar/events.json, one .ics file per
# event (planetarium/calendar/ics/<id>.ics, for «Додати в календар») and the backgrounds (planetarium/calendar/img/).
# English (data_en.py): events_en.json and ics/en/<id>.ics — the same events, dates, pictures and links.
#   python3 data.py && python3 build_site.py [folder with the rendered backgrounds]
# Times are Kyiv winter time (UTC+2); the .ics files carry UTC, so the phone shows its own local time.
import json, os, sys, shutil, copy, datetime as dt
from data_en import EN, WD as WD_EN

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.abspath(os.path.join(HERE, '../../../planetarium/calendar'))
IMG_SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'img')

E = json.load(open(os.path.join(HERE, 'events_data.json')))
for e in E:
    if e['id'] == 'venus-jan':
        e['wh'] = e['wh'].replace("що Венера схожа на маленький півмісяць", "що Венера освітлена рівно наполовину")
    if e['id'] == 'moon-trio-mar':
        e['wh'] = "Вище й правіше від Місяця — Юпітер, яскравий і білий. Ліворуч — помаранчевий Марс. Гарний кадр навіть на телефон."

# When to remind (Kyiv time, minutes) — the useful hours of the night, not the exact instant.
ICS = {
    'geminids': ('2026-12-14 01:00', 300), 'q1-dec': ('2026-12-17 19:00', 180), 'solstice': ('2026-12-21 22:50', 10),
    'moon-pleiades-dec': ('2026-12-22 01:30', 90), 'ursids': ('2026-12-22 03:00', 180), 'supermoon': ('2026-12-24 16:00', 120),
    'moon-jupiter-dec': ('2026-12-27 23:00', 90), 'moon-mars-dec': ('2026-12-28 22:30', 90), 'q3-dec': ('2026-12-30 23:30', 120),
    'perihelion': ('2027-01-03 04:07', 10), 'venus-jan': ('2027-01-03 06:30', 60), 'quadrantids': ('2027-01-03 19:30', 180),
    'newmoon-jan': ('2027-01-07 19:00', 240), 'q1-jan': ('2027-01-15 19:00', 180), 'fullmoon-jan': ('2027-01-22 16:20', 120),
    'moon-jupiter-jan': ('2027-01-24 00:30', 90), 'q3-jan': ('2027-01-30 01:00', 120), 'mercury-feb': ('2027-02-03 17:30', 45),
    'jupiter': ('2027-02-11 20:00', 180), 'q1-feb': ('2027-02-14 18:30', 120), 'moon-pleiades-feb': ('2027-02-14 18:45', 60),
    'mars': ('2027-02-19 20:00', 180), 'moon-regulus-feb': ('2027-02-20 21:30', 90), 'penumbral': ('2027-02-20 23:10', 240),
    'moon-antares-feb': ('2027-02-28 05:30', 60), 'q3-feb': ('2027-02-28 05:45', 60), 'newmoon-mar': ('2027-03-08 20:00', 180),
    'moon-pleiades-mar': ('2027-03-13 22:30', 60), 'q1-mar': ('2027-03-15 19:30', 180), 'moon-trio-mar': ('2027-03-19 18:45', 90),
    'equinox': ('2027-03-20 22:24', 10), 'fullmoon-mar': ('2027-03-22 18:40', 120), 'moon-spica-mar': ('2027-03-24 03:30', 60),
    'q3-mar': ('2027-03-30 04:00', 60),
}
# «Показати в 3D»: the body, and the moment for the model (UTC) when it is inside 1800–2200.
D3 = {
    'apollo17': 'moon', 'q1-dec': ('moon', '2026-12-17T17:00:00Z'), 'solstice': ('earth', '2026-12-21T20:50:00Z'), 'apollo8': 'moon',
    'supermoon': ('moon', '2026-12-24T14:00:00Z'), 'jwst': 'earth', 'q3-dec': ('moon', '2026-12-30T19:00:00Z'),
    'perihelion': ('earth', '2027-01-03T02:07:00Z'), 'venus-jan': ('venus', '2027-01-03T04:30:00Z'), 'spirit': 'mars',
    'galileo': 'jupiter', 'korolov': 'earth', 'huygens': 'titan', 'q1-jan': ('moon', '2027-01-15T20:35:00Z'),
    'fullmoon-jan': ('moon', '2027-01-22T12:17:00Z'), 'kadenyuk': 'earth', 'q3-jan': ('moon', '2027-01-29T10:56:00Z'),
    'mercury-feb': ('mercury', '2027-02-03T15:30:00Z'), 'annular': ('earth', '2027-02-06T16:00:00Z'),
    'jupiter': ('jupiter', '2027-02-11T00:17:00Z'), 'q1-feb': ('moon', '2027-02-14T07:59:00Z'), 'paleblue': 'earth',
    'pluto': 'pluto', 'mars': ('mars', '2027-02-19T15:44:00Z'), 'penumbral': ('moon', '2027-02-20T23:12:00Z'),
    'q3-feb': ('moon', '2027-02-28T05:17:00Z'), 'uranus': 'uranus', 'q1-mar': ('moon', '2027-03-15T16:25:00Z'),
    'equinox': ('earth', '2027-03-20T20:24:00Z'), 'fullmoon-mar': ('moon', '2027-03-22T10:44:00Z'), 'q3-mar': ('moon', '2027-03-30T00:54:00Z'),
}
TIPS = {'met': 'met', 'moon': 'moon', 'ecl': 'moon', 'pl': 'pl', 'sea': None, 'hist': None}

os.makedirs(os.path.join(SITE, 'ics', 'en'), exist_ok=True); os.makedirs(os.path.join(SITE, 'img'), exist_ok=True)
stamp = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ')

def write_ics(e, path, en):
    start, mins = ICS[e['id']]
    t0 = dt.datetime.strptime(start, '%Y-%m-%d %H:%M') - dt.timedelta(hours=2)
    t1 = t0 + dt.timedelta(minutes=mins)
    f = lambda t: t.strftime('%Y%m%dT%H%M00Z')
    esc = lambda s: s.replace('\\', '\\\\').replace(';', '\\;').replace(',', '\\,').replace('\n', '\\n')
    url = f"https://nebozvid.com.ua/calendar/{'?lang=en' if en else ''}#{e['id']}"
    desc = esc(f"{e['when']}. {e['wh']}\n\n{url[8:]}")
    body = '\r\n'.join([
        'BEGIN:VCALENDAR', 'VERSION:2.0', f"PRODID:-//Nebozvid//Sky calendar//{'EN' if en else 'UK'}", 'CALSCALE:GREGORIAN', 'METHOD:PUBLISH',
        'BEGIN:VEVENT', f"UID:{e['id']}@nebozvid.com.ua", f'DTSTAMP:{stamp}', f'DTSTART:{f(t0)}', f'DTEND:{f(t1)}',
        f"SUMMARY:{esc(e['t'])} — {'Nebozvid' if en else 'Небозвід'}", f'DESCRIPTION:{desc}', f'URL:{url}',
        'BEGIN:VALARM', 'ACTION:DISPLAY', f"DESCRIPTION:{esc(e['t'])}", 'TRIGGER:-PT30M', 'END:VALARM',
        'END:VEVENT', 'END:VCALENDAR', ''])
    open(os.path.join(SITE, path), 'w', newline='').write(body)

E_EN = []
for e in E:
    if e['v'].startswith('не '): e['no'] = 1          # not visible from Ukraine: dimmed in the list
    if e['id'] in ICS:
        e['ics'] = f"ics/{e['id']}.ics"; write_ics(e, e['ics'], False)
    if e['id'] in D3:
        v = D3[e['id']]
        e['d3'] = f"/?date={v[1]}#{v[0]}" if isinstance(v, tuple) else f"/#{v}"
    if TIPS.get(e['c']): e['tips'] = TIPS[e['c']]
    e['img'] = 'img/' + e['img']
    src = os.path.join(IMG_SRC, os.path.basename(e['img']))
    if os.path.exists(src): shutil.copy(src, os.path.join(SITE, e['img']))
    n = copy.deepcopy(e); n.update(copy.deepcopy(EN[e['id']])); n.pop('b2', None)
    n['w'] = ' → '.join(WD_EN[x] for x in e['w'].split(' → '))
    if 'ics' in e:
        n['ics'] = f"ics/en/{e['id']}.ics"; write_ics(n, n['ics'], True)
    E_EN.append(n)
E.sort(key=lambda e: tuple(e["dt"]))
json.dump(E, open(os.path.join(SITE, 'events.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
E_EN.sort(key=lambda e: tuple(e["dt"]))
json.dump(E_EN, open(os.path.join(SITE, 'events_en.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
print(len(E), 'events;', sum(1 for e in E if 'ics' in e), 'ics;', len(os.listdir(os.path.join(SITE, 'img'))), 'images')
