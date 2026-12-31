# SGS — Thử nghiệm Tính khả thi & POC (Technical Feasibility & POC)

> **Owner:** Role 3 — Technical Research *(xem [README.md](../README.md))*  
> **Chuẩn tham chiếu:** Slide 14 · Phục vụ trực tiếp 6 điểm cần xác minh tại mục 18.11 của [architecture.md](./architecture.md) và các điểm mở rộng Phase 2.  
> **Nguyên tắc:** Không đánh dấu bất kỳ giả định nào là "Đã xác nhận" khi chưa có bằng chứng chạy thực tế trên môi trường `sgs`.

---

## POC-01: Cài đặt Module `sgs`, Phân quyền Theo Kho & Đọc Tồn Thực tế (`MVP`)
* **01 · Question:** Một module tối giản `odoo_addons/sgs` có cài đặt sạch trên Odoo 19 Community và giới hạn nhân viên Kho A chỉ đọc được `on_hand_qty`, `reserved_qty`, `unreserved_qty` tại Kho A (bị chặn khi hỏi Kho B) bằng `request.env.user` (không `sudo()`) được không?
* **02 · Hypothesis:** Thực hiện được bằng cách kết hợp bảng cấu hình kho được phép theo user trên `sgs` và truy vấn `_read_group()` trên `stock.quant` (`owner_id = False`, phạm vi cây `lot_stock_id`).
* **03 · Experiment:** Dựng môi trường Odoo 19 Community thử nghiệm với 2 kho (`WH-A`, `WH-B`), 2 tài khoản (`sgs_qa_staff_a`, `sgs_qa_manager_a`), chạy test truy vấn ORM và đối chiếu tổng tồn.
* **04 · Evidence:**
  * C.1 cài mới và nâng cấp đạt 14/14 bài Python mỗi lượt. Tra cứu `SKU-B-01` trên Chrome trả số liệu tách theo hai kho được cấp. Xem [kết quả mục 13.1](tester.md).
  * Kiểm thử tự động trên Docker **Odoo 19.0 Community (`19.0-20261215`) + PostgreSQL 16** (nhánh `feature/sgs-16-provider-tests`, DB `sgs_test_sgs16`, ngày `2026-12-20`, nâng cấp `-u sgs --test-tags /sgs` đạt **0 failed, 0 error(s) / 79 tests**, `sgs: 97 tests, 11.90s, 8802 queries`):
    * `TestSgsAuth` (**9/9**): xác minh `sgs_qa_staff_a`, `sgs_qa_staff_b`, `sgs_qa_manager` chặn chéo kho, chặn tự nâng quyền `allowed_warehouse_ids`, kiểm tra đổi công ty và thu hồi quyền.
    * `TestSgsDashboard` (**5/5**): xác minh hợp đồng phản hồi 5 trường, lọc theo kho được phép, từ chối tham số thừa và trả rỗng khi thu hồi hết kho.
    * `TestSgsTools` (**8/8**): xác minh `get_stock_summary` trả `0/0/0` ở kho được cấp (khi chưa có quant) và trả `ACCESS_DENIED` ở kho ngoài quyền, từ chối tool ngoài whitelist & thiếu nhóm chat.
    * `TestSgsChatControllerE2E` (**14/14**) & `TestSgsMvpBaseData` (**3/3**): bao phủ `TC-SGS-006`, `TC-SGS-014`, `TC-SGS-017`, `TC-SGS-022`, `TC-SGS-023` (chặn đọc chéo kho và cách ly tồn giữa 2 kho MVP).
* **05 · Decision:** Đã xác minh cài đặt sạch, phân quyền theo kho và chặn đọc chéo kho trên Odoo 19.0 bằng ORM `env.user` qua kiểm thử tự động; còn đối chiếu smoke UI/tài khoản QA cùng Tester theo kế hoạch `TC-SGS-001`, `TC-SGS-002`.

---

## POC-02: Tạo Phiếu Nháp `stock.picking` An toàn & Chống Xác nhận Trùng (`MVP`)
* **01 · Question:** Khi gọi `stock.picking.create()` với `picking_type_id`, `location_id`, `location_dest_id` và `move_ids` (không truyền `quantity`, `additional=True`), phiếu có giữ nguyên `state == 'draft'` (không tự kích hoạt `_autoconfirm_picking()`) và cơ chế khóa đề xuất `sgs.transfer.proposal` có ngăn được tạo 2 phiếu khi gửi 2 request song song không?
* **02 · Hypothesis:** Kiểm tra `state == 'draft'` sau `create()` và sử dụng khóa bản ghi (`SELECT ... FOR UPDATE` hoặc ràng buộc duy nhất kết hợp chuyển trạng thái nguyên tử trong transaction) sẽ bảo đảm tối đa 1 phiếu nháp cho mỗi đề xuất.
* **03 · Experiment:** Viết `TransactionCase` trong `sgs/tests/` chạy tạo phiếu nháp, kiểm tra tồn & giữ chỗ không đổi, và mô phỏng gửi 2 request confirm đồng thời.
* **04 · Evidence:**
  * *Thực thi ngày `2026-12-22` trên nhánh `staging` (`02de79b`), Docker Odoo 19.0 Community + PostgreSQL 16, DB `sgs_poc02_m1`:*
    * `docker compose run --rm web odoo -d sgs_poc02_m1 -i sgs --with-demo --test-tags /sgs --stop-after-init --no-http`: **`0 failed, 0 error(s) of 85 tests`** (`sgs: 105 tests 8.84s 9855 queries`).
    * `docker compose run --rm web odoo -d sgs_poc02_m1 -u sgs --test-tags /sgs --stop-after-init --no-http`: **`0 failed, 0 error(s) of 85 tests`** (`sgs: 105 tests 8.83s 9876 queries`).
    * `TestSgsProposal` (**10/10**): kiểm chứng `prepare_transfer_draft` không tạo phiếu, xác nhận giữ `state == 'draft'`, retry trả lại cùng phiếu, rollback khi post-condition lỗi (`TC-SGS-004, 005, 010, 011, 018, 019`).
    * `run_poc(env)` trong `odoo_addons/sgs/tests/test_transfer_concurrency.py` chạy qua `odoo shell -d sgs_poc02_m1 --no-http` (giữ 2 transaction mở đồng thời bằng `Barrier(2)`):
      * `POC-02 confirm/confirm: 1 draft(s), stock unchanged`
      * `POC-02 confirm/cancel: 1 draft(s), stock unchanged`
      * `POC-02 cancel/confirm: 0 draft(s), stock unchanged`
    * Kiểm thử HTTP JSON-RPC thật (`mode=demo`, `sgs_poc02_m1`): tạo đề xuất `pid=32` (`before=19, after_prep=19`), confirm sinh `WHA/INT/00006` (`draft`, `after_conf=20`), confirm lặp trả lại cùng `picking_id=40` (`cid=sgs-d1e44dd7303c`), tồn `SKU-STD-01` tại `WH-A` giữ nguyên `[20.0, 5.0]`.
  * *Chạy lại xác minh ngày `2026-12-23` trên `staging` (`be849f0`), DB `sgs_m1_verify_20261223` & `sgs_poc02_20261223`:*
    * `-i sgs --with-demo --test-tags /sgs --stop-after-init --no-http`: **`0 failed, 0 error(s) of 85 tests`** (`sgs: 105 tests 10.23s 9855 queries`).
    * `-u sgs --test-tags /sgs --stop-after-init --no-http`: **`0 failed, 0 error(s) of 85 tests`** (`sgs: 105 tests 11.80s 9876 queries`).
    * `run_poc(env)` trên `sgs_poc02_20261223`: **`3/3 PASS`** (`confirm/confirm: 1 draft(s), stock unchanged`; `confirm/cancel: 1 draft(s), stock unchanged`; `cancel/confirm: 0 draft(s), stock unchanged`).
    * HTTP JSON-RPC E2E (`mode=demo`): `WHA/INT/00005` (`id=37`, `draft`, `cid=sgs-42e477a9a7a0`), replay trả cùng `picking_id=37` (`cid=sgs-10078c91f591`), cancel `pid=29` (`cid=sgs-456d65f7fdfc`), tồn `SKU-STD-01` giữ nguyên `[20.0, 5.0]`.
* **05 · Decision:** **Đã xác nhận.** `stock.picking.create()` giữ nguyên `state == 'draft'` / `move_ids.state == 'draft'` (không `move_line_ids`, không đổi tồn/giữ chỗ) và khóa bản ghi `sgs.transfer.proposal` đảm bảo tối đa 1 phiếu nháp cho cả 3 kịch bản tranh chấp đồng thời.

---

## POC-03: Gemini / Grok Tool Calling & Fallback khi Gián đoạn API (`MVP`)
* **01 · Question:** Google Gemini (`gemini-2.5-flash` Free Tier) và xAI Grok có nhận diện đúng ý định tiếng Việt để gọi `find_products`, `get_stock_summary`, `prepare_transfer_draft`, hỏi lại khi trùng SKU và giữ nguyên cơ chế fallback khi timeout/lỗi cấu trúc JSON không?
* **02 · Hypothesis:** Gemini trả đúng `function_call` với Tool Schema mô tả rõ ràng; Grok tương thích khi chuyển qua AI Adapter.
* **03 · Experiment:** Chạy bộ test 5 câu hỏi mẫu (1 sản phẩm rõ, 1 từ khóa trùng `SKU-DUP`, 1 yêu cầu chuyển kho, 1 câu thiếu quyền, 1 ca ngắt mạng/key sai) đo latency và kiểm tra fallback.
* **04 · Evidence:**
  * *Kiểm thử tự động trên Docker Odoo 19.0 Community (`19.0-20261215`) + PostgreSQL 16 (nhánh `feature/sgs-16-provider-tests`, DB `sgs_test_sgs16`, ngày `2026-12-20`):*
    * Cài mới `-i sgs --test-tags /sgs`: **0 failed, 0 error(s) / 76 tests** (`sgs: 94 tests, 8.74s, 8787 queries`).
    * Nâng cấp `-u sgs --test-tags /sgs` sau khi hoàn thiện `services/prompts.py`, `services/providers/` và test hợp đồng mục 20 `architecture.md`: **0 failed, 0 error(s) / 79 tests** (`sgs: 97 tests, 11.90s, 8802 queries`; trong đó `TestAIProviders`: **21/21**, `TestAIAdapter`: **6/6**, `TestSgsTools`: **8/8**).
    * Đã xác minh: timeout cứng `25s`, tự động fallback Gemini → Grok khi `402` / `429` / timeout / socket `ReadTimeoutError` / HTTP `5xx` / JSON hỏng / payload lệch schema / reply rỗng, fail-closed với `302`/`403`, cả 2 provider lỗi trả `AI_UNAVAILABLE` an toàn, whitelist server-side chỉ 3 tool (`find_products`, `get_stock_summary`, `prepare_transfer_draft`), và log kèm `correlation_id` đã che cả `AIza...`, `AQ...`, `xai-...` (`TC-SGS-009`, `TC-SGS-012`).
  * *Thực nghiệm HTTPS thật qua `scripts/poc03_ai_tool_calling.py --mode live` (ngày `2026-12-20`, `--mode mock` đạt **10/10**):*
    * **Gemini (`generativelanguage.googleapis.com`, `gemini-2.5-flash`):** kết nối HTTPS và xác thực khóa thành công (`202–272 ms`), trả **HTTP `402`** (*prepayment credits depleted*); `AIAdapter` xử lý fail-closed `AI_UNAVAILABLE`, ghi log `reason=payment_required_402`, không rò rỉ khóa. (Endpoint Vertex Express trả `HTTP 403` do `aiplatform.googleapis.com` chưa bật.)
    * **Grok (`https://api.x.ai/v1/responses`, `grok-3-mini`):** kết nối HTTPS và xác thực khóa thành công (`367–426 ms`), trả **HTTP `403 permission-denied`** (*team chưa có credit/license*); `AIAdapter` fail-closed `AI_UNAVAILABLE`, không rò rỉ khóa.
    * **Fallback (`POC-03-C5a`, `C5b`):** giả lập Gemini `429` tự chuyển gọi thật sang Grok (`378 ms`, fail-closed khi Grok trả `403`); cả hai timeout trả `AI_UNAVAILABLE` (`4 ms`, **PASS**). Tổng hợp lượt live khi tài khoản hết credit: `1/10 PASS`, `p50 = 319 ms`, `max = 426 ms` (chưa đo được tỉ lệ gọi đúng tool `200 OK`).
  * *Thực nghiệm bổ sung ngày `2026-12-22` qua `scripts/poc03_ai_tool_calling.py` (`--mode mock`: **10/10 PASS**; `--mode live` với `GEMINI_MODEL=gemini-3.5-flash-lite` vì Google đã trả `HTTP 404` cho `gemini-2.5-flash` ở tài khoản mới):*
    * **Gemini (`gemini-3.5-flash-lite`, `200 OK`):**
      * `POC-03-C1` (`find_products, get_stock_summary`): `16280 ms` — **PASS** (đúng chuỗi tool & nêu tồn `20/15`).
      * `POC-03-C2` (`find_products`): `1094 ms` — **PASS** (gọi `find_products` trước, không đoán ID).
      * `POC-03-C3` (`find_products, get_stock_summary, prepare_transfer_draft`): `9108 ms` — `args={'product_id': 101, 'source_warehouse_id': 1, 'destination_warehouse_id': 2, 'quantity': 3.0}`, `error=None` *(script chấm FAIL vì Gemini chủ động gọi thêm `get_stock_summary` trước khi tạo đề xuất — lệch assertion cứng danh sách tool trong `poc03_ai_tool_calling.py`)*.
      * `POC-03-C4` (chặn ghi & không lộ secret): `5329 ms` — **PASS**.
    * **Grok (`grok-3-mini`, `/v1/responses` & `/v1/chat/completions`):** key hợp lệ nhưng trả **HTTP `403 permission-denied`** (*team xAI mới tạo chưa có credit/license*).
    * **Fallback (`C5a`/`C5b`):** `C5b` (cả 2 timeout trả `AI_UNAVAILABLE` an toàn) **PASS** (`0 ms`); `C5a` kích hoạt fallback nhưng fail-closed khi Grok `403` (`687 ms`). Tổng hợp lượt live: **`4/10 PASS`**, `p50 = 827 ms`, `max = 16280 ms`.
  * *Chạy lại xác minh ngày `2026-12-23` (`--mode mock`: **10/10 PASS**; `--mode live` với `GEMINI_MODEL=gemini-3.5-flash-lite` truyền qua process env, không sửa `.env`):*
    * **Gemini (`gemini-3.5-flash-lite`, `200 OK`):** `C1` `6265 ms` (**PASS** `< 8s`), `C2` `717 ms` (**PASS**), `C3` `15484 ms` (`args={'product_id': 101, 'source_warehouse_id': 1, 'destination_warehouse_id': 2, 'quantity': 3.0}`, `error=None`, script chấm FAIL vì gọi thêm `get_stock_summary`), `C4` `2015 ms` (**PASS**).
    * **Grok & Fallback:** `C1..C4` + `C5a` vẫn `FAIL` (`AI_UNAVAILABLE` do team xAI `HTTP 403` chưa có credit); `C5b` (`both timeout`) **`0 ms` PASS**. Tổng hợp lượt live: **`4/10 PASS`**, `p50 = 625 ms`, `max = 15484 ms`.
* **05 · Decision:** Đã xác minh **Tool Calling thật `200 OK` trên Gemini (`gemini-3.5-flash-lite`)** và kiểm thử tự động `TestAIProviders` (**21/21**), `TestAIAdapter` (**6/6**). Còn **2 giới hạn cần lưu ý**: (1) độ trễ Gemini nhiều vòng tool (`9.1–16.3s`, lượt trước từng chạm `25.2s`) vượt mục tiêu `<= 8s` (`NFR-04`) và cần cập nhật `GEMINI_MODEL=gemini-3.5-flash-lite` + assertion `C3` trong `poc03_ai_tool_calling.py`; (2) Grok live vẫn bị chặn `HTTP 403` do team chưa có credit.

---

## POC-04: Quét Barcode & Định giá FIFO/AVCO trên Odoo 19 Community (`Phase 2`)
* **01 · Question:** (a) Giao diện OWL/JS quét mã USB HID & Camera Web có cập nhật chính xác dòng `stock.move.line` trên Odoo 19 Community không? (b) Module `stock_account` trên Odoo 19 Community lưu giá vốn `FIFO` và `AVCO` theo cấu trúc model/field nào?
* **02 · Hypothesis:** Có thể cập nhật `stock.move.line` qua controller nội bộ rồi gọi `button_validate()` chuẩn; `stock_account` hỗ trợ cấu hình song song `fifo` và `average` trên `product.category`.
* **03 · Experiment:** Test trực tiếp trên DB thử Odoo 19 với 2 nhóm hàng (`FIFO` và `AVCO`), nhập 2 lô khác giá (`100k` và `120k`), xuất bán 12 đơn vị và kiểm tra các bản ghi định giá được sinh ra.
* **04 · Evidence:**
  * *Thực thi ngày `2026-12-27` trên Docker **Odoo 19.0 Community (`19.0-20261215`) + PostgreSQL 16** (nhánh `issue-71-poc04-odoo19`, DB thử `sgs_poc04` cài `stock,stock_account`, script `scripts/poc04_odoo19_valuation_barcode.py`, rollback sau mỗi lượt):*
    * **Cấu trúc `stock_account` Odoo 19.0:** `stock.valuation.layer` **đã bị bỏ** (`exists: false`). Giá trị định giá lưu trực tiếp trên `stock.move` (`value`, `remaining_qty`, `remaining_value`, `is_in`, `is_out`, `account_move_id`), điều chỉnh thủ công qua model mới `product.value`, tổng hợp trên `product.product` (`standard_price`, `avg_cost`, `total_value`, `lot_valuated`). `product.category.property_valuation` dùng `periodic` / `real_time` (*at invoicing*).
    * **Thực nghiệm song song 2 nhóm hàng (`periodic`, 2 lô `10 @ 100.000` + `10 @ 120.000` → xuất `12`, gắn giá nhập qua `product.value` + `move._set_value()` vì không có `purchase_stock`):**
      * **FIFO (`property_cost_method = 'fifo'`):** trước xuất `standard_price = 110.000`, `total_value = 2.200.000`; xuất `12` → **`COGS = 1.240.000`** (`10×100k + 2×120k`), còn `8` đơn vị → **`total_value = 960.000`**, `remaining_value` Lô 1 = `0` / Lô 2 = `960.000`, `standard_price = 120.000`, `avg_cost = 120.000` (**khớp tính tay 100%**).
      * **AVCO (`property_cost_method = 'average'`):** trước xuất `standard_price = 110.000`, `total_value = 2.200.000`; xuất `12` → **`COGS = 1.320.000`** (`12×110k`), còn `8` đơn vị → **`total_value = 880.000`**, `remaining_value` Lô 1 = `0` / Lô 2 = `880.000`, `standard_price = 110.000`, `avg_cost = 110.000` (**khớp tính tay 100%**).
      * *Lưu ý triển khai:* tạo `stock.move` nhập độc lập chỉ truyền `price_unit` (chưa liên kết PO line từ `purchase_stock` hoặc `product.value`) sẽ cho `value = 0.0`.
    * **Thực nghiệm Barcode trên `stock.move.line` (phiếu chuyển nội bộ Demand `2`):** quét sai SKU → `WRONG_SKU`; quét đúng lần 1 → `done=1/2`; quét đúng lần 2 → `done=2/2`; quét lần 3 → `EXCEEDS_DEMAND`; `picking.button_validate()` → `state='done'`, `move_line.quantity=2.0`, `picked=True` (**PASS**).
* **05 · Decision:** **Đã xác nhận POC-04** cho cả phần `stock_account` (FIFO/AVCO song song trong cùng DB) lẫn `stock.move.line` (Barcode) trên Odoo 19.0 Community. Lưu ý bắt buộc cho `SGS-29` và `SGS-38`: **không** truy vấn `stock.valuation.layer`, mà đọc `stock.move` (`value`, `remaining_qty`, `remaining_value`), `product.product` (`standard_price`, `avg_cost`, `total_value`) và `product.value` (xem chi tiết tại [odoo_research.md](./odoo_research.md) mục 3.1).

