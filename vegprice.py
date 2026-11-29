# -*- coding: utf-8 -*-
"""
채소 가격 한눈에 - 매일 KAMIS 시세를 모아 홈페이지(docs/index.html)를 만들고 GitHub Pages에 올리는 프로그램.

사용법
  python vegprice.py            새 시세가 있으면 갱신·게시, 없으면 바로 종료
  python vegprice.py --force    새 시세가 없어도 홈페이지를 다시 만들고 게시
  python vegprice.py --no-push  게시(GitHub 업로드) 없이 홈페이지만 생성

자료 출처 (모두 KAMIS 농산물유통정보, 공개 웹페이지)
  - 중도매인 판매가격(상품, 서울·부산·대구·광주·대전 평균)
  - 가락시장 경락가격(상품): 로메인·셀러리·브로콜리
  - 온라인 가격조사: 온라인몰 평균·최저·최고가
파이썬 기본 라이브러리만 사용합니다(추가 설치 불필요).
"""
import json, os, re, sys, time, subprocess, datetime as dt
import urllib.request, urllib.parse
from html.parser import HTMLParser
from statistics import median

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, 'data')
DOCS = os.path.join(BASE, 'docs')
KAMIS = 'https://www.kamis.or.kr'
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'
KST = dt.timezone(dt.timedelta(hours=9))

# ── 품목 설정 ───────────────────────────────────────────────
# (이름, 분류, KAMIS 품목코드, 품종코드)  - 중도매인 판매가격
WHOLESALE = [
    ('배추', '엽채류', 211, ''), ('양배추', '엽채류', 212, ''), ('시금치', '엽채류', 213, ''),
    ('적상추', '엽채류', 214, '01'), ('청상추', '엽채류', 214, '02'), ('얼갈이배추', '엽채류', 215, ''),
    ('열무', '엽채류', 233, ''), ('미나리', '엽채류', 252, ''), ('깻잎', '엽채류', 253, ''),
    ('건고추', '조미채소', 241, ''), ('풋고추', '조미채소', 242, ''), ('붉은고추', '조미채소', 243, ''),
    ('깐마늘(국산)', '조미채소', 258, ''), ('양파', '조미채소', 245, ''), ('대파', '조미채소', 246, '00'),
    ('쪽파', '조미채소', 246, '02'), ('생강', '조미채소', 247, ''),
]
# (이름, 분류, 가락시장 품목코드, 단위(상자), 표시 단위)  - 가락시장 경락가격, 상품
GARAK = [
    ('로메인', '엽채류', 25210, '2키로상자', '2kg'),
    ('셀러리', '엽채류', 25600, '10키로상자', '10kg'),
    ('브로콜리', '엽채류', 25801, '8키로상자', '8kg'),
]
# (이름, 품목코드, 품종코드, 표시 단위)  - 온라인 가격조사
ONLINE = [
    ('배추', 211, '', '가을배추 1포기'), ('양배추', 212, '', '1포기'), ('시금치', 213, '', '100g'),
    ('청상추', 214, '02', '100g'), ('미나리', 252, '', '100g'), ('깻잎', 253, '', '100g'),
    ('건고추', 248, '', '고춧가루(국산) 1kg'), ('풋고추', 242, '03', '청양고추 100g'),
    ('깐마늘(국산)', 258, '', '1kg'), ('양파', 245, '', '1kg'), ('대파', 246, '', '1kg'),
    ('쪽파', 246, '02', '1kg'), ('브로콜리', 280, '', '국산 1개'),
]
YEARS = 5  # 비교·전망에 쓰는 과거 연수
PIN = ['쪽파', '로메인', '셀러리', '브로콜리']  # 홈페이지 맨 위에 고정할 관심 품목


def log(*a):
    print(dt.datetime.now(KST).strftime('%Y-%m-%d %H:%M:%S'), *a, flush=True)


# ── HTTP / HTML ────────────────────────────────────────────
def get(path, params, tries=3):
    url = KAMIS + path + '?' + urllib.parse.urlencode(params)
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Language': 'ko-KR,ko'})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read().decode('utf-8', 'replace')
        except Exception as e:  # 일시 오류는 재시도
            if k == tries - 1:
                raise
            log('재시도', path, e)
            time.sleep(3 * (k + 1))


class FirstTable(HTMLParser):
    """문서의 첫 번째 <table> 안의 행(셀 텍스트 목록)을 모읍니다. caption도 저장."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.depth = 0; self.done = False; self.rows = []; self.row = None; self.cell = None
        self.caption = ''; self.in_cap = False

    def handle_starttag(self, tag, attrs):
        if self.done: return
        if tag == 'table':
            self.depth += 1; return
        if self.depth != 1: return
        if tag == 'caption': self.in_cap = True
        elif tag == 'tr': self.row = []
        elif tag in ('td', 'th') and self.row is not None: self.cell = []
        elif tag == 'br' and self.cell is not None: self.cell.append(' ')

    def handle_endtag(self, tag):
        if self.done: return
        if tag == 'table':
            self.depth -= 1
            if self.depth == 0: self.done = True
            return
        if self.depth != 1: return
        if tag == 'caption': self.in_cap = False
        elif tag in ('td', 'th') and self.cell is not None and self.row is not None:
            self.row.append(re.sub(r'\s+', ' ', ''.join(self.cell)).strip()); self.cell = None
        elif tag == 'tr' and self.row is not None:
            self.rows.append(self.row); self.row = None

    def handle_data(self, data):
        if self.done or self.depth != 1: return
        if self.in_cap: self.caption += data
        elif self.cell is not None: self.cell.append(data)


def first_table(html):
    p = FirstTable(); p.feed(html)
    return re.sub(r'\s+', ' ', p.caption).strip(), p.rows


def num(s):
    s = (s or '').replace(',', '').strip()
    try:
        v = float(s)
        return v if v > 0 else None
    except ValueError:
        return None


# ── 수집 ────────────────────────────────────────────────────
def fetch_wholesale(code, kind, start, end):
    """중도매인 판매가격 일별 평균가 {날짜: 가격}, 단위 설명"""
    html = get('/customer/price/wholesale/period.do', {
        'action': 'daily', 'startday': start, 'endday': end, 'itemcategorycode': 200,
        'itemcode': code, 'kindcode': kind, 'productrankcode': '', 'countycode': '', 'convert_kg_yn': 'N'})
    cap, rows = first_table(html)
    out = {}
    for r in rows[1:]:
        if len(r) > 1 and re.fullmatch(r'\d{4}-\d\d-\d\d', r[0]):
            v = num(r[1])
            if v: out[r[0]] = v
    unit = re.sub(r'^중도매인 판매가격 채소류, ', '', cap)
    unit = re.sub(r' 기간별.*$', '', unit)
    return out, unit


def fetch_garak(code, unit, start, end):
    """가락시장 경락가격 일별(상품, 지정 상자 단위) {날짜: 가격}"""
    html = get('/customer/price/market/period.do', {
        'action': 'daily', 'startday': start.replace('-', '.'), 'endday': end.replace('-', '.'),
        'marketcode': 1, 'itemcode': code, 'productrankcode': ''})
    _, rows = first_table(html)
    out = {}
    for r in rows[1:]:
        if len(r) >= 6 and r[3].strip() == unit and r[4].strip() == '상':
            d = r[0].replace('.', '-')
            v = num(r[5])
            if v and re.fullmatch(r'\d{4}-\d\d-\d\d', d): out[d] = v
    return out


def fetch_online(code, kind, label, today):
    html = get('/customer/price/online/item.do', {
        'itemcategorycode': 200, 'itemcode': code, 'kindcode': kind, 'productrankcode': ''})
    _, rows = first_table(html)
    if not rows: return {'label': label}
    head = rows[0]
    g = lambda nm: next((r for r in rows if r and r[0] == nm), [])
    A, L, H = g('평균'), g('최저값'), g('최고값')
    mi = head.index('당월') if '당월' in head else None
    pyi = head.index('전년동월') if '전년동월' in head else None
    date = ''
    m = re.search(r'(\d+)/(\d+)', head[1] if len(head) > 1 else '')
    if m:
        mm, dd = int(m.group(1)), int(m.group(2))
        y = today.year - 1 if mm > today.month else today.year
        date = f'{y}-{mm:02d}-{dd:02d}'
    at = lambda row, i: num(row[i]) if (i is not None and len(row) > i) else None
    return {'label': label, 'date': date, 'avg': at(A, 1), 'min': at(L, 1), 'max': at(H, 1),
            'avg_month': at(A, mi), 'avg_prev_year_month': at(A, pyi),
            'malls': sum(1 for r in rows if any('온라인몰' in c for c in r))}


def load(name, default):
    p = os.path.join(DATA, name)
    if os.path.exists(p):
        with open(p, encoding='utf-8') as f: return json.load(f)
    return default


def save(name, obj):
    os.makedirs(DATA, exist_ok=True)
    p = os.path.join(DATA, name)
    with open(p + '.tmp', 'w', encoding='utf-8') as f: json.dump(obj, f, ensure_ascii=False)
    os.replace(p + '.tmp', p)


def ranges_to_fetch(series, today):
    """처음엔 과거 5년+올해 전체(연 단위), 이후엔 최근 21일만(정정분 반영) 다시 받습니다."""
    if series:
        start = (dt.date.fromisoformat(max(series)) - dt.timedelta(days=21)).isoformat()
        return [(start, today.isoformat())]
    return [(f'{y}-01-01', today.isoformat() if y == today.year else f'{y}-12-31')
            for y in range(today.year - YEARS, today.year + 1)]


def collect(today):
    cache = load('prices.json', {'wholesale': {}, 'garak': {}, 'units': {}})
    errors = []
    for n, g, code, kind in WHOLESALE:
        s = cache['wholesale'].setdefault(n, {})
        for a, b in ranges_to_fetch(s, today):
            try:
                got, unit = fetch_wholesale(code, kind, a, b)
                s.update(got)
                if unit: cache['units'][n] = unit
            except Exception as e:
                errors.append(f'{n} {a}: {e}')
        time.sleep(0.3)
    for n, g, code, unit, ul in GARAK:
        s = cache['garak'].setdefault(n, {})
        rngs = ranges_to_fetch(s, today)
        if not s:  # 가락 자료는 반년 단위로 나눠 받기(한 번에 행이 많음)
            rngs = []
            for y in range(today.year - YEARS, today.year + 1):
                rngs += [(f'{y}-01-01', f'{y}-06-30'), (f'{y}-07-01', f'{y}-12-31')]
        for a, b in rngs:
            if a > today.isoformat(): continue
            try:
                s.update(fetch_garak(code, unit, a, min(b, today.isoformat())))
            except Exception as e:
                errors.append(f'{n} {a}: {e}')
        cache['units'][n] = f'{n}, 가락시장 경락가, 상, {ul}'
    online = {}
    for n, code, kind, label in ONLINE:
        try:
            online[n] = fetch_online(code, kind, label, today)
        except Exception as e:
            errors.append(f'온라인 {n}: {e}')
            online[n] = load('online.json', {}).get(n, {'label': label})
    # 5년보다 오래된 자료는 정리
    cut = f'{today.year - YEARS - 1}-12-01'
    for grp in ('wholesale', 'garak'):
        for n in cache[grp]:
            cache[grp][n] = {d: v for d, v in sorted(cache[grp][n].items()) if d >= cut}
    return cache, online, errors


# ── 계산 ────────────────────────────────────────────────────
def d2s(d): return d.isoformat()
def s2d(s): return dt.date.fromisoformat(s)


def shift_year(s, y):
    d = s2d(s)
    try: return d2s(d.replace(year=d.year + y))
    except ValueError: return d2s(dt.date(d.year + y, 3, 1))  # 2/29 → 3/1


def back(s, n): return d2s(s2d(s) - dt.timedelta(days=n))


def near(m, s):
    for k in range(10):
        v = m.get(back(s, k))
        if v: return v
    return None


def win(m, s):
    v = [m[back(s, -k)] for k in range(-3, 4) if m.get(back(s, -k))]
    return round(sum(v) / len(v)) if v else None


def addm(y, m, k):
    t = y * 12 + (m - 1) + k
    return t // 12, t % 12 + 1


NOTE_DEFAULT = {'_설명': '품목별 다음 달 수급·기상 방향(상방/하방/중립)과 근거 한 줄. 기관 발표가 나오면 직접 고쳐 쓰세요.'}


def compute(cache, online, notes):
    all_dates = sorted({d for s in cache['wholesale'].values() for d in s})
    if not all_dates: raise SystemExit('도매가 자료가 없습니다. 인터넷 연결이나 KAMIS 접속을 확인하세요.')
    ld = all_dates[-1]
    days = all_dates[-60:]
    LY, LM = int(ld[:4]), int(ld[5:7])
    months = [f'{y}-{m:02d}' for y in range(LY - YEARS, LY + 1) for m in range(1, 13) if not (y == LY and m > LM)]
    items = [(n, g, cache['wholesale'].get(n, {})) for n, g, *_ in WHOLESALE] + \
            [(n, g, cache['garak'].get(n, {})) for n, g, *_ in GARAK]
    out = []
    for n, g, m in items:
        if not m: continue
        ild = max(m)  # 품목별 최신 거래일(가락은 도매와 다를 수 있음)
        mon = []
        for p in months:
            v = [x for d, x in m.items() if d.startswith(p)]
            mon.append(round(sum(v) / len(v)) if v else None)
        a5 = [x for x in (win(m, shift_year(ild, -y)) for y in range(1, YEARS + 1)) if x]
        cur, py = m[ild], near(m, shift_year(ild, -1))
        # 계절 전망: 이번 달 평균 × 지난 5년 (이번 달 → k개월 뒤) 가격비 중앙값, 범위=최소~최대
        idx = dict(zip(months, mon))
        base = idx.get(months[-1])
        fc = []
        for h in (1, 2, 3):
            ty, tm = addm(LY, LM, h)
            r = []
            for y in range(LY - YEARS, LY):
                gy, gm = addm(y, LM, h)
                b, t = idx.get(f'{y}-{LM:02d}'), idx.get(f'{gy}-{gm:02d}')
                if b and t: r.append(t / b)
            if base and r:
                fc.append({'month': f'{tm}월', 'point': round(base * median(r)), 'low': round(base * min(r)),
                           'high': round(base * max(r)), 'prev_year': idx.get(f'{ty - 1}-{tm:02d}'), 'years': len(r)})
        note = notes.get(n, ['중립', ''])
        o = online.get(n, {})
        out.append({
            'item': n, 'group': g, 'unit': cache['units'].get(n, ''), 'src': 'garak' if any(n == x[0] for x in GARAK) else 'wholesale',
            'date': ild, 'price': round(cur), 'prev_year': round(py) if py else None,
            'yoy': round((cur / py - 1) * 100) if py else None,
            'avg5': round(sum(a5) / len(a5)) if a5 else None,
            'week_ago': near(m, back(ild, 7)), 'month_ago': near(m, back(ild, 30)),
            'daily': [[d, m.get(d), near(m, shift_year(d, -1))] for d in days],
            'monthly': mon, 'forecast': fc, 'risk': note[0], 'note': note[1],
            'online': {k: o.get(k) for k in ('label', 'date', 'avg', 'min', 'max', 'avg_prev_year_month', 'malls')} if o.get('avg') else None,
        })
    return {'updated': dt.datetime.now(KST).strftime('%Y-%m-%d %H:%M'), 'latest': ld, 'pin': PIN,
            'months': months, 'items': out}


# ── 게시 ────────────────────────────────────────────────────
def write_site(result):
    os.makedirs(DOCS, exist_ok=True)
    with open(os.path.join(BASE, 'template.html'), encoding='utf-8') as f:
        tpl = f.read()
    blob = json.dumps(result, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    html = tpl.replace('/*__DATA__*/null', blob)
    with open(os.path.join(DOCS, 'index.html'), 'w', encoding='utf-8') as f: f.write(html)
    with open(os.path.join(DOCS, 'data.json'), 'w', encoding='utf-8') as f: json.dump(result, f, ensure_ascii=False)
    open(os.path.join(DOCS, '.nojekyll'), 'w').close()


def git(*args):
    return subprocess.run(['git', '-C', BASE, *args], capture_output=True, text=True, encoding='utf-8', errors='replace')


def push(msg):
    if not os.path.isdir(os.path.join(BASE, '.git')):
        log('GitHub 게시 건너뜀: setup.bat으로 저장소를 먼저 연결하세요.'); return
    git('add', 'docs', 'data', 'notes.json')
    if git('diff', '--cached', '--quiet').returncode == 0:  # 올릴 변경 없음
        ahead = git('rev-list', '--count', '@{u}..HEAD').stdout.strip()
        if ahead in ('', '0'):
            log('변경 없음'); return
    else:
        c = git('commit', '-m', msg)
        if c.returncode != 0:
            log('커밋 실패: ' + (c.stderr or c.stdout).strip()); return
    p = git('push', '-q', 'origin', 'HEAD')
    log('게시 완료' if p.returncode == 0 else '게시 실패: ' + (p.stderr or p.stdout).strip())


def main():
    force, no_push = '--force' in sys.argv, '--no-push' in sys.argv
    today = dt.datetime.now(KST).date()
    state = load('state.json', {})
    cache, online, errors = collect(today)
    for e in errors: log('오류', e)
    sig = {'wholesale': max((max(s) for s in cache['wholesale'].values() if s), default=''),
           'garak': {n: max(s) if s else '' for n, s in cache['garak'].items()},
           'online': {n: o.get('date', '') for n, o in online.items()}}
    save('prices.json', cache)
    save('online.json', online)
    site_ok = os.path.exists(os.path.join(DOCS, 'index.html'))
    if not force and site_ok and state.get('sig') == sig:
        log('새 시세 없음 (도매 최신', sig['wholesale'] + ')'); return
    notes_path = os.path.join(BASE, 'notes.json')
    notes = NOTE_DEFAULT
    if os.path.exists(notes_path):
        with open(notes_path, encoding='utf-8') as f: notes = json.load(f)
    result = compute(cache, online, notes)
    write_site(result)
    save('state.json', {'sig': sig, 'at': result['updated']})
    log('홈페이지 생성 완료: 도매', result['latest'], '/ 품목', len(result['items']))
    if not no_push:
        push(f"시세 갱신 {result['latest']}")


if __name__ == '__main__':
    main()
