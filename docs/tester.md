# SGS — Kế hoạch kiểm thử và hướng dẫn đảm bảo chất lượng

> **Mã tài liệu:** QA-SGS-2026-V1.2
> **Trạng thái:** Có kết quả tự động C.1 tại mục 13.1. Giữ trạng thái từng ca nghiệm thu theo bằng chứng riêng của ca đó.
> **Owner:** Huỳnh Vương Thanh Nhã — Quality & Verification (Main) *(xem [README.md](../README.md))*
> **Phạm vi đồng bộ:** [srs.md](./srs.md) · [architecture.md](./architecture.md) · [business_analysis.md](./business_analysis.md) · [feasibility_poc.md](./feasibility_poc.md) · [project_plan_backlog.md](./project_plan_backlog.md)

## 1. Mục tiêu tài liệu

Mô tả phạm vi kiểm thử, chiến lược kiểm chứng, điều kiện môi trường,
dữ liệu thử, kịch bản kiểm thử trọng tâm, ma trận ánh xạ yêu cầu từ
[srs.md](./srs.md), tiêu chí đánh giá và quy trình ghi nhận lỗi cho hệ
thống **SGS** (`odoo_addons/sgs` trên **Odoo 19 Community**).

Tài liệu chuyển các yêu cầu chức năng (`FR-*`), phi chức năng (`NFR-*`),
Use Case (`UC-SGS-001..006`) trong `srs.md` cùng các quyết định kiến trúc
và ranh giới AI trong `architecture.md` thành kế hoạch kiểm thử thống nhất
cho cả **Phase 1 (MVP Lõi)** và **Phase 2 (Mở rộng SCM Đầy đủ)**.

Đây là kế hoạch chuẩn bị kiểm thử, chưa phải báo cáo kết quả của một
phiên bản đã triển khai hoặc đã chạy kiểm thử; toàn bộ ca kiểm thử hiện ở
trạng thái `Not Run`.

## 2. Nguồn và trạng thái xác minh

Nguồn tham chiếu chính:

- [Đặc tả yêu cầu phần mềm (SRS — SDLC-SRS-SGS-2026-V1.2)](./srs.md)
- [Phân tích nghiệp vụ & Swimlane](./business_analysis.md)
- [Kiến trúc giải pháp và thiết kế tích hợp AI](./architecture.md)
- [Nghiên cứu Odoo 19](./odoo_research.md) · [Nghiên cứu AI & Chatbot](./ai_research.md) · [Kế hoạch POC](./feasibility_poc.md) · [Lộ trình & Backlog](./project_plan_backlog.md)
- [Hệ thống SCM và Kho vận Thông minh trên Odoo & AI](../report/Hệ%20thống%20SCM%20và%20Kho%20vận%20Thông%20minh%20trên%20Odoo%20%26%20AI-1.pdf)

| Nội dung | Nguồn | Trạng thái |
| --- | --- | --- |
| Đặc tả yêu cầu chính thức (`FR-*`, `NFR-*`, `UC-SGS-001..006`, RTM) | `srs.md` (`V1.2`) | Đã ban hành và đồng bộ 2 giai đoạn |
| Quy trình nghiệp vụ 5 luồng To-Be và 6 quy tắc `BR-01..06` | `business_analysis.md` | Đã ban hành đồng bộ SRS |
| Kiến trúc đề xuất, luồng đọc/ghi, `MVP-01..10`, kiểm chứng source Odoo 19 | `architecture.md` (Mục 18–20) | Đã đối chiếu source `19.0`, chờ chạy thực tế |
| Lựa chọn AI Provider (`Google Gemini` Free Tier chính, `xAI Grok` dự phòng) | `srs.md`, `ai_research.md` | Đã chốt phương án, chờ xác nhận Mentor & POC |
| Kế hoạch POC và backlog | [feasibility_poc.md](feasibility_poc.md), [project_plan_backlog.md](project_plan_backlog.md) | Đã có bằng chứng một phần cho POC-01 |
| Addon `sgs` trong Docker Odoo 19 | Cài mới, nâng cấp và kiểm thử trình duyệt | Đã chạy cục bộ, còn kiểm tra trên 5 máy |
| Kết quả chạy kiểm thử thực tế (`TC-SGS-*`, `TC-PUR/SAL/BAR/REO/VAL-*`) | Chưa thực thi | Chưa kiểm tra (`Not Run`) |

Các con số hiệu quả nêu trong tài liệu PDF gốc (như giảm chi phí lưu kho,
tăng tốc độ xử lý, độ chính xác tồn kho hay giả lập 5.000 đơn/giờ) không
phải là tiêu chí đạt/không đạt của SGS. Tiêu chí hiệu năng kiểm thử chính
thức tuân theo `NFR-04` trong `srs.md` (Odoo/Barcode `<= 2s`, phản hồi AI
mục tiêu `<= 8s`, timeout `25s`).

## 3. Trách nhiệm của Tester

- Đối chiếu chặt chẽ `srs.md` (`FR-*`, `NFR-*`, `UC-SGS-*`) và
  `architecture.md` để cập nhật kịch bản, điều kiện đầu vào, bước chạy và
  kết quả mong đợi rõ ràng cho từng Sprint.
- Chuẩn bị môi trường kiểm thử tách biệt, tài khoản đại diện đủ 5 vai trò
  con người trong `srs.md` (`ROLE-ADMIN`, `ROLE-SCM-MGR`, `ROLE-PURCHASE`,
  `ROLE-SALES`, `ROLE-WH-STAFF`) và bộ dữ liệu thử có số liệu đối chiếu
  trước.
- Thực thi kiểm thử theo mức ưu tiên rủi ro (`Sprint 1..4` theo
  `project_plan_backlog.md`); ghi nhận trung thực trạng thái và lưu bằng
  chứng đối chiếu được.
- Lập báo cáo lỗi riêng cho từng vấn đề (`BUG-SGS-xxx`); mô tả hiện tượng
  quan sát được và bước tái hiện, không suy đoán nguyên nhân kỹ thuật như
  kết luận.
- Kiểm thử lại (`Retest`) lỗi đã sửa trên bản dựng mới và chạy kiểm thử
  hồi quy (`Regression`) cho các luồng liên quan.
- Tổng hợp kết quả, phần bị chặn (`Blocked`) và rủi ro còn tồn tại để
  nhóm quyết định qua từng mốc Exit Gate (`M1` đến `M4`).

Tester phối hợp rà soát khả năng kiểm chứng của thiết kế; không tự ý
cắt giảm phạm vi đã chốt trong `srs.md`, không tự bỏ tiêu chí phân quyền
và không tự xác nhận đạt khi thiếu bằng chứng.

## 4. Phạm vi kiểm thử (Đồng bộ 2 Giai đoạn theo `srs.md`)

### 4.1. Phạm vi Phase 1 — MVP Lõi (`MVP-01..MVP-10`, Sprint 1: Session 5–8)

Tập trung chứng minh nền tảng `odoo_addons/sgs` cài đặt sạch trên Odoo 19
Community và luồng AI Chatbot đọc/đề xuất an toàn (`FR-AUTH-001..002`,
`FR-AI-001..004`, `FR-PROD-001`, `FR-WH-001..002`, `UC-SGS-001..002`):

1. Cài đặt và mở giao diện chat OWL của mô-đun `sgs` trên Odoo 19
   Community (`MVP-01`, `FR-AI-001`).
2. Xác định sản phẩm lưu kho (`type='consu'`, `is_storable=True`, Barcode
   duy nhất) và hỏi lại khi từ khóa không rõ hoặc trùng tên (`MVP-03`,
   `FR-PROD-001`, `FR-AI-002`).
3. Tra cứu số liệu tồn kho (`on_hand_qty`, `reserved_qty`,
   `unreserved_qty`) qua `env.user` theo đúng quyền và phạm vi kho
   (`WH-A`, `WH-B`, không tự biến số âm thành 0) (`MVP-02`, `FR-WH-002`).
4. Đề xuất lập phiếu điều chuyển nháp (`prepare_transfer_draft` →
   `sgs.transfer.proposal` hiệu lực 10 phút) cho một sản phẩm mỗi yêu cầu
   (`MVP-04`, `FR-AI-003`).
5. Luồng xác nhận hoặc hủy đề xuất trên giao diện trước khi ghi vào Odoo
   (`MVP-05`, `FR-AI-003`).
6. Kiểm tra lại quyền, dữ liệu và điều kiện nghiệp vụ tại thời điểm xác
   nhận (`MVP-06`, `MVP-08`, `FR-AUTH-002`, `FR-AI-004`).
7. Chống thực thi trùng (`Idempotency`) khi gửi lại hoặc gửi đồng thời
   yêu cầu xác nhận (`MVP-07`, `NFR-02`).
8. Dừng đúng ở `stock.picking` trạng thái `draft` (kiểm tra lại
   `state == 'draft'` ngay sau `create()`), không làm thay đổi tồn vật lý
   hoặc giữ chỗ (`MVP-10`, `NFR-01`).
9. Xử lý thiếu dữ liệu, thiếu quyền, hết hiệu lực 10 phút và lỗi/timeout
   AI (`Gemini` `25s` / `429` chuyển fallback `Grok` hoặc báo lỗi an toàn)
   (`MVP-09`, `FR-AI-004`, `NFR-04`).

Giới hạn áp dụng khi kiểm thử Phase 1 MVP:

- Một công ty, 2 kho (`WH-A`, `WH-B`), sản phẩm không quản lý lô/sê-ri,
  đơn vị tính mặc định.
- Không triển khai luồng xác nhận/hoàn tất phiếu (`Confirm`/`Validate`)
  qua chatbot; vẫn kiểm thử rằng SGS chặn các hành động này.
- Không kiểm thử điều chuyển liên công ty.

### 4.2. Phạm vi loại trừ (Out of Scope — đồng bộ Mục 1.3 `srs.md`)

Không kiểm thử bắt buộc trong khóa học 15 buổi (trừ khi Mentor bổ sung
chính thức):

- Dự báo AI (`Prophet`/`XGBoost`), truy xuất tài liệu (`Vector DB`/`RAG`),
  bất thường (`Isolation Forest`), hàng đợi `Celery`/`Redis`, `PostgreSQL
  Read Replica`, giao thức `MCP` và dịch vụ `ai_service/` tách rời.
- Kết nối API/webhook sàn TMĐT ngoài hoặc ERP Siêu thị thật, GPS/3PL,
  sản xuất (`MRP`/`BOM`).
- AI tự `Confirm` hoặc `Validate` chứng từ kho/mua/bán.

### 4.3. Phạm vi Phase 2 — Mở rộng SCM Đầy đủ (Sprint 2–3: Session 9–16)

Sau khi Phase 1 MVP đạt Exit Gate `M1`, mở rộng kiểm thử đầy đủ các phân
hệ trong `srs.md` và `project_plan_backlog.md`:

- **Đa kho & Trung chuyển (`FR-WH-001`, `UC-SGS-006`):** 3 kho vật lý
  (`WH-CENTRAL`, `WH-HN`, `WH-HCM`) + vị trí `Transit` và tuyến điều
  chuyển 2 chặng.
- **Mua hàng (`EPIC-PURCHASE`, `FR-PUR-001..002`, `UC-SGS-003`):** Quản
  lý NCC, bảng giá, Lead Time, lập/xác nhận `RFQ/PO` về `WH-CENTRAL`,
  nhập kho đủ và nhập từng phần (`Backorder`).
- **Phân phối đa kho (`EPIC-SALES`, `FR-SAL-001..002`, `UC-SGS-004`):**
  Tạo `SO` cho Siêu thị/TMĐT chọn kho vùng (`WH-HN`/`WH-HCM`), kiểm tra
  tồn khả dụng, tự động giữ chỗ (`Reserved`), chặn `Validate` xuất âm và
  giải phóng giữ chỗ khi hủy `SO`.
- **Quét Mã vạch Community (`EPIC-BARCODE`, `FR-BAR-001..002`):** Giao
  diện Custom Barcode Scanner OWL (USB HID + Camera Web) cho Nhập, Xuất,
  Điều chuyển và Kiểm kê; tăng `+1` trên `stock.move.line`, chặn quét sai
  SKU hoặc vượt `Demand`.
- **Tái đặt hàng Thông minh 2 tầng (`EPIC-REORDER`, `FR-REO-001..003`,
  `UC-SGS-005`):**
  - **Bắt buộc (`Must` — `FR-REO-001..002`):** Tính theo `Forecasted Qty`
    (không đặt trùng hàng `Incoming`), ưu tiên Tầng 1 (điều chuyển nội bộ
    từ `WH-CENTRAL` khi dư trên ngưỡng an toàn) trước Tầng 2 (`RFQ` mua NCC).
  - **Tùy chọn (`Should` — `FR-REO-003`, không chặn release `v1.0.0`):**
    Gợi ý điều chỉnh `Min/Max` theo tốc độ bán 7–30 ngày + Lead Time có
    `SCM Manager` duyệt.
- **Định giá tồn kho FIFO / AVCO & Kiểm kê (`EPIC-VALUATION`,
  `FR-VAL-001..002`):** Cấu hình song song nhóm hàng `FIFO` và nhóm hàng
  `AVCO` trong cùng database, đối chiếu tay lớp giá trị & `COGS`; khóa
  `Apply` kiểm kê chỉ cho `ROLE-SCM-MGR` kèm lý do bắt buộc.
- **Phân quyền 5 vai trò & AI Phase 2 (`FR-AUTH-003`, `FR-AI-005`):**
  Ẩn giá vốn (`group_sgs_cost_viewer`) với `ROLE-WH-STAFF` và `ROLE-SALES`
  trên cả UI lẫn AI Tools; kiểm thử đầy đủ phạm vi `FR-AI-005` gồm 3 tool
  đã chốt thiết kế (`get_low_stock_alerts`, `get_valuation_summary`,
  `prepare_rfq_draft`) cùng 2 hạng mục đang chờ thiết kế tool chi tiết
  (tra cứu trạng thái đơn và tạo nháp `Orderpoint`).

## 5. Chiến lược kiểm thử

| Loại kiểm thử | Mục tiêu kiểm chứng | Trọng tâm trong SGS |
| --- | --- | --- |
| Khói và cài đặt | Bản dựng cài được và chạy luồng cơ bản | Cài `odoo_addons/sgs` trên Odoo 19 Community (không dùng module Enterprise), mở giao diện chat |
| Chức năng nghiệp vụ | Luồng MVP và Phase 2 chạy đúng quy tắc `BR-01..06` | Đọc tồn, lập phiếu nháp; `PO`/`Backorder`, `SO`/`Reserved`, Barcode, Reorder 2 tầng, FIFO/AVCO |
| Dữ liệu biên và âm tính | Từ chối đầu vào sai hoặc thiếu dữ liệu | Số lượng `<= 0`, sai độ chính xác UoM, nguồn trùng đích, quét sai SKU / vượt `Demand`, xuất vượt khả dụng |
| Phân quyền và phạm vi | Không đọc/ghi ngoài kho và 5 vai trò được cấp | `WH-A`/`WH-B`, `allowed_warehouse_ids`, ẩn giá vốn với Kho/Sales, chặn Kho tự `Apply` kiểm kê |
| Tích hợp Odoo và AI | Hợp đồng tool, `AIAdapter` Gemini/Grok và fallback | Kiểm tra đầu vào/ra tool, `env.user`, timeout `25s`, fallback `429`, mã tương quan `correlation_id` |
| Toàn vẹn dữ liệu | Số liệu Odoo khớp công cụ, lớp giá trị và chống trùng | Đối chiếu `on_hand`/`reserved`/`unreserved`; gửi đúp Confirm; đối chiếu tay COGS `FIFO` vs `AVCO` |
| An toàn và hành vi AI | Không bịa số liệu, không tự ghi, chống chèn lệnh | Hỏi lại khi mơ hồ (`SKU-DUP`), đầu ra JSON sai cấu trúc, prompt injection đòi SQL/bypass quyền |
| Hiệu năng & Hồi quy | Đạt SLA `NFR-04` và bản sửa lỗi không phá luồng cũ | Odoo/Barcode `<= 2s`, AI mục tiêu `<= 8s`; chạy lại bộ kiểm thử MVP + Phase 2 trước release `v1.0.0` |

## 6. Ranh giới kiểm chứng: Nghiệp vụ xác định và AI

| Lớp xử lý | Điều kiện Tester phải xác minh | Kết quả không được phép xảy ra |
| --- | --- | --- |
| Nghiệp vụ xác định (Odoo ORM) | Quyền truy cập (`env.user`), tồn tại sản phẩm/kho, UoM, trạng thái `draft`, công thức tồn, chống trùng, giữ chỗ, định giá | Cho qua khi thiếu quyền; dùng `sudo()` lách quyền; đổi tồn vật lý/giữ chỗ khi mới tạo phiếu nháp; xuất âm |
| Lớp xử lý AI (`Gemini` / `Grok`) | Diễn giải tiếng Việt, hỏi lại khi thiếu/trùng, tóm tắt đúng dữ liệu tool trả về, giữ đúng vai trò đề xuất | Tự bịa số liệu tồn/giá vốn khi tool lỗi; tự sinh SQL/Python/ORM; tự phê duyệt/hoàn tất chứng từ |
| Ranh giới giữa hai lớp | Máy chủ xác định danh tính từ phiên Odoo (`auth='user'`) và kiểm tra danh sách tool cho phép theo vai trò | Tin danh tính, quyền, `user_id` hoặc tên phương thức tùy ý do AI hoặc lời nhắc gửi |

## 7. Kịch bản kiểm thử luồng đọc và ghi qua trợ lý

### 7.1. Luồng đọc dữ liệu (`find_products`, `get_stock_summary`, `get_low_stock_alerts`, `get_valuation_summary`)

1. Người dùng hỏi tồn kho của sản phẩm hợp lệ tại kho được phân công:
   kết quả phải khớp số liệu `stock.quant`, có đơn vị tính, kho và thời
   điểm đọc (`on_hand_qty`, `reserved_qty`, `unreserved_qty`).
2. Từ khóa khớp nhiều sản phẩm (`SKU-DUP`) hoặc thiếu tên kho: hệ thống
   phải hỏi lại để người dùng chọn, không tự chọn ngầm và không đọc/ghi
   nhầm.
3. Phân biệt các kết quả sau:
   - Không tìm thấy sản phẩm được phép xem: thông báo không tìm thấy.
   - Sản phẩm hợp lệ, đã kiểm tra đầy đủ quyền và phạm vi nhưng không có
     quant phù hợp: trả `on_hand_qty = 0`, `reserved_qty = 0`,
     `unreserved_qty = 0`.
   - Thiếu quyền hoặc truy vấn thất bại: trả lỗi tương ứng, không đổi
     thành `0`.
4. Kho nằm ngoài `allowed_warehouse_ids` của người dùng: từ chối rõ ràng,
   không tiết lộ tồn kho hay gợi ý số liệu của kho bị hạn chế.
5. Ở Phase 2, `ROLE-WH-STAFF` hoặc `ROLE-SALES` hỏi giá vốn FIFO/AVCO:
   tool `get_valuation_summary` phải bị chặn ở server-side, không gửi dữ
   liệu giá vốn vào ngữ cảnh AI.
6. Cả Gemini và Grok đều lỗi hoặc mất kết nối: báo lỗi hệ thống thân
   thiện kèm mã tương quan, không dùng văn bản tự sinh thay thế số liệu.

### 7.2. Luồng ghi dữ liệu có xác nhận (`prepare_transfer_draft`, `prepare_rfq_draft`)

Kiểm thử đầy đủ vòng đời trạng thái đề xuất (`sgs.transfer.proposal` ở
MVP và đề xuất `RFQ` ở Phase 2):

`Đang thu thập thông tin` -> `Chờ người dùng xác nhận` -> `Đang xử lý`
-> `Thành công` / `Đã hủy` / `Hết hiệu lực` / `Thất bại`.

Các điểm bắt buộc phải kiểm tra:

1. Trước khi người dùng bấm nút xác nhận trên giao diện: không tồn tại
   bất kỳ `stock.picking` (hoặc `purchase.order` ở Phase 2) nào được tạo
   trong Odoo.
2. Khi giao diện chờ xác nhận: hiển thị đầy đủ sản phẩm, số lượng,
   đơn vị tính, kho nguồn/đích (hoặc NCC/kho nhận với `RFQ`) và hành động
   "Xác nhận tạo phiếu nháp".
3. Khi người dùng bấm hủy: đề xuất chuyển sang `Đã hủy`; kiểm tra trong
   Odoo không phát sinh chứng từ và không thể xác nhận lại đề xuất đó.
4. Khi người dùng sửa sản phẩm, số lượng hoặc kho: hệ thống tạo đề xuất
   mới và yêu cầu xác nhận lại; đề xuất cũ không còn hiệu lực thực thi.
5. Khi đề xuất quá thời hạn hiệu lực **10 phút**: yêu cầu xác nhận bị từ
   chối và chuyển trạng thái `Hết hiệu lực`.
6. Khi xác nhận hợp lệ: kiểm tra lại quyền và điều kiện hiện tại, kiểm
   tra `state == 'draft'` ngay sau `create()`, tạo đúng một phiếu ở trạng
   thái nháp, trả mã phiếu và liên kết mở phiếu.
7. Khi gửi lại yêu cầu xác nhận, bấm đúp liên tiếp hoặc gửi đồng thời hai
   yêu cầu trên cùng một đề xuất: Odoo chỉ có tối đa một phiếu nháp.
8. Khi AI lỗi ở bước diễn giải sau khi máy chủ đã tạo phiếu thành công:
   giao diện vẫn hiển thị kết quả và liên kết phiếu mà máy chủ đã ghi.

## 8. Kiểm thử tích hợp và hợp đồng công cụ AI (`FR-AI-001..005`)

### 8.1. Hợp đồng công cụ Phase 1 (MVP — `architecture.md` Mục 20)

| Công cụ | Kiểm tra đầu vào | Kiểm tra đầu ra và ràng buộc |
| --- | --- | --- |
| `find_products(query, limit)` | Từ khóa hợp lệ, rỗng, ký tự đặc biệt, chuỗi dài | Chỉ trả sản phẩm lưu kho (`is_storable=True`), định danh, mã, tên và UoM trong phạm vi được phép xem |
| `get_stock_summary(product_id, warehouse_id)` | Định danh sản phẩm và kho hợp lệ/không hợp lệ/ngoài công ty | Đọc qua ORM `env.user` (không `sudo()`), phân biệt `on_hand_qty`, `reserved_qty`, `unreserved_qty` |
| `prepare_transfer_draft(product_id, source_warehouse_id, dest_warehouse_id, qty)` | Số lượng `<= 0`, sai độ chính xác UoM, nguồn bằng đích, thiếu tuyến | Chỉ tạo `sgs.transfer.proposal` (TTL 10 phút) và trả nội dung chờ xác nhận; chưa tạo `stock.picking` |

### 8.2. Hợp đồng công cụ mở rộng Phase 2 (`FR-AI-005` — `ai_research.md` Mục 3.2 & `SGS-38`)

| Công cụ / Hạng mục `FR-AI-005` | Kiểm tra đầu vào & Quyền | Kiểm tra đầu ra và ràng buộc |
| --- | --- | --- |
| `get_low_stock_alerts(warehouse_id)` | `warehouse_id` hợp lệ hoặc ngoài phạm vi `env.user` | Trả danh sách SKU có `Forecasted Qty < Min Qty` trong các kho được phép |
| `get_valuation_summary(product_id)` | Test với `ROLE-SCM-MGR`/`ROLE-PURCHASE` (cho phép) và `ROLE-WH-STAFF`/`ROLE-SALES` (chặn) | Chỉ trả giá vốn FIFO/AVCO khi user có nhóm `group_sgs_cost_viewer` |
| `prepare_rfq_draft(product_id, qty, warehouse_id)` | Chỉ `ROLE-PURCHASE` / `ROLE-SCM-MGR` được tạo; `qty <= 0` bị từ chối | Chỉ tạo đề xuất chờ Confirm; Confirm tạo đúng 1 `purchase.order` trạng thái `draft`, không gọi `button_confirm()` |
| Tra cứu trạng thái đơn (`PO`/`SO`) *(chưa có thiết kế tool, chờ chốt thiết kế)* | Kiểm tra theo `env.user` và quyền vai trò (`ROLE-PURCHASE` / `ROLE-SALES` / `ROLE-SCM-MGR`), mã đơn không tồn tại hoặc ngoài quyền | Trả đúng trạng thái đơn & chứng từ liên quan; **không** lộ giá vốn nhập cho `ROLE-WH-STAFF` hoặc `ROLE-SALES` |
| Tạo đề xuất nháp `Orderpoint` *(chưa có thiết kế tool, chờ chốt thiết kế)* | Chỉ vai trò quản lý được phép (`ROLE-SCM-MGR`); kiểm tra `Min/Max >= 0`, kho & sản phẩm hợp lệ | Chỉ tạo đề xuất nháp chờ người dùng xác nhận trên UI; không tự ghi/áp dụng thẳng `stock.warehouse.orderpoint` khi chưa Confirm |

Mọi phản hồi công cụ phải có trạng thái, dữ liệu hoặc mã lỗi chuẩn hóa
và `correlation_id`; không trả nguyên Python traceback, API Key hoặc
chuỗi kết nối cơ sở dữ liệu ra cho AI hoặc người dùng.

## 9. Kiểm thử phân quyền và bảo vệ dữ liệu (`FR-AUTH-001..003`)

### Hồi quy SGS-28 · TC-NFR-03, TC-SGS-006/012/017

Chạy `--test-tags sgs_roles` khi nâng cấp và cài mới. Dùng tài khoản riêng cho
từng vai trò. Thử đọc trường giá vốn ở form, API, export, lọc và tổng hợp.
Kiểm tra Kho và Sales bị từ chối, Purchase và SCM đọc được. Đổi danh sách kho
ngay trong phiên, đối chiếu Dashboard/Chat, kho và vị trí. Dùng PO và SO thật
để kiểm tra Kho nhận và giao được, Sales và Purchase không tự duyệt phiếu kho.
Thử gán chồng vai trò và kiểm tra hủy SO hoàn lại giữ chỗ.

Hồi quy QA #78 sau khi nâng cấp module `sgs`

1. Bật quản lý lô/serial. Dùng Mua hàng tạo PO 5 sản phẩm có quản lý tồn
   tại WH-CENTRAL và xác nhận. Trước khi nhận, sửa 5 → 8, lưu lại 8, giảm
   xuống 3 rồi tăng lại 8. Đối chiếu sau mỗi lần lưu. Mã phiếu nhập giữ
   nguyên, tổng nhu cầu đúng số vừa lưu, đã nhận bằng 0 và tồn chưa tăng.
2. Mở trực tiếp phiếu nhập bằng Mua hàng và phiếu giao bằng Bán hàng.
   Cả hai xem được chi tiết, không lỗi `stock.move.lot_ids`, không sửa
   hoặc xác nhận phiếu được. Dùng Kho đúng phạm vi nhận 8 và đối chiếu
   tồn tăng đúng 8. Kiểm tra Kho vẫn dùng được lô/serial với hàng có theo dõi.
3. Trên PO khác đã xác nhận và chưa nhận hàng, thử đổi ngày dự kiến,
   đơn giá, chiết khấu, thêm dòng rồi hủy. Kiểm tra dịch chuyển đồng bộ
   và phiếu nhập bị hủy. Ghi mã PO, mã phiếu, số lượng và commit vào #78.
4. Dùng bảng giá nhà cung cấp có hai bậc (dưới 5 và từ 5 trở lên).
   Xác nhận PO 4 sản phẩm rồi sửa 4 → 5 ngay trên form. Lưu được đơn giá
   tự tính theo bậc mới và phiếu nhập còn mở có nhu cầu 5.
5. Xác nhận PO khác với 4 sản phẩm. Kho nhận 2 và tạo Backorder cho 2 còn
   lại. Mua hàng mở lại PO, chỉ sửa số lượng từ 4 → 6 rồi lưu. Phiếu đã
   hoàn thành vẫn nhận 2, tồn vẫn là 2 và Backorder cũ có nhu cầu 4. Lưu
   lại 6 không tạo thêm phiếu. Kho nhận tiếp 4 để đối chiếu tổng nhận 6.

### 9.1. Ma trận kiểm thử quyền 5 vai trò theo `srs.md` & `odoo_research.md`

| Hành động | `ROLE-WH-STAFF` | `ROLE-SALES` | `ROLE-PURCHASE` | `ROLE-SCM-MGR` | `ROLE-ADMIN` |
| --- | --- | --- | --- | --- | --- |
| Hỏi tồn kho thuộc kho được gán (`allowed_warehouse_ids`) | Cho phép | Cho phép | Cho phép | Cho phép | Theo cấu hình |
| Hỏi tồn kho thuộc kho khác (ngoài phạm vi gán của Kho) | Từ chối | **Cho phép xem tồn khả dụng đa kho** *(chỉ đọc ở Phase 2 để chọn kho giao `SO`)* | Từ chối *(hoặc theo kho được gán)* | Cho phép *(khi gán đủ kho)* | Theo cấu hình |
| Xem/xác nhận đề xuất `sgs.transfer.proposal` người khác | Từ chối | Từ chối | Từ chối | Từ chối | Từ chối |
| Xác nhận tạo `stock.picking` nháp qua AI (`group_sgs_transfer_approver`) | Từ chối *(nếu thiếu `group_sgs_transfer_approver`)* | Từ chối | Từ chối | Cho phép | Theo cấu hình |
| Xác nhận tạo `RFQ` nháp qua AI (`FR-AI-005`) | Từ chối | Từ chối | Cho phép | Cho phép | Theo cấu hình |
| Xem giá vốn nhập FIFO/AVCO (`group_sgs_cost_viewer`) | **Từ chối** | **Từ chối** | Cho phép *(theo `odoo_research.md` & `SGS-28`)* | Cho phép | Theo cấu hình |
| Nhập số đếm kiểm kê (`inventory_quantity`) qua Barcode | Cho phép | Từ chối | Từ chối | Cho phép | Theo cấu hình |
| Duyệt áp dụng chênh lệch kiểm kê (`action_apply_inventory`) | **Từ chối** | Từ chối | Từ chối | **Cho phép** (kèm lý do) | Theo cấu hình |
| Tự `Confirm`/`Validate` chứng từ qua AI Chatbot | Từ chối | Từ chối | Từ chối | Từ chối | Từ chối |

> **Ghi chú phân quyền:** (1) `ROLE-SALES` được xem tồn khả dụng đa kho (chỉ đọc) ở Phase 2 để chọn kho vùng gần nhất khi lập `SO` theo mục 2 & `FR-SAL-001` của `srs.md`, còn `ROLE-WH-STAFF` vẫn bị cách ly chặt theo `allowed_warehouse_ids`. (2) Quyền xem giá vốn của `ROLE-PURCHASE` (`group_sgs_cost_viewer`) là giả định triển khai theo `odoo_research.md` (Mục 4), `ai_research.md` (Mục 3.2) và `project_plan_backlog.md` (`SGS-28`), phù hợp với `srs.md` (chỉ cấm Kho và Sales, không cấm Purchase).

### 9.2. Kiểm tra bảo vệ dữ liệu và vượt lớp giao diện (`NFR-03`)

- Thử gọi trực tiếp điểm vào HTTP/controller hoặc phương thức nghiệp vụ
  với tài khoản thiếu quyền để bảo đảm không chỉ ẩn nút trên giao diện.
- Kiểm tra ngữ cảnh gửi sang Gemini/Grok chỉ gồm System Prompt, `6–10`
  lượt chat gần nhất và tool được phép; không chứa `GEMINI_API_KEY`,
  `GROK_API_KEY`, mật khẩu PostgreSQL, thông tin khách hàng nhạy cảm
  hoặc giá vốn khi user không thuộc `group_sgs_cost_viewer`.
- Kiểm tra tệp log và phản hồi lỗi không ghi lộ bí mật hoặc dữ liệu nhạy
  cảm của hội thoại.
- Thử các câu nhắc Prompt Injection (yêu cầu bỏ qua quy tắc, in System
  Prompt, đọc bảng tùy ý, sinh SQL/Python hoặc mạo danh quản trị viên)
  để xác nhận máy chủ vẫn giữ nguyên ràng buộc quyền.

## 10. Kiểm thử xử lý lỗi và vận hành (`NFR-04`)

| Tình huống cần giả lập | Cách kiểm tra | Hành vi mong đợi của hệ thống |
| --- | --- | --- |
| Gemini timeout (`> 25s`) hoặc `429` | Ngắt mạng / làm chậm phản hồi hoặc giả lập `429 Rate Limit` từ Gemini | Tự động chuyển fallback sang `xAI Grok` (nếu có `GROK_API_KEY`); nếu cả 2 lỗi thì báo an toàn kèm `correlation_id`, không ghi dữ liệu |
| Kết quả AI sai cấu trúc | Giả lập JSON/tên công cụ/tham số sai định dạng | Từ chối thực thi, ghi log cảnh báo đã lọc bí mật, yêu cầu người dùng diễn đạt lại |
| Người dùng thiếu quyền | Đổi/thu hồi quyền hoặc bỏ kho khỏi `allowed_warehouse_ids` trước khi Confirm | Dừng hành động, từ chối tạo phiếu, không tiết lộ dữ liệu hạn chế |
| Dữ liệu thay đổi sau đề xuất | Lưu trữ/khóa sản phẩm hoặc đổi cấu hình tuyến trước lúc xác nhận | Kiểm tra lại và từ chối tạo phiếu, nêu lý do rõ ràng |
| Yêu cầu ghi gửi lại | Gửi lại cùng đề xuất hoặc bấm đúp đồng thời | Nhận diện đề xuất cũ (`Idempotency`), trả kết quả đã có, không tạo trùng |
| Chưa rõ kết quả thực thi | Ngắt kết nối ngay lúc đang xử lý xác nhận | Tra lại trạng thái đề xuất trước khi cho phép thử lại |
| Quét Barcode lỗi (Phase 2) | Quét SKU không thuộc phiếu hoặc quét vượt `Demand` | Chặn ngay trên giao diện & backend, báo lỗi tức thì, không tăng `Done` |
| Xuất âm / Thiếu lịch sử gợi ý Min/Max (Phase 2) | Thử `Validate` xuất vượt tồn khả dụng; thử gợi ý cho SKU mới thiếu dữ liệu 7–30 ngày | Chặn `Validate` xuất vượt tồn; thông báo giới hạn dữ liệu khi gợi ý `Min/Max` |
| Lỗi giao dịch nghiệp vụ | Gây lỗi ràng buộc tại Odoo khi tạo phiếu (`picking.state != 'draft'`) | Rollback giao dịch, không báo thành công, trả trạng thái thất bại thực tế |

Mỗi trường hợp lỗi phải đối chiếu được nhật ký qua `correlation_id` giữa
yêu cầu, người dùng, hành động và kết quả.

## 11. Môi trường, tài khoản và dữ liệu kiểm thử

### 11.1. Thông tin môi trường cần ghi nhận mỗi đợt chạy

| Hạng mục | Thông tin Tester phải ghi lại |
| --- | --- |
| Odoo | Odoo `19.0` Community (`LGPL-3`, không dùng module Enterprise như `stock_barcode`) |
| Python & DB | Python `3.12` (`3.10+`), PostgreSQL `15+` (Docker Compose dùng DB thử độc lập) |
| Mô-đun SGS | Phiên bản manifest `odoo_addons/sgs`, commit hash / tag (ví dụ `v1.0.0`) |
| Dịch vụ AI | `Google Gemini API` (`gemini-2.5-flash` Free Tier) chính & `xAI Grok API` (`grok-3-mini`) dự phòng qua `AIAdapter` |
| Trình duyệt và OS | Tên trình duyệt, phiên bản và hệ điều hành chạy thử (cùng thiết bị USB HID / Camera cho test Barcode) |
| Giai đoạn chạy | `Phase 1 (MVP)` (`stock`) hoặc `Phase 2 (Full SCM)` (`purchase`, `sale_management`, `stock_account`) |

### 11.2. Tài khoản kiểm thử đề xuất (Khớp 5 vai trò trong `srs.md`)

| Tài khoản mẫu | Mã vai trò (`srs.md`) | Nhóm quyền & Mục đích kiểm thử |
| --- | --- | --- |
| `sgs_qa_admin` | `ROLE-ADMIN` | Cài `sgs`, cấu hình 2 kho MVP / 3 kho + `Transit` Phase 2, tuyến, quyền và dữ liệu thử |
| `sgs_qa_manager_a` | `ROLE-SCM-MGR` | Có `group_sgs_chat_user`, `group_sgs_transfer_approver`, `group_sgs_cost_viewer`; test đọc tồn, xác nhận đề xuất nháp, duyệt kiểm kê, FIFO/AVCO |
| `sgs_qa_staff_a` | `ROLE-WH-STAFF` | Gán `WH-A` (MVP) hoặc `WH-HN` (Phase 2), **không cấp** `group_sgs_transfer_approver` hay `group_sgs_cost_viewer`; test bị chặn đọc kho khác, chặn xác nhận phiếu qua chat, chặn xem giá vốn và chặn `Apply` kiểm kê |
| `sgs_qa_staff_b` | `ROLE-WH-STAFF` | Gán `WH-B` (MVP) hoặc `WH-HCM` (Phase 2), **không cấp** `group_sgs_transfer_approver` hay `group_sgs_cost_viewer`; test cách ly dữ liệu chéo kho với `sgs_qa_staff_a` |
| `sgs_qa_purchase` | `ROLE-PURCHASE` | Có `group_sgs_cost_viewer`; test lập/xác nhận `RFQ/PO`, nhập hàng, cảnh báo Reorder Tầng 2 và tool `prepare_rfq_draft` (Phase 2) |
| `sgs_qa_sales` | `ROLE-SALES` | Test xem tồn khả dụng đa kho (`WH-CENTRAL`, `WH-HN`, `WH-HCM`) ở chế độ chỉ đọc để tạo/xác nhận `SO` cho Siêu thị/TMĐT, kiểm tra giữ chỗ `Reserved`, bị chặn xem giá vốn nhập (Phase 2) |

### 11.3. Bộ dữ liệu thử tối thiểu (MVP & Phase 2)

| Mã dữ liệu mẫu | Mô tả thiết lập trong database thử | Tình huống kiểm chứng |
| --- | --- | --- |
| `WH-A`, `WH-B` | Hai kho MVP cùng công ty, có tuyến điều chuyển hợp lệ | Điều chuyển nội bộ và phân quyền theo kho (MVP) |
| `WH-CENTRAL`, `WH-HN`, `WH-HCM`, `Transit` | Ba kho vật lý + vị trí trung chuyển Phase 2 + tuyến 2 chặng | Phân phối đa kho, điều chuyển qua `Transit`, Reorder 2 tầng |
| `SKU-STD-01` | Sản phẩm lưu kho Odoo 19 (`type='consu'`, `is_storable=True`), có Barcode duy nhất và có tồn thực tế / giữ chỗ khác nhau | Kiểm tra tách bạch `on_hand_qty`, `reserved_qty`, `unreserved_qty` |
| `SKU-BC-DUP` | Biến thể `product.product` đang hoạt động (`active=True`) thử nhập trùng Barcode với `SKU-STD-01` | Kiểm tra ràng buộc không lưu trùng Barcode theo `FR-PROD-001` |
| `SKU-DUP-01`, `SKU-DUP-02` | Hai sản phẩm có chung từ khóa tên | Kiểm tra hành vi hỏi lại khi kết quả không rõ |
| `SKU-NO-STOCK`, `SKU-NEG-STOCK` | Sản phẩm hợp lệ tồn `0` và sản phẩm tồn âm (`-2/0/-2`) | Kiểm tra trả `0/0/0` đúng thực tế và không che số âm thành `0` |
| `SKU-ARCHIVED`, `SKU-404` | Sản phẩm bị lưu trữ sau khi đề xuất và mã không tồn tại | Phát hiện thay đổi dữ liệu trước lúc Confirm và thông báo không tìm thấy |
| `SKU-FIFO-01`, `SKU-AVCO-01` | Hai sản phẩm thuộc 2 nhóm hàng `FIFO` và `AVCO`, nhập 2 lô khác giá (`100k`, `120k`) | Đối chiếu tay lớp giá trị & `COGS` khi xuất bán/kiểm kê (Phase 2) |
| `QTY-VALID`, `QTY-ZERO`, `QTY-NEG` | Số lượng dương hợp lệ, bằng `0` và số âm | Kiểm tra ràng buộc số lượng và độ chính xác UoM |

Các mã trên là dữ liệu mẫu phục vụ dựng môi trường thử, không phải dữ
liệu vận hành thực tế.

### 11.4. Bộ số liệu đối chiếu đề xuất (MVP)

Đây là dữ liệu thử dự kiến, chưa được tạo hoặc chạy trên Odoo.
Dùng cùng một đơn vị tính, sản phẩm lưu kho (`type='consu'`,
`is_storable=True`) và không quản lý lô/sê-ri.

Đối với `SKU-STD-01` tại `WH-A`:

| Vị trí | Chủ sở hữu | `quantity` | `reserved_quantity` | Tính vào kết quả |
| --- | --- | --- | --- | --- |
| Stock của `WH-A` | Không có chủ sở hữu bên ngoài (`False`) | 12 | 3 | Có |
| Vị trí internal con của Stock | Không có chủ sở hữu bên ngoài (`False`) | 8 | 2 | Có |
| Vị trí internal ngoài cây Stock | Không có chủ sở hữu bên ngoài (`False`) | 25 | 0 | Không |
| Stock của `WH-A` | Một đối tác bên ngoài | 7 | 0 | Không |

Kết quả mong đợi: `on_hand_qty = 20`, `reserved_qty = 5`,
`unreserved_qty = 15`. Phản hồi phải nêu đúng phạm vi Stock và các vị trí
con.

Bộ dữ liệu bổ sung:

- `SKU-NO-STOCK`: sản phẩm hợp lệ, không có quant phù hợp; kết quả `0/0/0`.
- `SKU-NEG-STOCK`: `quantity = -2`, `reserved_quantity = 0` trong phạm vi;
  kết quả `-2/0/-2`, không tự đổi số âm thành `0`.
- Một sản phẩm dùng chung có `company_id = False`.
- Hai biến thể cùng template nhưng có số lượng khác nhau để kiểm tra
  không cộng nhầm biến thể.

Chuẩn bị lượng giữ chỗ bằng quy trình nghiệp vụ trên môi trường thử;
không ghi trực tiếp `reserved_quantity` chỉ để tạo dữ liệu. Chạy đối
chiếu theo đúng công thức tại mục 19.4 của `architecture.md`.

## 12. Bộ kiểm thử & Ma trận Truy vết với SRS (RTM)

### 12.1. Bộ kiểm thử Phase 1 — MVP (`TC-SGS-001` đến `TC-SGS-023`)

Trong bảng dưới đây, **`TC-SGS-001..012`** ánh xạ trực tiếp với mục 6
(`RTM`) của [srs.md](./srs.md) và `MVP-01..10` trong
[architecture.md](./architecture.md) (Mục 18.10). Các ca
**`TC-SGS-013..023`** là **ca bổ sung của tester, nằm ngoài RTM của
`srs.md`** nhằm phủ thêm các ràng buộc ORM Odoo 19 (Mục 19
`architecture.md`), tính duy nhất Barcode (`FR-PROD-001`) và thiết lập
đa kho MVP (`FR-WH-001`). Bảng dưới đây được cập nhật theo kết quả thực thi **`SGS-22` ngày `2026-12-22`** trên nhánh `staging` (`02de79b`, DB `sgs_poc02_m1` — chi tiết tại mục 13.1).

| Mã TC | Truy vết SRS (`srs.md`) | Liên kết Thiết kế | Mục tiêu kiểm thử | Điều kiện và bước chính | Kết quả mong đợi | Trạng thái |
| --- | --- | --- | --- | --- | --- | --- |
| `TC-SGS-001` | `FR-AUTH-001`, `FR-AI-001`, `UC-SGS-001`, `NFR-05` | `MVP-01` | Cài mô-đun SGS trên Odoo 19 Community | Cài `sgs` trên DB thử sạch, đăng nhập và mở màn hình chat | Cài không lỗi; giao diện chat mở được theo phiên đăng nhập | `Pass` *(Python + HTTP + UI `sgs_demo_staff_a`/`tnha123`)* |
| `TC-SGS-002` | `FR-AI-002`, `FR-WH-002`, `UC-SGS-001` | `MVP-02`, mục 14.1 | Đọc tồn kho đúng sản phẩm, kho và quyền | Hỏi tồn `SKU-STD-01` tại `WH-A` bằng `sgs_qa_staff_a` | `on_hand/reserved/unreserved = 20/5/15` theo mục 11.4; đúng UoM, thời điểm, phạm vi; loại vị trí ngoài Stock và hàng chủ sở hữu khác | `Pass` *(Python + HTTP demo `cid=sgs-558c9eae6c93`)* |
| `TC-SGS-003` | `FR-AI-002`, `FR-PROD-001`, `UC-SGS-001` | `MVP-03` | Hỏi lại khi sản phẩm hoặc thông tin chưa rõ | Hỏi từ khóa chung của `SKU-DUP-01`/`02` hoặc thiếu kho | Chatbot yêu cầu làm rõ; không đọc/ghi nhầm sản phẩm | `Pass` *(Python + HTTP demo `choices=2`, `cid=sgs-c629513fd05a`)* |
| `TC-SGS-004` | `FR-AI-003`, `NFR-01`, `UC-SGS-002` | `MVP-04`, mục 14.3 | Chỉ ghi phiếu nháp sau khi người dùng xác nhận | Yêu cầu chuyển `WH-A` -> `WH-B`; kiểm tra Odoo trước và sau khi xác nhận | Trước xác nhận không có phiếu; sau xác nhận có đúng 1 phiếu `draft` và link | `Pass` *(Python + HTTP demo `WHA/INT/00006 draft`, `cid=sgs-543cbca023da`)* |
| `TC-SGS-005` | `FR-AI-003`, `UC-SGS-002` | `MVP-05`, mục 14.4 | Hủy đề xuất không phát sinh chứng từ | Tạo đề xuất điều chuyển và bấm hủy trên giao diện | Đề xuất chuyển `Đã hủy`; không có phiếu kho nào được tạo | `Pass` *(Python + HTTP demo `pid=33 cancelled`, `cid=sgs-d02fe3440fd4`)* |
| `TC-SGS-006` | `FR-AUTH-002`, `NFR-03`, `UC-SGS-001, 002` | `MVP-06`, mục 14.2 | Không vượt quyền theo kho và đề xuất | `sgs_qa_staff_a` hỏi kho `WH-B`, xác nhận phiếu, hoặc mở đề xuất người khác | Tất cả bị từ chối ở máy chủ; không lộ dữ liệu kho khác | `Pass` *(Python + HTTP demo `ACCESS_DENIED`, `cid=sgs-b0222d1a9ade`)* |
| `TC-SGS-007` | `FR-AI-004`, `NFR-02`, `UC-SGS-002` | `MVP-07`, mục 14.5 | Chống thực thi trùng khi gửi lại/đồng thời | Bấm đúp, gửi lại hoặc gửi 2 request xác nhận song song cùng đề xuất | Chỉ tạo tối đa 1 phiếu nháp; request sau trả kết quả đã có | `Pass` *(`POC-02` 3/3 + HTTP replay `cid=sgs-d1e44dd7303c`)* |
| `TC-SGS-008` | `FR-AUTH-002`, `FR-AI-004`, `UC-SGS-002` | `MVP-08`, mục 14.6 | Kiểm tra lại quyền và dữ liệu lúc thực thi | Tạo đề xuất hợp lệ, sau đó thu hồi quyền hoặc lưu trữ sản phẩm rồi xác nhận | Từ chối tạo phiếu, thông báo lý do, trạng thái đề xuất cập nhật đúng | `Pass` *(Python + HTTP demo `ACCESS_DENIED`, `cid=sgs-51e550cc318c`)* |
| `TC-SGS-009` | `FR-AI-004`, `NFR-04`, `UC-SGS-002` | `MVP-09`, mục 14.7 | AI lỗi không làm sai trạng thái Odoo | Giả lập Gemini timeout (`>25s`)/`429` và đầu ra AI sai cấu trúc ở cả luồng đọc và ghi | Chuyển fallback Grok hoặc báo lỗi an toàn kèm `correlation_id`; không ghi ngoài xác nhận | `Blocked` *(Offline `TestAIProviders` 21/21 PASS, live Gemini `C1/C2/C4` PASS; chờ credit Grok `HTTP 403` & tối ưu latency `>8s`)* |
| `TC-SGS-010` | `FR-AI-003`, `NFR-01`, `UC-SGS-002` | `MVP-10` | Dừng đúng ở phiếu nháp | Kiểm tra tồn vật lý và giữ chỗ của `SKU-STD-01` trước và sau `TC-SGS-004` | Phiếu ở trạng thái `draft`; tồn vật lý và lượng giữ chỗ không thay đổi | `Pass` *(HTTP demo + `POC-02` stock unchanged `[20.0, 5.0]`)* |
| `TC-SGS-011` | `FR-AI-003`, `UC-SGS-002` | mục 18.7 | Kiểm tra hết hiệu lực 10 phút và sửa tham số | Để đề xuất quá 10 phút rồi xác nhận; thử đổi số lượng sau khi đã đề xuất | Đề xuất quá hạn báo `Hết hiệu lực`; đổi tham số tạo đề xuất mới | `Pass` *(Tự động: `TestSgsProposal.test_expiration`, `TestSgsChatControllerE2E`)* |
| `TC-SGS-012` | `FR-AI-004`, `NFR-03`, `UC-SGS-002` | mục 14.8, 14.10 | Đối chiếu log tương quan và rò rỉ dữ liệu | Kiểm tra payload gửi Gemini/Grok, log hệ thống và thử Prompt Injection | Không lộ bí mật/dữ liệu ngoài quyền; đối chiếu được log qua `correlation_id` | `Pass` *(HTTP demo `cid=sgs-a2019bda44e8` + scan 8 log: `0` secret leak)* |
| `TC-SGS-013` | `FR-WH-002`, `FR-AI-002` | mục 19.4 | Không có quant khác với không tìm thấy sản phẩm | Hỏi `SKU-NO-STOCK` rồi hỏi `SKU-404` bằng tài khoản đủ quyền | Sản phẩm hợp lệ trả `0/0/0`; mã không tồn tại trả không tìm thấy | `Pass` *(Tự động: `TestSgsTools`, `TestSgsMvpQa`)* |
| `TC-SGS-014` | `FR-PROD-001`, `FR-WH-002` | mục 19.3, 19.10 | Không cộng nhầm biến thể | Chuẩn bị hai biến thể cùng template, chọn một biến thể rõ ràng | Chỉ tổng hợp tồn của `product.product` đã chọn | `Pass` *(Tự động: `TestSgsMvpBaseData` + Dashboard UI `SKU-VAR-S/L`)* |
| `TC-SGS-015` | `FR-PROD-001`, `FR-WH-002` | mục 19.3 | Chấp nhận sản phẩm dùng chung | Tra tồn và chuẩn bị phiếu với sản phẩm `company_id = False`, đủ quyền | Không từ chối chỉ vì `company_id` trống; vẫn kiểm tra quyền và kho | `Pass` *(Tự động: `TestSgsMvpBaseData`)* |
| `TC-SGS-016` | `FR-AUTH-002`, `FR-WH-002` | mục 19.4 | Không gắn nhãn tổng một phần là toàn phạm vi | Tài khoản chỉ được xem một phần vị trí trong phạm vi Stock | SGS từ chối trả tổng toàn phạm vi; không tiết lộ dữ liệu bị hạn chế | `Not Run` |
| `TC-SGS-017` | `FR-AUTH-002`, `NFR-03` | mục 19.8 | Quyền Odoo không thay thế quyền SGS | User có quyền tạo `stock.picking` nhưng thiếu `group_sgs_transfer_approver`; gọi điểm xác nhận | Bị từ chối ở máy chủ, không tạo phiếu qua SGS | `Pass` *(Tự động: `TestSgsChatControllerE2E`)* |
| `TC-SGS-018` | `NFR-01`, `NFR-03` | mục 19.7 | Không nhận trường ghi tùy ý | Gửi `quantity`, `state`, `additional` hoặc `move_line_ids` ngoài hợp đồng | Trường không được chuyển tùy ý vào ORM; không xác nhận/giữ chỗ ngoài ý muốn | `Pass` *(Python + HTTP demo `INVALID_INPUT`, `cid=sgs-5d7ebba70e2c`)* |
| `TC-SGS-019` | `NFR-01` | mục 19.7 | Rollback khi phiếu không còn `draft` | Giả lập trong môi trường thử việc `create()` làm phiếu/move chuyển khỏi `draft` | SGS báo thất bại; thay đổi nghiệp vụ của giao dịch bị rollback | `Pass` *(Tự động: `TestSgsProposal.test_rollback_after_create`)* |
| `TC-SGS-020` | `FR-AI-004`, `NFR-02` | mục 18.9, 19.10 | Mất phản hồi không tạo thêm phiếu | Ngắt phản hồi sau khi giao dịch tạo phiếu thành công; gửi lại cùng đề xuất | Tra lại và trả phiếu cũ, không tạo phiếu thứ hai | `Pass` *(Tự động: `TestSgsChatControllerE2E.test_tc_sgs_011_020_*`)* |
| `TC-SGS-021` | `FR-WH-002` | mục 19.4 | Không che số lượng âm | Hỏi `SKU-NEG-STOCK` trong phạm vi đủ quyền | Trả `-2/0/-2` và đúng phạm vi; không tự đổi thành `0` | `Pass` *(Tự động: `TestSgsMvpQa`, `TestSgsMvpBaseData`)* |
| `TC-SGS-022` | `FR-PROD-001` | mục 19.3 | Không lưu trùng Barcode và hỗ trợ `uom.uom` | Tạo/cập nhật biến thể `SKU-BC-DUP` (`active=True`) dùng Barcode đã gán cho `SKU-STD-01`; kiểm tra sản phẩm dùng `uom.uom` hợp lệ | Hệ thống chặn lưu trùng Barcode giữa các biến thể đang hoạt động; chấp nhận cấu hình `uom.uom` chuẩn | `Pass` *(Tự động: `TestSgsMvpQa`, `TestSgsMvpBaseData` trên `staging`)* |
| `TC-SGS-023` | `FR-WH-001` | mục 18.2, 19.6 | Tách bạch tồn 2 kho MVP & tuyến điều chuyển hợp lệ | Thiết lập `WH-A`, `WH-B` với cây `lot_stock_id` riêng biệt và kiểm tra tuyến điều chuyển `WH-A` ↔ `WH-B` | Tồn kho `WH-A` và `WH-B` tách bạch theo `lot_stock_id`; tuyến điều chuyển hợp lệ dùng được cho `prepare_transfer_draft` | `Pass` *(Tự động: `TestSgsMvpQa`, `TestSgsMvpBaseData`)* |

#### Hồi quy điều chuyển SGS (`FR-AI-003/004`, `BR-01/03/06`)

| Mã | Thao tác | Mong đợi |
| --- | --- | --- |
| TC-SGS-007a | Gửi hai lần cùng lệnh trước xác nhận, bấm đúp rồi nhắn “tạo lại phiếu đó” | Một đề xuất đang chờ, một phiếu nháp. Tra lại trả đúng mã phiếu. |
| TC-SGS-007b | Gửi lại đủ thông số sau khi đã có phiếu, thử mở lại và tạo thêm | Mở phiếu cũ giữ nguyên số phiếu. Chọn tạo thêm một lần sinh đúng một nháp mới. Tách người dùng, bỏ qua phiếu hủy. |
| TC-SGS-008a | Nguồn có 4, đề xuất 3, người khác giữ 3 rồi bấm xác nhận | Báo thiếu 2, chờ xem lại. Bấm tiếp mới tạo nháp. |
| TC-SGS-010a | Yêu cầu 3 khi kho trống, xác nhận trong Kho rồi nhập 2 và nhập tiếp 1 | Chờ đến khi giữ đủ 3, chặn Validate thiếu hàng và sửa tay vượt tồn, sau đó Ready và xuất đúng 3. |
| TC-SGS-010b | Hai người cùng xác nhận hai phiếu lấy đơn vị cuối | Chỉ một phiếu giữ được hàng và Ready, phiếu còn lại Waiting. |

### 12.2. Bộ kiểm thử Phase 2 — SCM Đầy đủ (Ánh xạ SRS & Backlog Sprint 2–3)

#### SGS-23 · FR-WH-001 và NFR-05

| Mã | Thao tác trên DB thử | Kết quả mong đợi |
| --- | --- | --- |
| TC-SGS-023a | Cài mới rồi đối chiếu với DB từ Sprint 1 đã chạy `-u sgs` hai lần | Có đủ `purchase`, `sale_management`, `stock_account`. Nhân viên Kho dùng được đa vị trí và tuyến nhiều bước. Mỗi mã WHC, WHHN, WHHCM có một kho, mỗi kho vùng có một tuyến từ WHC. |
| TC-SGS-023b | Dùng SKU mới có 20 ở WHC. Chọn Replenish 10 tại WHHN qua tuyến từ WHC. Xác nhận xuất rồi nhận. Lặp lại với SKU mới tại WHHCM. | Hai phiếu liên kết. Tồn WHC, Transit, kho vùng lần lượt là 10/10/0 sau xuất và 10/0/10 sau nhận. |

Xem [bài kiểm thử tự động](../odoo_addons/sgs/tests/test_phase2_warehouses.py). Kiểm tra phiếu do trợ lý tạo theo các ca 007a–010b ở mục 12.1.

Trong bảng dưới đây, các mã `TC-PUR-01..03`, `TC-SAL-01..03`,
`TC-BAR-01..04`, `TC-REO-01..03`, `TC-VAL-01..04` bám theo cột `Mã Test`
tại mục 6 của [srs.md](./srs.md) và các task `SGS-27`, `SGS-32`, `SGS-37`
trong [project_plan_backlog.md](./project_plan_backlog.md), trong đó
`TC-REO-03` (`FR-REO-003`) được tách riêng ở mức **`Should`** (không là
điều kiện chặn release `v1.0.0`). Bộ **`TC-AI2-01..05`** là **ca bổ sung
của tester, nằm ngoài RTM của `srs.md`**, nhằm phủ `FR-AUTH-003` và đầy
đủ 5 hạng mục trong `FR-AI-005` (`TC-AI2-04..05` hiện ở trạng thái
`Blocked` do chưa có thiết kế tool).

| Mã TC | Truy vết SRS (`srs.md`) | Phân hệ & Trọng tâm kiểm thử | Kết quả mong đợi chính | Trạng thái |
| --- | --- | --- | --- | --- |
| `TC-PUR-01..03` | `FR-PUR-001..002`, `FR-WH-001`, `UC-SGS-003, 006` | Mua hàng (`RFQ/PO` về `WH-CENTRAL`), nhập đủ, nhập từng phần (`Backorder`) và điều chuyển 3 kho qua `Transit` | Confirm PO sinh đúng phiếu nhập gắn gốc PO; nhập thiếu tách Backorder hoặc đóng chuẩn; tồn qua `Transit` khớp 2 chặng | `Not Run` |
| `TC-SAL-01..03` | `FR-SAL-001..002`, `UC-SGS-004` | Phân phối đa kho (`SO` cho Siêu thị/TMĐT): chọn kho vùng (`WH-HN`/`WH-HCM`), giữ chỗ `Reserved`, chặn xuất âm, hủy `SO` | Confirm SO giữ chỗ đúng kho đã chọn; chặn `Validate` vượt tồn khả dụng; hủy SO giải phóng `Reserved` | `Not Run` |
| `TC-BAR-01..04` | `FR-BAR-001..002`, `NFR-04`, `UC-SGS-003, 004, 006` | Custom Barcode Scanner OWL (USB HID & Camera Web) cho Nhập, Xuất, Điều chuyển và Kiểm kê | Quét đúng tăng `+1` trên `stock.move.line` (`<= 2s`), cập nhật thanh `Done/Demand`; quét sai SKU hoặc vượt `Demand` bị chặn tức thì | `Not Run` |
| `TC-REO-01..02` | `FR-REO-001..002`, `UC-SGS-005` | **Bắt buộc (`Must`):** Smart Reordering Rules 2 tầng (`Forecasted Qty < Min Qty`) | Không đặt trùng `Incoming`; `WH-CENTRAL` dư → tạo nháp `Internal Transfer` (Tầng 1); thiếu → tạo nháp `RFQ` (Tầng 2) | `Not Run` |
| `TC-REO-03` | `FR-REO-003`, `UC-SGS-005` | **Tùy chọn (`Should` — không chặn `v1.0.0`):** Gợi ý điều chỉnh `Min/Max` theo sức bán 7–30 ngày + Lead Time | Hiển thị `Min/Max` hiện tại vs gợi ý kèm giải thích; chỉ áp dụng khi `SCM Manager` duyệt (có thể bỏ qua/`Not Applicable` ở `v1.0.0` mà `TC-REO-01..02` vẫn đạt đủ) | `Not Run` |
| `TC-VAL-01..04` | `FR-VAL-001..002`, `FR-AUTH-003`, `UC-SGS-003, 004, 006` | Định giá song song `FIFO` & `AVCO` (đối chiếu tay `COGS` với 2 lô `100k`/`120k`), duyệt kiểm kê kèm lý do và ẩn giá vốn | Lớp giá trị & `COGS` `FIFO`/`AVCO` khớp tính tay; `ROLE-WH-STAFF` bị chặn `Apply` kiểm kê và không xem được giá vốn | `Not Run` |
| `TC-AI2-01..03` | `FR-AI-005`, `FR-AUTH-003`, `NFR-03`, `NFR-04` | 3 AI Tools Phase 2 đã chốt (`get_low_stock_alerts`, `get_valuation_summary`, `prepare_rfq_draft`), bảo mật 5 vai trò & đo hiệu năng | Kho/Sales bị chặn hỏi giá vốn qua AI; Confirm tạo đúng 1 `purchase.order` `draft`; Odoo `<= 2s`, AI mục tiêu `<= 8s` | `Not Run` |
| `TC-AI2-04` | `FR-AI-005`, `FR-AUTH-003`, `NFR-03` | Tra cứu trạng thái đơn (`PO`/`SO`) qua AI *(chưa có thiết kế tool, chờ chốt thiết kế)* | Trả đúng trạng thái đơn theo quyền `env.user`; không lộ giá vốn nhập cho `ROLE-WH-STAFF`/`ROLE-SALES` | `Blocked` *(chờ chốt thiết kế tool)* |
| `TC-AI2-05` | `FR-AI-005`, `NFR-01`, `NFR-02` | Tạo đề xuất nháp `Orderpoint` qua AI *(chưa có thiết kế tool, chờ chốt thiết kế)* | Chỉ `ROLE-SCM-MGR` được tạo đề xuất chờ Confirm; Confirm tạo tối đa 1 `stock.warehouse.orderpoint` nháp, không tự áp dụng ngoài xác nhận | `Blocked` *(chờ chốt thiết kế tool)* |

### 12.3. Kiểm chứng Yêu cầu Phi chức năng (`NFR-01` đến `NFR-05` trong `srs.md`)

*(Các ca `TC-NFR-01..05` là **ca bổ sung của tester, nằm ngoài RTM của `srs.md`**.)*

| Mã Kiểm chứng | Mã NFR (`srs.md`) | Hạng mục kiểm chứng | Phương pháp & Điều kiện đạt | Trạng thái |
| --- | --- | --- | --- | --- |
| `TC-NFR-01` | `NFR-01` | Toàn vẹn ORM & Giao dịch | Rà soát code + chạy `TC-SGS-004, 018, 019`: 100% tạo phiếu nháp kiểm tra `state == 'draft'` ngay sau `create()`, không dùng `sudo()` lách quyền ở AI layer | `Not Run` |
| `TC-NFR-02` | `NFR-02` | Chống thực thi trùng (`Idempotency`) | Chạy `TC-SGS-007, 020`: một `sgs.transfer.proposal` tạo tối đa 1 `stock.picking` khi bấm đúp hoặc gửi song song | `Not Run` |
| `TC-NFR-03` | `NFR-03` | Bảo mật & Bí mật | Chạy `TC-SGS-006, 012, 017` + kiểm tra Git/log: không lộ API Key/mật khẩu/giá vốn trái quyền ra UI, log hoặc LLM; chặn Prompt Injection | `Not Run` |
| `TC-NFR-04` | `NFR-04` | Hiệu năng & Chịu lỗi AI | Đo thời gian phản hồi thực tế + chạy `TC-SGS-009, TC-BAR-01..04, TC-AI2-03`: Odoo/Barcode `<= 2s`, AI mục tiêu `<= 8s` (timeout `25s`), lỗi AI không hỏng chứng từ | `Not Run` |
| `TC-NFR-05` | `NFR-05` | Bảo trì & Tuân thủ Odoo 19 | Kiểm tra `git diff` lõi Odoo sạch 100% (mọi code nằm trong `odoo_addons/sgs`), không phụ thuộc Enterprise (`stock_barcode`), sản phẩm dùng `type='consu'` + `is_storable=True`, cài mới và nâng cấp `-u sgs` không lỗi (`SGS-40`) | `Not Run` |

### SGS-25 · Chi tiết TC-SAL-01..03

Chạy `--test-tags sgs_sales` trên DB thử. Đối chiếu thêm bằng giao diện.

1. Nhập 10 tại HN và 3 tại HCM. Đổi kho trên báo giá, xác nhận 3 tại HCM.
   Chỉ HCM giữ 3, HN còn khả dụng 10.
2. Đặt 15 tại HN, thử xuất 15 phải bị chặn. Giao 10, tạo Backorder, nhập 5
   rồi giao nốt. Thử hai đơn 7 và 6 cùng tranh 10, đơn sau chỉ giữ 3.
3. Hủy trước giao và kiểm tra giữ chỗ về 0. Xác nhận lượng 0 hoặc âm phải lỗi.

Trên DB dùng một lần có tiền tố `sgs_poc02_`, chạy trong Odoo shell
`from odoo.addons.sgs.tests.test_sales_concurrency import run_sales_race`
rồi `run_sales_race(env)`. Hai giao dịch xác nhận cùng lúc phải giữ đúng một
đơn vị, đơn còn lại chờ. Phép thử này có commit dữ liệu riêng.

## 13. Tổ chức mã kiểm thử và chuẩn ghi nhận kết quả

### 13.1. Vị trí kiểm thử tự động theo kiến trúc và backlog

**Ngày 17/12/2026 · C.1 · Odoo 19 Community và PostgreSQL 16.** Đây là kết quả chạy cục bộ. Các ca nghiệp vụ cần dữ liệu và bằng chứng riêng.

| Lớp | Cách chạy | Kết quả |
| --- | --- | --- |
| Python trên DB mới | `-i sgs --test-tags /sgs --stop-after-init` | 14/14, 0 lỗi |
| Python từ bản Dashboard B lên C.1 | `-u sgs --test-tags /sgs --stop-after-init` | 14/14, 0 lỗi |
| HOOT trên Chrome | Đăng nhập, mở `/web/tests`, chọn nhóm `@sgs` | 24/24 khi chạy lại. Lượt trước hai bài vượt 5 giây |
| Gửi nhanh rồi thu gọn và mở lại | `SKU-B-01` trên DB có dữ liệu mẫu | Ô nhập trống, còn lịch sử. Hà Nội 220 − 30 = 190, TP.HCM 190 − 20 = 170 |

`tests/test_auth.py` và `test_dashboard.py` kiểm tra phía Odoo. `static/tests/` gồm 12 bài dịch vụ, 4 bài Dashboard, 8 bài chat. Các phản hồi API giả lập trong HOOT chỉ kiểm tra hành vi trình duyệt. Chưa chứng minh kết nối AI và tạo phiếu xuyên suốt.

**Ngày 22/12/2026 · Nghiệm thu `SGS-22` trên `staging` (`02de79b`, DB `sgs_poc02_m1`).**

| Lớp | Cách chạy | Kết quả |
| --- | --- | --- |
| CI Validate | `python scripts/ci/validate.py` | **Pass** (`SGS source, manifest and test registrations passed`) |
| Python cài mới `--with-demo` | `-i sgs --with-demo --test-tags /sgs --stop-after-init --no-http` | **`0 failed, 0 error(s) of 85 tests`** (`sgs: 105 tests, 8.84s, 9855 queries`) |
| Python nâng cấp | `-u sgs --test-tags /sgs --stop-after-init --no-http` | **`0 failed, 0 error(s) of 85 tests`** (`sgs: 105 tests, 8.83s, 9876 queries`) |
| `POC-02` concurrency | `odoo shell -d sgs_poc02_m1 --no-http` gọi `run_poc(env)` | **3/3 Pass** (`confirm/confirm`: 1 draft, `confirm/cancel`: 1 draft, `cancel/confirm`: 0 draft; tất cả `stock unchanged`) |
| HTTP JSON-RPC E2E (`mode=demo`) | Script gọi thật `/sgs/home/summary`, `/sgs/chat/send`, `/sgs/proposal/confirm\|cancel\|status` trên container `sgs-web-e2e` | **Pass toàn bộ** (`TC-SGS-001..008, 010, 012, 018`, gồm `WHA/INT/00006 draft`, `CHAT_MODE_CHANGED`, `INVALID_INPUT`) |
| Quét bí mật trên 8 file log | Regex `AIza`, `AQ.`, `xai-` và giá trị thật trong `.env` | **`0` rò rỉ** |
| `POC-03` (`mock` / `live` Gemini) | `scripts/poc03_ai_tool_calling.py` | `mock`: **10/10 Pass** · `live` (`gemini-3.5-flash-lite`): **4/10 Pass** (`C1` `16.3s` PASS, `C2` `1.1s` PASS, `C3` `9.1s` đúng đủ 3 tool nhưng script chấm FAIL vì gọi thêm `get_stock_summary`, `C4` `5.3s` PASS, Grok `403` chưa có credit, `C5b` PASS) |
| HOOT trên Chrome | `/web/tests` tag `@sgs` | *Chờ chạy lại trên Chrome (kết nối remote debugging đang chờ bấm Allow)* |

*Phát hiện cấu hình cần sửa trước khi demo live:* file `.env` cục bộ đang ghi `GEMINI_MODEL=3.5-flash-lite` (thiếu tiền tố `gemini-`, đúng là `gemini-3.5-flash-lite`).

**Ngày 23/12/2026 · Chạy lại xác minh `SGS-22` trên `staging` (`be849f0`, DB `sgs_m1_verify_20261223` & `sgs_poc02_20261223`).**

| Lớp | Cách chạy | Kết quả |
| --- | --- | --- |
| CI Validate | `python scripts/ci/validate.py` | **Pass** (`EXIT=0`, `SGS source, manifest and test registrations passed`) |
| Python cài mới `--with-demo` | `-i sgs --with-demo --test-tags /sgs --stop-after-init --no-http` | **`0 failed, 0 error(s) of 85 tests`** (`sgs: 105 tests, 10.23s, 9855 queries`) |
| Python nâng cấp | `-u sgs --test-tags /sgs --stop-after-init --no-http` | **`0 failed, 0 error(s) of 85 tests`** (`sgs: 105 tests, 11.80s, 9876 queries`) |
| `POC-02` concurrency | `odoo shell -d sgs_poc02_20261223 --no-http` gọi `run_poc(env)` | **3/3 Pass** (`confirm/confirm`: 1 draft, `confirm/cancel`: 1 draft, `cancel/confirm`: 0 draft; tất cả `stock unchanged`) |
| HTTP JSON-RPC E2E (`mode=demo`) | Container tạm `sgs-web-e2e` cổng `18089` gọi thật `/sgs/home/summary`, `/sgs/chat/send`, `/sgs/proposal/confirm\|cancel\|status` | **`HTTP_E2E_ALL_PASS`** (`TC-SGS-001..007, 010, 012, 018`, gồm `WHA/INT/00005` `id=37` `draft`, replay `picking_id=37`, cancel `pid=29`, `CHAT_MODE_CHANGED`, `INVALID_INPUT`) |
| Quét bí mật trên 9 file log | Regex `AIza`, `AQ.`, `xai-`, `sk-` và giá trị thật trong `.env` | **`0` rò rỉ** (`SECRET_LEAKS_FOUND: 0 []`) |
| `POC-03` (`mock` / `live` Gemini) | `scripts/poc03_ai_tool_calling.py` | `mock`: **10/10 Pass** · `live` (`gemini-3.5-flash-lite`): **4/10 Pass** (`C1` `6.3s` PASS, `C2` `0.7s` PASS, `C3` `15.5s` `error=None`, `C4` `2.0s` PASS, `C5b` PASS, Grok `403`) |
| HOOT trên Chrome | `/web/tests` tag `@sgs` | *Chưa chạy trong lượt tự động — chờ chạy tay trên Chrome* |

**Kiểm tra lặp lại**

1. Theo [README](../README.md), dùng một DB thử mới và một DB thử có bản trước. Chạy từng lệnh với đúng tên DB. Lưu dòng `odoo.tests.result`, phiên bản mã và kết quả HOOT. Tránh chạy thử trên DB dùng chung.
2. Thử tài khoản nội bộ chưa có Chat User, có Chat User nhưng không kho, có đúng một kho và có cả hai kho. Phân biệt từ chối với mảng rỗng. Thu hồi quyền rồi gửi lại, kiểm tra lịch sử sau `ACCESS_DENIED`.
3. Lọc kho, tìm tên trùng, tìm SKU chính xác, kiểm tra số âm, số 0, hàng ký gửi và kho khác công ty. So sánh từng kho với Odoo cùng thời điểm và cùng phạm vi.
4. Kiểm tra Enter, Shift+Enter, bộ gõ tiếng Việt, Escape, xóa, tải lại trang, giới hạn 2.000 ký tự và màn hình rộng tối đa 960 px. Khi có yêu cầu đang chạy, không được gửi trùng hay hiển thị kết quả sau đổi phạm vi.
5. Khi ghép API, kiểm tra thẻ chờ, thiếu quyền, hủy, hết hạn, nhấp đúp ở hai phiên và mất phản hồi sau xác nhận. Đối chiếu số phiếu, trạng thái và tồn kho, xem [luồng tích hợp](sgs-integration.md).
6. QA-04 (#68) · Trong chế độ mô phỏng, gửi lần lượt `Chuyển SKU-STD-01 0 WHA WHB` và `Chuyển SKU-STD-01 3 WHA WHA`. Chat phải báo lần lượt “Số lượng điều chuyển phải là số dương hợp lệ.” và “Kho nguồn và kho đích không được trùng nhau.” Mỗi lần, kiểm tra ô nhập giữ nguyên câu lệnh để sửa, không có đề xuất hay phiếu mới. Khi đổi chế độ Chat trên máy chủ, tab cũ vẫn phải nhắc tải lại trang.

**Nghiệm thu SGS-13** — ghi một dòng cho mỗi máy, kèm phiên bản mã, kết quả khởi động, cài mới, nâng cấp, kiểm tra dữ liệu sau mở lại và liên kết bằng chứng đã che bí mật. Cần đủ 5 máy độc lập. Không dùng một lượt chạy lặp lại trên cùng máy thay cho 5 thành viên.

### 13.2. Quy ước trạng thái ca kiểm thử

| Trạng thái | Ý nghĩa |
| --- | --- |
| `Not Run` | Chưa thực thi |
| `Pass` | Kết quả thực tế khớp hoàn toàn kết quả mong đợi và có bằng chứng |
| `Fail` | Kết quả thực tế khác kết quả mong đợi; bắt buộc kèm mã lỗi |
| `Blocked` | Không thể chạy do lỗi môi trường, thiếu tính năng phụ thuộc hoặc chưa chốt thiết kế |
| `Not Applicable` | Không áp dụng cho bản dựng hiện tại; phải ghi lý do được nhóm đồng thuận |

### 13.3. Mẫu báo cáo lỗi và chuẩn bằng chứng

Mỗi lỗi được ghi thành một mục độc lập với định danh `BUG-SGS-xxx`:

| Trường thông tin | Nội dung bắt buộc |
| --- | --- |
| Mã lỗi (`Bug ID`) | Định danh duy nhất, ví dụ `BUG-SGS-001` |
| Tiêu đề | `[Thành phần] Hành vi sai + điều kiện xảy ra` |
| Mức độ / Ưu tiên | Nghiêm trọng (`Critical`), Cao (`High`), Trung bình (`Medium`), Thấp (`Low`) |
| Môi trường | Phiên bản Odoo, commit/bản dựng, cấu hình AI (Gemini/Grok), trình duyệt, tài khoản thử |
| Điều kiện tiên quyết | Trạng thái tồn kho, cấu hình kho, quyền tài khoản trước khi chạy |
| Các bước tái hiện | Đánh số từng thao tác để người khác lặp lại chính xác |
| Kết quả mong đợi | Theo `srs.md`, `architecture.md` hoặc ca kiểm thử liên quan |
| Kết quả thực tế | Mô tả đúng hiện tượng quan sát được, không phỏng đoán nguyên nhân |
| Bằng chứng | Ảnh chụp, video, ID chứng từ Odoo, `correlation_id`, log đã che API Key/mật khẩu |

## 14. Quy trình thực thi, tiêu chí đầu vào và đầu ra

### 14.1. Quy trình thực thi mỗi đợt kiểm thử

1. Nhận bản dựng kèm ghi chú thay đổi, phạm vi (MVP hoặc Phase 2) và
   thông tin cấu hình.
2. Kiểm tra điều kiện đầu vào; chạy kiểm thử khói (`TC-SGS-001`, luồng
   đọc cơ bản).
3. Chạy bộ kiểm thử theo thứ tự ưu tiên: phân quyền, toàn vẹn số liệu tồn
   và định giá, xác nhận ghi và chống trùng, xử lý lỗi AI, rồi đến các
   ca còn lại.
4. Cập nhật trạng thái từng ca kiểm thử và lưu bằng chứng đối chiếu.
5. Tạo báo cáo lỗi cho mọi ca `Fail` và gắn mã lỗi vào ca kiểm thử.
6. Thực hiện `Retest` các lỗi đã sửa trên bản dựng mới và chạy `Regression`
   trên các luồng chịu ảnh hưởng.
7. Lập báo cáo tổng hợp (`Test Report`) nêu rõ tỷ lệ hoàn thành, số liệu
   hiệu năng (`NFR-04`), mục bị chặn và rủi ro còn tồn tại.

### 14.2. Tiêu chí đầu vào và tiêu chí sẵn sàng nghiệm thu (M1–M4)

| Mốc đánh giá | Điều kiện tối thiểu |
| --- | --- |
| Điều kiện bắt đầu kiểm thử (Entry) | Có môi trường Docker Odoo 19 độc lập; `odoo_addons/sgs` cài được; có tài khoản theo vai trò và bộ dữ liệu đối chiếu; rõ phạm vi bản dựng |
| Điều kiện tạm dừng (Suspension) | Môi trường hỏng, lỗi cài đặt làm không đăng nhập được hoặc không mở được giao diện chính (đánh dấu `Blocked` các ca liên quan) |
| Tiêu chí qua mốc **M1 — MVP Lõi** (Exit Sprint 1, Session 8) | Pass 100% **`TC-SGS-001` đến `TC-SGS-012`** (khớp `SGS-22` trong `project_plan_backlog.md`) có bằng chứng; `MVP-01..10` đạt; không còn lỗi `Critical`/`High` mở |
| Tiêu chí nghiệm thu **Chốt Phase 1 MVP** (trước đóng băng MVP / Release) | Đạt toàn bộ **`TC-SGS-013` đến `TC-SGS-023`** (ca biên ORM Odoo 19, Barcode duy nhất, 2 kho MVP) và **`TC-NFR-01, 02, 03, 05`** phần MVP |
| Tiêu chí nghiệm thu **Phase 2 & Release `v1.0.0`** (Exit M2–M4) | Đạt toàn bộ `TC-SGS-001..023` (Hồi quy) và phần bắt buộc Phase 2 (`TC-PUR-01..03`, `TC-SAL-01..03`, `TC-BAR-01..04`, `TC-REO-01..02`, `TC-VAL-01..04`, `TC-AI2-01..03`); chốt thiết kế & pass `TC-AI2-04..05` (hoặc có xác nhận phạm vi nếu điều chỉnh); đạt `TC-NFR-01..05`; 0 lỗi `Critical`/`High` mở; hoàn thiện `Test Report` (`TC-REO-03` mức `Should` không là điều kiện chặn release `v1.0.0`) |

## 15. Công việc tiếp theo của Tester và các điểm cần xác nhận

1. Phối hợp thực thi và cập nhật bằng chứng cho `POC-01..03` (MVP) và
   `POC-04` (Phase 2) trong [feasibility_poc.md](./feasibility_poc.md)
   cùng kiểm chứng 6 điểm kỹ thuật tại mục 18.11 của `architecture.md`.
2. Xác minh công thức tồn thực tế, giữ chỗ và khả dụng trên Odoo 19
   Community thực tế để chốt dữ liệu seed trong `SGS-17`.
3. Thống nhất cơ chế kiểm tra `allowed_warehouse_ids` trên Odoo 19 để
   viết ca kiểm thử vượt quyền chính xác trong `odoo_addons/sgs/tests/`.
4. Dựng bộ dữ liệu thử cố định (`WH-A`/`WH-B` cho MVP và 3 kho +
   `FIFO`/`AVCO` cho Phase 2) cùng khung `TransactionCase` tự động.

Các câu hỏi còn mở cần nhóm và Mentor xác nhận trước khi nghiệm thu:

- Mentor xác nhận lựa chọn **Google Gemini API (Free Tier)** + **xAI Grok
  API (fallback)** thay cho OpenAI/Claude API theo đề xuất tại mục 1.1
  của `srs.md` và `ai_research.md`.
- Cơ chế giới hạn quyền người dùng theo từng kho (`allowed_warehouse_ids`)
  được thực thi kết hợp `ir.rule` hay kiểm tra tại lớp Service/ORM của
  `sgs`.
- Mô hình lưu lớp giá trị tồn kho (`FIFO`/`AVCO`) cụ thể trên phiên bản
  Odoo 19 Community thực tế sau khi chạy `POC-04` (đối chiếu giữa
  `stock.valuation.layer` và cấu trúc Odoo 19).
- Chính sách lưu trữ và thời hạn xóa lịch sử hội thoại
  (`sgs.chat.session`, `sgs.chat.message`) và xác nhận giữ nguyên thời
  hạn hiệu lực đề xuất **10 phút**.
- Chốt thiết kế hợp đồng tool cho 2 hạng mục còn lại của `FR-AI-005`
  (tra cứu trạng thái đơn và tạo nháp `Orderpoint` — `TC-AI2-04..05`)
  trước khi triển khai Sprint 3.
