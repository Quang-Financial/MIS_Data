"""BTC/USD ngày từ Bitstamp (lịch sử từ 2011), có khối lượng (BTC).

Lần chạy đầu sau khi nâng cấp: file cũ chưa có khối lượng, nên tải lại toàn bộ,
so khớp giá với bản cũ rồi mới ghi. Các lần sau chỉ thêm nến mới.
"""
import json, sys
from common import D, DATA, fetch_json, today_ms, validate_bars, write_json, update_manifest

START = 1313625600000  # 2011-08-18 UTC
SRC = 'Bitstamp BTC/USD'
P = DATA / 'btcusd-bitstamp.json'


def fetch_range(start, today):
    out = []
    while start < today:
        end = min(start + 999 * D, today - D)
        url = (f'https://www.bitstamp.net/api/v2/ohlc/btcusd/?step=86400&limit=1000'
               f'&start={start // 1000}&end={end // 1000}&exclude_current_candle=true')
        rows = fetch_json(url)['data']['ohlc']
        batch = sorted(
            [dict(t=int(x['timestamp']) * 1000, o=float(x['open']), h=float(x['high']),
                  l=float(x['low']), c=float(x['close']), v=float(x['volume']))
             for x in rows if start <= int(x['timestamp']) * 1000 <= end],
            key=lambda x: x['t'])
        if len(batch) != (end - start) // D + 1:
            raise ValueError(f'Bitstamp trả thiếu nến trong {start}..{end}')
        out.extend(batch)
        start = end + D
    return out


def main():
    today = today_ms()
    old = json.loads(P.read_text()) if P.exists() else None
    if old and old.get('source') != SRC:
        raise ValueError('Sai nguồn')
    if old and old['bars'] and 'v' in old['bars'][0]:
        bars = old['bars']
        validate_bars(bars, today)
        bars = bars + fetch_range(bars[-1]['t'] + D, today)
    else:
        bars = fetch_range(START, today)
        if old:  # so khớp với bản chưa có khối lượng trước khi thay
            prev = {b['t']: b for b in old['bars']}
            new = {b['t']: b for b in bars}
            diff = [t for t, b in prev.items()
                    if t not in new or abs(new[t]['c'] / b['c'] - 1) > 0.005]
            print(f'So khớp giá đóng: {len(prev)} nến cũ, {len(diff)} nến lệch quá 0,5%')
            if len(diff) > 20:
                raise ValueError('Bản tải lại khác bản cũ quá nhiều, dừng để kiểm tra')
    validate_bars(bars, today)
    if bars[0]['t'] != START or bars[-1]['t'] != today - D:
        raise ValueError('Thiếu nến đầu hoặc nến mới nhất')
    sha = write_json(P, dict(source=SRC, fields='t,o,h,l,c,v(BTC)', bars=bars))
    entry = dict(source=SRC, path='data/btcusd-bitstamp.json', sha256=sha, days=len(bars),
                 first=bars[0]['t'], last=bars[-1]['t'], volume='BTC')
    update_manifest('btcusd-bitstamp', entry,
                    legacy=dict(source=SRC, path=entry['path'], sha256=sha, days=len(bars),
                                first=entry['first'], last=entry['last']))
    print('OK', SRC, len(bars), 'nến')


if __name__ == '__main__':
    sys.exit(main())
