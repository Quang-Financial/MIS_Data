# MIS_Data
Centralized market data for My Investment System.

Dữ liệu nến ngày UTC, cập nhật mỗi ngày lúc 00:15 UTC bằng GitHub Actions (cũng chạy tay được ở tab Actions).

| File | Nội dung | Ghi chú |
|---|---|---|
| `data/btcusd-bitstamp.json` | BTC/USD, từ 18/08/2011 | Lịch sử dài. Có khối lượng (BTC) |
| `data/btcusdt-okx.json` | BTC/USDT, từ khi OKX có dữ liệu ngày | Nguồn cập nhật về sau. Có khối lượng (BTC) |
| `data/fear.json` | Fear & Greed hằng ngày (Alternative.me) | Ngày thiếu để trống, không nội suy |
| `data/manifest.json` | Danh sách file, SHA-256, số ngày, ngày đầu và cuối | `schema: 2`. Các khóa schema 1 ở cấp ngoài vẫn giữ |

Mỗi nến: `t` (mili giây UTC, đầu ngày), `o`, `h`, `l`, `c`, `v`.

## Nguyên tắc dùng hai sàn
- Hai sàn được lưu thành hai file riêng, không tự nối với nhau trong kho.
- Khi nối chuỗi (Bitstamp đến một ngày chuyển, OKX từ ngày đó), phải ghi ngày chuyển vào cấu hình backtest. Khối lượng và giá hai sàn khác nhau, nên chỉ báo dùng khối lượng (MFI) bị lệch quanh ngày chuyển khoảng một chu kỳ chỉ báo.
- `btcusd-bitstamp.csv` là bản cũ, không còn cập nhật. Dùng file `.json`.

## Kiểm tra dữ liệu
Mỗi script từ chối ghi nếu có nến thiếu, trùng, nến tương lai, OHLC sai hoặc khối lượng âm. Bước OKX và Fear chạy riêng: nếu một nguồn lỗi, các nguồn còn lại vẫn cập nhật.
