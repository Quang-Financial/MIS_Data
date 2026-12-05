"""Đối chiếu BTC giữa các nguồn: lệch giá đóng và độ tương quan khối lượng. Chỉ báo cáo, không sửa dữ liệu."""
import json, math, sys
from common import D, DATA, write_json

SRC = {'bitstamp': 'btcusd-bitstamp.json', 'okx': 'btcusdt-okx.json', 'binance': 'binance/BTCUSDT-1d.json'}
WARN = 0.005  # lệch giá đóng quá 0,5% thì ghi cảnh báo


def load(f):
    p = DATA / f
    return {b['t']: b for b in json.loads(p.read_text())['bars']} if p.exists() else None


def corr(a, b):
    n = len(a)
    if n < 30:
        return None
    ma, mb = sum(a) / n, sum(b) / n
    sa = math.sqrt(sum((x - ma) ** 2 for x in a)); sb = math.sqrt(sum((x - mb) ** 2 for x in b))
    return None if sa == 0 or sb == 0 else sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (sa * sb)


def compare(x, y):
    days = sorted(set(x) & set(y))
    if not days:
        return None
    diffs = [(t, abs(x[t]['c'] / y[t]['c'] - 1)) for t in days]
    ds = sorted(d for _, d in diffs)
    lv = [(math.log(x[t]['v']), math.log(y[t]['v'])) for t in days if x[t].get('v', 0) > 0 and y[t].get('v', 0) > 0]
    # tương quan của thay đổi khối lượng theo ngày (tránh bị xu hướng dài hạn làm cao giả)
    dv = [(a2 - a1, b2 - b1) for (a1, b1), (a2, b2) in zip(lv, lv[1:])]
    c = corr([p for p, _ in dv], [q for _, q in dv])
    return dict(common_days=len(days), median_close_diff=ds[len(ds) // 2], p99_close_diff=ds[int(len(ds) * 0.99)],
                max_close_diff=ds[-1], days_over_threshold=sum(d > WARN for d in ds),
                recent_over_threshold=[t for t, d in diffs[-30:] if d > WARN],
                volume_change_correlation=None if c is None else round(c, 3))


def main():
    s = {k: load(f) for k, f in SRC.items()}
    out = dict(note=f'Chênh lệch giá đóng BTC giữa các nguồn; ngưỡng cảnh báo {WARN:.1%}. Khối lượng: tương quan của thay đổi theo ngày.', pairs={})
    names = [k for k in s if s[k]]
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            r = compare(s[a], s[b])
            if r:
                out['pairs'][f'{a}~{b}'] = r
                print(a, b, r['common_days'], 'ngày chung · lệch trung vị', f"{r['median_close_diff']:.3%}", '· lệch lớn nhất', f"{r['max_close_diff']:.2%}", '· tương quan KL', r['volume_change_correlation'])
    write_json(DATA / 'crosscheck.json', out)
    return 0


if __name__ == '__main__':
    sys.exit(main())
