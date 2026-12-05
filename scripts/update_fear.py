"""Fear & Greed hằng ngày từ Alternative.me. Không nội suy, không điền ngày thiếu."""
import datetime as dt, json, sys
from common import DATA, fetch_json, write_json, update_manifest

SRC = 'Alternative.me Fear & Greed'
P = DATA / 'fear.json'


def main():
    j = fetch_json('https://api.alternative.me/fng/?limit=0&format=json')
    rows = j.get('data') or []
    if not rows:
        raise ValueError('Alternative.me không trả dữ liệu')
    old = json.loads(P.read_text())['values'] if P.exists() else {}
    vals = dict(old)
    for r in rows:
        v = int(r['value'])
        if not 0 <= v <= 100:
            raise ValueError(f'Giá trị Fear ngoài 0..100: {v}')
        d = dt.datetime.fromtimestamp(int(r['timestamp']), dt.timezone.utc).date().isoformat()
        vals.setdefault(d, v)  # giữ giá trị đã lưu cho ngày đã có
    keys = sorted(vals)
    sha = write_json(P, dict(source=SRC, note='Mỗi ngày UTC một giá trị; ngày thiếu để trống',
                             values={k: vals[k] for k in keys}))
    update_manifest('fear', dict(source=SRC, path='data/fear.json', sha256=sha,
                                 days=len(keys), first=keys[0], last=keys[-1]))
    print('OK', SRC, len(keys), 'ngày', keys[0], '→', keys[-1])


if __name__ == '__main__':
    sys.exit(main())
