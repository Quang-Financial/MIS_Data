# MIS_Data
Centralized market data for My Investment System.

Dữ liệu nến ngày UTC, cập nhật mỗi ngày lúc 00:15 UTC bằng GitHub Actions (cũng chạy tay được ở tab Actions).

| File | Nội dung | Ghi chú |
|---|---|---|
| `data/btcusd-bitstamp.json` | BTC/USD, từ 18/08/2011 | Lịch sử dài. Có khối lượng (BTC) |
| `data/btcusdt-okx.json` | BTC/USDT, từ khi OKX có dữ liệu ngày | Nguồn cập nhật về sau. Có khối lượng (BTC) |
| `data/binance/<MÃ>-1d.json` | Binance spot (BTC, ETH, BNB, SOL, LINK, AVAX, SUI) theo USDT | Nguồn chính cho altcoin và khối lượng, có khung ngày; 1h/4h thêm sau. Mỗi file ghi `gaps` (ngày thiếu) |
| `data/crosscheck.json` | Chênh lệch giá đóng và tương quan khối lượng BTC giữa 3 nguồn | Chỉ báo cáo. Ngưỡng cảnh báo lệch giá 0,5% |
| `data/fear.json` | Fear & Greed hằng ngày (Alternative.me) | Ngày thiếu để trống, không nội suy |
| `data/manifest.json` | Danh sách file, SHA-256, số ngày, ngày đầu và cuối | `schema: 2`. Các khóa schema 1 ở cấp ngoài vẫn giữ |

Mỗi nến: `t` (mili giây UTC, đầu ngày), `o`, `h`, `l`, `c`, `v`.

## Chọn nguồn
- Lịch sử BTC dài: Bitstamp (từ 2011, sàn có giấy phép).
- Altcoin, khối lượng, khung ngắn: Binance spot (thanh khoản lớn nhất, kho file công khai, mỗi file có SHA-256 đối chiếu).
- OKX: nguồn đối chiếu và nguồn cập nhật về sau cho BTC. OKB chưa có nguồn trong kho này (chỉ OKX niêm yết).
- Khối lượng của một sàn chỉ là chỉ số gần đúng. Nên chạy backtest trên từng nguồn và xem kết quả có phụ thuộc nguồn không; `crosscheck.json` cho biết hai nguồn lệch giá và lệch khối lượng đến đâu.

## Nguyên tắc dùng nhiều sàn
- Hai sàn được lưu thành hai file riêng, không tự nối với nhau trong kho.
- Khi nối chuỗi (Bitstamp đến một ngày chuyển, OKX từ ngày đó), phải ghi ngày chuyển vào cấu hình backtest. Khối lượng và giá hai sàn khác nhau, nên chỉ báo dùng khối lượng (MFI) bị lệch quanh ngày chuyển khoảng một chu kỳ chỉ báo.
- `btcusd-bitstamp.csv` là bản cũ, không còn cập nhật. Dùng file `.json`.

## Kiểm tra dữ liệu
Mỗi script từ chối ghi nếu có nến trùng, nến tương lai, OHLC sai hoặc khối lượng âm; Bitstamp và OKX còn từ chối nến thiếu, riêng Binance ghi ngày thiếu vào `gaps` thay vì điền. Các bước Binance, OKX, Fear và đối chiếu chạy riêng: nếu một nguồn lỗi, các nguồn còn lại vẫn cập nhật.
