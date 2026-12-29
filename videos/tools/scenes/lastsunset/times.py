# Захід 31.12.2026 і схід 1.01.2027 у містах (ephem і astronomy-engine — дві незалежні бібліотеки): верхній край Сонця, заломлення 34′
import json, math, os, ephem, astronomy as A
C = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'firststar', 'cities.json'))); N = {'luhansk': 'Луганськ', 'kharkiv': 'Харків', 'donetsk': 'Донецьк', 'sumy': 'Суми', 'dnipro': 'Дніпро', 'zaporizhzhia': 'Запоріжжя', 'chernihiv': 'Чернігів', 'kyiv': 'Київ', 'simferopol': 'Сімферополь', 'kherson': 'Херсон', 'odesa': 'Одеса', 'vinnytsia': 'Вінниця', 'rivne': 'Рівне', 'lviv': 'Львів', 'uzhhorod': 'Ужгород', 'vyzhnytsia': 'Вижниця'}
P = {N[k]: v[:2] for k, v in C.items()}; P.update({'Полтава': (49.588, 34.551), 'Черкаси': (49.444, 32.060), 'Кропивницький': (48.508, 32.262), 'Миколаїв': (46.975, 31.995), 'Житомир': (50.255, 28.659), 'Хмельницький': (49.423, 26.987), 'Луцьк': (50.747, 25.325), 'Тернопіль': (49.553, 25.594), 'Чернівці': (48.292, 25.936), 'Івано-Франківськ': (48.922, 24.711), 'Севастополь': (44.60, 33.52)})
def f(d): m = int(round((d - int(d)) * 1440 + 0)); m = (m + 120) % 1440; return f'{m // 60:02d}:{m % 60:02d}'
def ep(la, lo, day, rise):
    o = ephem.Observer(); o.lat, o.lon = str(la), str(lo); o.pressure = 0; o.horizon = '-0:34'; o.date = day + ' 00:00'; d = float((o.next_rising if rise else o.next_setting)(ephem.Sun())) + .5; return d
def ae(la, lo, y, m, d, rise): t = A.SearchRiseSet(A.Body.Sun, A.Observer(la, lo, 0), A.Direction.Rise if rise else A.Direction.Set, A.Time.Make(y, m, d, 0, 0, 0), 1); return t.ut + .5
if __name__ == '__main__':
    R = [(ep(*p, '2026/12/31', False), f(ep(*p, '2026/12/31', False)), f(ae(*p, 2026, 12, 31, False)), n, f(ep(*p, '2027/1/1', True)), f(ae(*p, 2027, 1, 1, True))) for n, p in P.items()]; R.sort(); [print(n, a, b, '| схід', c, d) for _, a, b, n, c, d in R]; print(' · '.join(f'{n} {a}' for _, a, b, n, c, d in R)); R.sort(key=lambda r: r[4]); print(' · '.join(f'{n} {c}' for _, a, b, n, c, d in R))
