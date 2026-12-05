"""Tiện ích dùng chung cho các script cập nhật dữ liệu MIS_Data."""
import hashlib, json, math, pathlib, time, urllib.request

D = 86400000  # một ngày, mili giây
ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'


def fetch_json(url, retries=4, pause=2.0):
    """Gọi API công khai, thử lại khi lỗi mạng hoặc bị giới hạn tốc độ."""
    last = None
    for k in range(retries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'MIS_Data-updater/2'})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(pause * (k + 1))
    raise RuntimeError(f'Không gọi được {url}: {last}')


def today_ms():
    return int(time.time() * 1000) // D * D


def validate_bars(bars, today, need_volume=True, allow_gaps=False):
    """Nến ngày UTC liên tục, không trùng, không tương lai, OHLC hợp lệ."""
    if not bars:
        raise ValueError('Không có nến')
    for i, b in enumerate(bars):
        t, o, h, l, c = (b[k] for k in ('t', 'o', 'h', 'l', 'c'))
        vals = [t, o, h, l, c] + ([b['v']] if need_volume else [])
        if not all(isinstance(x, (int, float)) and math.isfinite(x) for x in vals):
            raise ValueError(f'Giá trị không hợp lệ tại {t}')
        if t % D or t >= today:
            raise ValueError(f'Mốc thời gian không hợp lệ tại {t}')
        if l <= 0 or h < max(o, c) or l > min(o, c):
            raise ValueError(f'OHLC không hợp lệ tại {t}')
        if need_volume and b['v'] < 0:
            raise ValueError(f'Khối lượng âm tại {t}')
        if i:
            step = t - bars[i - 1]['t']
            if step <= 0 or (step != D and not allow_gaps):
                raise ValueError(f'Thiếu hoặc trùng nến sau {bars[i - 1]["t"]}')


def write_json(path, obj):
    raw = json.dumps(obj, separators=(',', ':'), allow_nan=False).encode()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    return hashlib.sha256(raw).hexdigest()


def read_manifest():
    p = DATA / 'manifest.json'
    return json.loads(p.read_text()) if p.exists() else {}


def update_manifest(key, entry, legacy=None):
    """Ghi vào manifest.files[key]; giữ nguyên các khóa cũ (schema 1) để không phá bên đọc cũ."""
    m = read_manifest()
    m['schema'] = 2
    m.setdefault('files', {})[key] = entry
    if legacy:
        m.update(legacy)
    (DATA / 'manifest.json').write_text(json.dumps(m, separators=(',', ':')) + '\n')


def fetch_bytes(url, retries=4, pause=2.0):
    """Tải file nhị phân. Trả None nếu 404 (file chưa tồn tại), lỗi khác thì thử lại rồi báo lỗi."""
    import urllib.error
    last = None
    for k in range(retries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'MIS_Data-updater/2'})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            last = e
        except Exception as e:  # noqa: BLE001
            last = e
        time.sleep(pause * (k + 1))
    raise RuntimeError(f'Không tải được {url}: {last}')


def find_gaps(bars):
    """Danh sách mốc thời gian của các ngày bị thiếu giữa hai nến liền kề (không điền, không nội suy)."""
    gaps = []
    for a, b in zip(bars, bars[1:]):
        t = a['t'] + D
        while t < b['t']:
            gaps.append(t)
            t += D
    return gaps
