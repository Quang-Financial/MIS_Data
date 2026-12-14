"""BTC/USDT ngày từ OKX (nến UTC, đã đóng), có khối lượng (BTC). Chỉ lấy nến confirm=1."""
import json, sys, time
from common import D, DATA, fetch_json, today_ms, validate_bars, write_json, update_manifest

SRC = 'OKX BTC/USDT'
P = DATA / 'btcusdt-okx.json'
URL = 'https://www.okx.com/api/v5/market/history-candles?instId=BTC-USDT&bar=1Dutc&limit=100'


def parse(rows):
    out = []
    for r in rows:
        if r[8] != '1':  # nến chưa đóng
            continue
        out.append(dict(t=int(r[0]), o=float(r[1]), h=float(r[2]), l=float(r[3]),
                        c=float(r[4]), v=float(r[5])))
    return out


def fetch_back(stop_after):
    """Đi ngược từ nến mới nhất tới khi gặp nến đã có (hoặc hết dữ liệu)."""
    got, after = [], None
    while True:
        j = fetch_json(URL + (f'&after={after}' if after else ''))
        if j.get('code') != '0':
            raise ValueError(f'OKX báo lỗi: {j.get("code")} {j.get("msg")}')
        rows = j['data']
        if not rows:
            break
        got.extend(parse(rows))
        after = rows[-1][0]  # nến cũ nhất của trang này
        if stop_after is not None and int(after) <= stop_after:
            break
        time.sleep(0.15)  # giữ dưới giới hạn tốc độ của OKX
    return got


def main():
    today = today_ms()
    old = json.loads(P.read_text())['bars'] if P.exists() else []
    stop = old[-1]['t'] if old else None
    new = fetch_back(stop)
    merged = {b['t']: b for b in old}
    for b in new:
        if b['t'] < today:
            merged.setdefault(b['t'], b)  # không ghi đè nến đã lưu
    bars = [merged[t] for t in sorted(merged)]
    validate_bars(bars, today)
    if bars[-1]['t'] != today - D:
        raise ValueError('Thiếu nến đóng mới nhất của OKX')
    sha = write_json(P, dict(source=SRC, fields='t,o,h,l,c,v(BTC)', bars=bars))
    update_manifest('btcusdt-okx', dict(source=SRC, path='data/btcusdt-okx.json', sha256=sha,
                                        days=len(bars), first=bars[0]['t'], last=bars[-1]['t'],
                                        volume='BTC'))
    print('OK', SRC, len(bars), 'nến')


if __name__ == '__main__':
    sys.exit(main())
