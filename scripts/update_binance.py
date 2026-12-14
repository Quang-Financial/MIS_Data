"""Nến ngày spot từ Binance (kho file công khai data.binance.vision), có khối lượng (đồng cơ sở).

- Tháng đã đóng: file tháng; nếu file tháng chưa đăng thì dùng file ngày.
- Mỗi file zip được đối chiếu SHA-256 với file .CHECKSUM đi kèm.
- Ngày thiếu được ghi vào `gaps`, không điền và không nội suy.
- Mỗi mã chạy riêng: một mã lỗi không chặn các mã khác.
"""
import csv, datetime as dt, hashlib, io, json, sys, time, zipfile
from common import D, DATA, fetch_bytes, find_gaps, today_ms, validate_bars, write_json, update_manifest

BASE = 'https://data.binance.vision/data/spot'
SYMBOLS = ['BTCUSDT', 'ETHUSDT', 'BNBUSDT', 'SOLUSDT', 'LINKUSDT', 'AVAXUSDT', 'SUIUSDT']
FIRST_MONTH = (2017, 8)  # Binance mở cửa 07/2017; mã mới hơn tự bỏ qua các tháng chưa có file
OUT = DATA / 'binance'


def get_zip(url):
    z = fetch_bytes(url)
    if z is None:
        return None
    chk = fetch_bytes(url + '.CHECKSUM')
    if chk is None:
        raise ValueError(f'Thiếu file CHECKSUM cho {url}')
    want = chk.decode().split()[0].lower()
    if hashlib.sha256(z).hexdigest() != want:
        raise ValueError(f'Sai SHA-256: {url}')
    return z


def parse_zip(z):
    out = []
    with zipfile.ZipFile(io.BytesIO(z)) as f:
        for name in f.namelist():
            for row in csv.reader(io.TextIOWrapper(f.open(name), encoding='utf-8')):
                if not row or not row[0].strip().isdigit():
                    continue  # dòng tiêu đề
                t = int(row[0])
                if t > 10 ** 14:  # từ 01/2025 thời gian tính bằng micro giây
                    t //= 1000
                out.append(dict(t=t, o=float(row[1]), h=float(row[2]), l=float(row[3]),
                                c=float(row[4]), v=float(row[5])))
    return out


def month_iter(y, m, until):
    while dt.datetime(y, m, 1, tzinfo=dt.timezone.utc).timestamp() * 1000 < until:
        yield y, m
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def fetch_days(sym, start, today, bars):
    d = start
    while d < today:
        s = dt.datetime.fromtimestamp(d / 1000, dt.timezone.utc).strftime('%Y-%m-%d')
        z = get_zip(f'{BASE}/daily/klines/{sym}/1d/{sym}-1d-{s}.zip')
        if z:
            bars.extend(x for x in parse_zip(z) if x['t'] == d)
        d += D
        time.sleep(0.05)


def build(sym, old, today):
    bars = list(old)
    if bars and today - bars[-1]['t'] <= 40 * D:
        fetch_days(sym, bars[-1]['t'] + D, today, bars)
        return bars
    bars = []
    cur = dt.datetime.fromtimestamp(today / 1000, dt.timezone.utc)
    for y, m in month_iter(*FIRST_MONTH, today):
        start = int(dt.datetime(y, m, 1, tzinfo=dt.timezone.utc).timestamp() * 1000)
        nxt = (y + 1, 1) if m == 12 else (y, m + 1)
        end = int(dt.datetime(*nxt, 1, tzinfo=dt.timezone.utc).timestamp() * 1000)
        z = None if (y, m) == (cur.year, cur.month) else get_zip(f'{BASE}/monthly/klines/{sym}/1d/{sym}-1d-{y}-{m:02d}.zip')
        if z:
            bars.extend(parse_zip(z))
        else:
            recent = (cur.year * 12 + cur.month) - (y * 12 + m) <= 1  # tháng này và tháng trước: file tháng có thể chưa đăng
            if bars or recent:
                fetch_days(sym, start, min(end, today), bars)
            # nếu chưa có nến nào và tháng đã cũ: mã chưa niêm yết, bỏ qua
        time.sleep(0.05)
    return bars


def run_symbol(sym, today):
    p = OUT / f'{sym}-1d.json'
    old = json.loads(p.read_text())['bars'] if p.exists() else []
    bars = build(sym, old, today)
    merged = {b['t']: b for b in old}
    for b in bars:
        merged.setdefault(b['t'], b)
    bars = [merged[t] for t in sorted(merged)]
    validate_bars(bars, today, allow_gaps=True)
    if bars[-1]['t'] != today - D:
        raise ValueError('Thiếu nến đóng mới nhất')
    gaps = find_gaps(bars)
    sha = write_json(p, dict(source=f'Binance spot {sym}', fields='t,o,h,l,c,v(đồng cơ sở)', gaps=gaps, bars=bars))
    update_manifest(f'binance-{sym}', dict(source=f'Binance spot {sym}', path=f'data/binance/{sym}-1d.json',
                                          sha256=sha, days=len(bars), first=bars[0]['t'], last=bars[-1]['t'],
                                          gaps=len(gaps), volume='đồng cơ sở'))
    print('OK', sym, len(bars), 'nến,', len(gaps), 'ngày thiếu')


def main():
    today = today_ms()
    bad = []
    for sym in SYMBOLS:
        try:
            run_symbol(sym, today)
        except Exception as e:  # noqa: BLE001
            print('LỖI', sym, e)
            bad.append(sym)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
