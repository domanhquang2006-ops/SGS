# SGS — Tài liệu Đặc tả Yêu cầu Phần mềm (SRS)

> **Mã tài liệu:** SDLC-SRS-SGS-2026-V1.2  
> **Phiên bản:** 1.2 (Đồng bộ hoàn chỉnh theo tên dự án **`SGS`**, `architecture.md` và `tester.md`)  
> **Owner:** Role 2 — Business Analysis & SRS *(xem [README.md](../README.md))*  
> **Quy chuẩn tham chiếu:** IEEE Std 830-1998 / ISO/IEC/IEEE 29148:2018 & Bộ hướng dẫn D3 AntKing × ITC  
> **Tài liệu liên kết:**  
> - [Đối chiếu triển khai C.1](sgs-integration.md) — đã có tra cứu mã và tên qua Dashboard. Yêu cầu AI, thẻ xác nhận và liên kết phiếu vẫn cần nghiệm thu tích hợp.
> - Tổng quan bài toán: [project_brief.md](./project_brief.md)  
> - Phân tích nghiệp vụ & Swimlane: [business_analysis.md](./business_analysis.md)  
> - Kiến trúc, thiết kế AI & kiểm chứng Odoo 19: [architecture.md](./architecture.md)  
> - Kế hoạch kiểm thử & tiêu chí QA: [tester.md](./tester.md)  
> - Nghiên cứu mở rộng, POC & Kế hoạch Session 5–19: [odoo_research.md](./odoo_research.md) · [ai_research.md](./ai_research.md) · [feasibility_poc.md](./feasibility_poc.md) · [project_plan_backlog.md](./project_plan_backlog.md)

---

## 1. Giới thiệu Tổng quan (Introduction)

### 1.1. Mục đích & Chiến lược 2 Giai đoạn
Tài liệu SRS đặc tả các yêu cầu chức năng, phi chức năng, tác nhân, Use Cases, hợp đồng công cụ AI, dữ liệu và ma trận truy vết (RTM) cho dự án **SGS** — Hệ thống Quản lý Chuỗi cung ứng (SCM) và Kho vận Thông minh theo mô hình Tổng kho Phân phối cho Siêu thị, Chuỗi bán lẻ và Kênh Thương mại điện tử, phát triển dưới dạng custom addon **`odoo_addons/sgs`** trên **Odoo 19 Community (Python 3.x)** kết hợp **AI Chatbot**.

Để vừa bảo đảm kiểm soát rủi ro kỹ thuật chặt chẽ theo [architecture.md](./architecture.md) và [tester.md](./tester.md), vừa đáp ứng đầy đủ phạm vi đề tài đã chọn, hệ thống được chia làm **2 giai đoạn phát triển liên hoàn**:
1. **Phase 1 — MVP Lõi (`MVP-01..MVP-10`):** Tập trung chứng minh nền tảng `sgs` cài đặt được trên Odoo 19 Community, kết nối AI Chatbot (`Google Gemini API` / `xAI Grok API`) tra cứu tồn kho theo quyền (`find_products`, `get_stock_summary`) và lập phiếu điều chuyển nháp có xác nhận (`prepare_transfer_draft` → `sgs.transfer.proposal` → `stock.picking` trạng thái `draft`).
2. **Phase 2 — Mở rộng SCM Đầy đủ (Đề tài mục tiêu):** Mở rộng lên 3 kho (`WH-CENTRAL`, `WH-HN`, `WH-HCM` + `Transit`), **Mua hàng (`Purchase`)**, **Phân phối đa kho (`Sales`)**, **Quét mã vạch (`Custom Barcode Community`)**, **Định giá tồn kho (`FIFO` / `AVCO`)** và **Tái đặt hàng thông minh 2 tầng (`Reordering Rules`)**.

> **Lưu ý về AI Provider (Slide 7):** Để tối ưu chi phí cho nhóm sinh viên thay cho OpenAI/Claude, nhóm lựa chọn **Google Gemini API (Free Tier)** làm provider chính và **xAI Grok API** (qua OpenAI-compatible SDK) làm phương án dự phòng; nội dung này được báo cáo xác nhận với Mentor khi nộp D3.

### 1.2. Thuật ngữ cốt lõi

| Thuật ngữ | Diễn giải |
| :--- | :--- |
| **SGS** | Tên dự án và custom addon Odoo (`odoo_addons/sgs`) của nhóm. |
| **SCM** | Supply Chain Management – Quản lý chuỗi cung ứng (Mua hàng – Kho vận – Phân phối/Bán hàng). |
| **SKU / Barcode** | Stock Keeping Unit / Mã vạch định danh biến thể sản phẩm (`product.product`). |
| **on_hand_qty / reserved_qty / unreserved_qty** | Tồn thực tế / Tồn đã giữ chỗ / Tồn khả dụng chưa giữ chỗ (`= on_hand_qty - reserved_qty`) tại vị trí Stock và các vị trí con (định nghĩa tại mục 19.4 `architecture.md`). |
| **Forecasted Qty** | Tồn dự báo (`= On Hand - Outgoing + Incoming`), căn cứ kích hoạt Reordering Rules. |
| **FIFO / AVCO** | First-In, First-Out (Nhập trước xuất trước) / Average Cost (Giá bình quân gia quyền). |
| **COGS** | Cost of Goods Sold – Giá vốn hàng bán ghi nhận khi xuất kho giao đối tác. |
| **RFQ / PO** | Request for Quotation / Purchase Order (Đơn mua hàng **đầu vào** — công ty đặt mua từ Công ty sản xuất / NCC). |
| **SO (Sale Order)** | Đơn bán hàng / phân phối **đầu ra** — đơn Siêu thị, Chuỗi bán lẻ hoặc Kênh TMĐT đặt nhập hàng từ kho của mình. |
| **Human-in-the-loop** | Nguyên tắc AI chỉ tạo đề xuất (`sgs.transfer.proposal` / nháp); người dùng phải xác nhận trên giao diện trước khi ghi vào Odoo. |

### 1.3. Scope List — Phạm vi Sản phẩm theo Nhóm Chức năng (In Scope / Out of Scope)
Bảng dưới đây định nghĩa toàn bộ phạm vi sản phẩm dự kiến bàn giao và các hạng mục loại trừ cho khóa học 7 tuần (nhất quán với 12 Epics và 4 Sprint trên Jira):

| Functional Group | Feature | Description | Scope | Priority |
| :--- | :--- | :--- | :--- | :---: |
| **1. Hạ tầng & Đóng gói** (`EPIC-INFRA`) | Môi trường Docker Odoo 19 & Addon `sgs` | Dựng Docker Compose (Odoo 19 Community + PostgreSQL) và đóng gói custom module `odoo_addons/sgs` cài mới/upgrade sạch. | **In Scope (MVP)** | High |
| **2. Xác thực & Phân quyền** (`EPIC-AUTH`) | Phân quyền theo kho & 5 vai trò | Kiểm soát truy cập theo `allowed_warehouse_ids` trên `env.user`; tách 5 vai trò (`Admin`, `SCM`, `Purchase`, `Sales`, `WH`) và ẩn giá vốn với Kho/Sales. | **In Scope (MVP & Phase 2)** | High |
| **3. Sản phẩm & Đa kho** (`EPIC-PRODUCT`, `EPIC-WH`) | Quản lý SKU/Barcode & Đa kho | Quản lý sản phẩm lưu kho (`consu` + `is_storable=True`, unique Barcode); tách bạch 2 kho MVP (`WH-A`, `WH-B`) và mở rộng 3 kho (`WH-CENTRAL`, `WH-HN`, `WH-HCM`) + `Transit`. | **In Scope (MVP & Phase 2)** | High |
| **4. Trợ lý AI Chatbot** (`EPIC-AI`) | Chat UI OWL & Tra cứu tồn kho | Khung chat tích hợp trong Odoo Backend (Gemini chính, Grok fallback); gọi `find_products`, `get_stock_summary` theo quyền `env.user`, hỏi lại khi mơ hồ. | **In Scope (MVP)** | High |
| **4. Trợ lý AI Chatbot** (`EPIC-AI`) | Đề xuất điều chuyển nháp có xác nhận | Gọi `prepare_transfer_draft` tạo `sgs.transfer.proposal` (TTL 10 phút, chống trùng); chỉ tạo `stock.picking` trạng thái `draft` sau khi người dùng bấm Xác nhận. | **In Scope (MVP)** | High |
| **4. Trợ lý AI Chatbot** (`EPIC-AI`) | AI Tools Phase 2 (Cảnh báo, Giá vốn, RFQ) | Hỏi cảnh báo thiếu hàng, tra cứu giá vốn (theo quyền Manager/Purchase) và đề xuất tạo nháp `RFQ` có bước xác nhận. | **In Scope (Phase 2)** | Medium |
| **5. Mua hàng Đầu vào** (`EPIC-PURCHASE`) | Quản lý NCC, RFQ/PO & Nhập từng phần | Lập `RFQ/PO` nhập hàng từ NCC về `WH-CENTRAL`; Confirm PO sinh phiếu nhập kho; hỗ trợ nhập đủ và tách `Backorder`. | **In Scope (Phase 2)** | High |
| **6. Phân phối Đa kho** (`EPIC-SALES`) | Lập SO đa kho & Chặn xuất âm | Chọn kho vùng còn tồn khả dụng khi tạo `SO` cho Siêu thị/TMĐT; giữ chỗ `Reserved` khi Confirm và chặn `Validate` vượt tồn khả dụng. | **In Scope (Phase 2)** | High |
| **7. Định giá & Kiểm kê** (`EPIC-VALUATION`) | Định giá FIFO/AVCO & Kiểm kê có duyệt | Cấu hình song song `FIFO` và `AVCO` theo `product.category`, ghi nhận `COGS`; khóa nút `Apply` kiểm kê chỉ cho `SCM Manager` kèm lý do bắt buộc. | **In Scope (Phase 2)** | High |
| **8. Quét Mã vạch** (`EPIC-BARCODE`) | Custom Barcode Scanner Community | Màn hình OWL hỗ trợ máy quét USB HID & Camera Web cho Nhập, Xuất, Điều chuyển, Kiểm kê; chặn sai SKU hoặc quét vượt `Demand`. | **In Scope (Phase 2)** | High |
| **9. Tái đặt hàng Thông minh** (`EPIC-REORDER`) | Smart Reordering Rules 2 tầng | Tính theo `Forecasted Qty`; ưu tiên tạo nháp Điều chuyển từ `WH-CENTRAL` (Tầng 1) trước khi tạo nháp `RFQ` mua NCC (Tầng 2). | **In Scope (Phase 2)** | High |
| **9. Tái đặt hàng Thông minh** (`EPIC-REORDER`) | Gợi ý điều chỉnh Min/Max động | Đề xuất `Min/Max` dựa trên tốc độ bán 7–30 ngày và Lead Time; chỉ áp dụng khi `SCM Manager` duyệt. | **In Scope (Phase 2)** | Medium |
| **10. Kiểm thử & Bàn giao** (`EPIC-QA`, `EPIC-DELIVERY`) | Bộ test MVP/Phase 2 & Tài liệu bàn giao | Thực thi `TC-SGS-001..012`, test Phase 2, Regression/Security; bàn giao `Test Report`, `User Guide`, `Known Issues`, `Release Notes` & Live Demo. | **In Scope (MVP & Phase 2)** | High |
| **11. Nâng cao ngoài khóa học** | Dự báo AI ML (`Prophet/XGBoost`), `Vector DB/RAG`, `Isolation Forest` | Các mô hình dự báo chuỗi thời gian, RAG tài liệu và phát hiện bất thường nêu ở PDF tham khảo gốc. | **Out of Scope** | Low |
| **11. Nâng cao ngoài khóa học** | Tích hợp hệ thống ngoài (`API TMĐT/ERP`, `GPS/3PL`, `MRP/BOM`) | Kết nối API sàn TMĐT/ERP Siêu thị thật, theo dõi vận chuyển GPS/3PL, sản xuất MRP/BOM, `Celery/Redis`, `PostgreSQL Read Replica`. | **Out of Scope** | Low |
| **11. Nâng cao ngoài khóa học** | AI tự động `Confirm/Validate` chứng từ | Không cho phép AI tự xác nhận hoặc hoàn tất chứng từ kho/mua/bán mà không có thao tác xác nhận của con người. | **Out of Scope** | Low |

---

## 2. Tác nhân Hệ thống (Actors)
Chi tiết trách nhiệm nghiệp vụ xem tại [business_analysis.md](./business_analysis.md#12-tác-nhân--ma-trận-trách-nhiệm-actors).

| Mã quyền | Tác nhân | Phạm vi quyền hệ thống & AI |
| :--- | :--- | :--- |
| `ROLE-ADMIN` | Quản trị viên hệ thống | Quản lý user, nhóm quyền, cấu hình hệ thống, cài đặt addon `sgs` và `.env`. |
| `ROLE-SCM-MGR` | Quản lý Chuỗi cung ứng (`SCM Manager`) | Toàn quyền cấu hình kho, Reordering Rules, FIFO/AVCO, duyệt kiểm kê, xem giá vốn và xác nhận đề xuất điều chuyển/bổ sung qua AI. |
| `ROLE-PURCHASE` | Chuyên viên Mua hàng (`Purchase Officer`) | Quản lý NCC, bảng giá, xử lý cảnh báo tái đặt hàng, lập RFQ/PO (Phase 2) và dùng AI đề xuất bổ sung hàng. |
| `ROLE-SALES` | Điều phối Đơn (`Sales / Distribution Staff`) | Tạo/xác nhận `SO` cho Siêu thị/TMĐT, xem tồn khả dụng đa kho; không xem giá vốn nhập (Phase 2). |
| `ROLE-WH-STAFF` | Nhân viên Kho (`Warehouse Staff`) | Xem tồn tại kho được gán, quét Barcode Nhập/Xuất/Điều chuyển/Kiểm kê; ở MVP không xác nhận tạo phiếu qua AI nếu thiếu nhóm quyền SGS; không xem giá vốn. |
| `ACT-AI` | Trợ lý AI Chatbot (Gemini / Grok) | Gọi tool đọc theo `env.user`, tạo đề xuất chờ xác nhận; không giữ quyền trực tiếp tới PostgreSQL. |

---

## 3. Yêu cầu Chức năng Chi tiết (Functional Requirements)

> **Quy ước giai đoạn:** Các mã đánh dấu **`Phase 1 (MVP)`** ánh xạ trực tiếp sang `MVP-01..MVP-10` trong `architecture.md` và `TC-SGS-001..012` trong `tester.md`. Các mã **`Phase 2 (SCM)`** mở rộng đầy đủ nghiệp vụ đề tài sau khi MVP ổn định.

### 3.1. `EPIC-AUTH` — Xác thực & Phân quyền
| Mã YC | User Story | Tiêu chí chấp nhận chính | Giai đoạn |
| :--- | :--- | :--- | :--- |
| `FR-AUTH-001` | Là người dùng, tôi muốn đăng nhập Odoo để truy cập đúng chức năng và phạm vi kho được giao. | Tài khoản hợp lệ đăng nhập thành công; mọi điểm vào controller kiểm tra phiên (`auth='user'`). | Phase 1 (`MVP-01, 06`) |
| `FR-AUTH-002` | Là Admin, tôi muốn phân tách nhóm quyền SGS riêng biệt và giới hạn truy cập theo kho được gán. | Nhân viên Kho A không đọc được tồn Kho B; chỉ người có nhóm quyền SGS mới xác nhận tạo phiếu nháp. | Phase 1 (`MVP-06, 08`) |
| `FR-AUTH-003` | Là Admin, tôi muốn tách quyền cho `Purchase Officer`, `Sales Staff`, `SCM Manager` và ẩn giá vốn với Kho/Sales. | ACL & Record Rules thực thi ở server-side trên cả UI Odoo lẫn AI Tools. | Phase 2 |

### 3.2. `EPIC-AI` — Trợ lý AI Chatbot trong Odoo (`sgs` MVP Core)
| Mã YC | User Story | Tiêu chí chấp nhận chính | Giai đoạn |
| :--- | :--- | :--- | :--- |
| `FR-AI-001` | Là người dùng Odoo, tôi muốn mở giao diện chat AI ngay trong Odoo Backend trên phiên đăng nhập hiện tại. | Mở được chat UI sau khi cài `sgs`; gửi câu hỏi và hiển thị câu trả lời trong phiên. | Phase 1 (`MVP-01`) |
| `FR-AI-002` | Là người dùng, tôi muốn hỏi tồn kho theo sản phẩm/kho bằng tiếng Việt và được hỏi lại nếu từ khóa mơ hồ. | Chatbot gọi `find_products` & `get_stock_summary`; trùng tên/thiếu kho phải hỏi lại, không tự đoán. | Phase 1 (`MVP-02, 03`) |
| `FR-AI-003` | Là Quản lý được cấp quyền, tôi muốn yêu cầu AI lập phiếu điều chuyển nháp với bước xác nhận bắt buộc. | Gọi `prepare_transfer_draft` tạo `sgs.transfer.proposal` (hiệu lực 10 phút); chỉ tạo `stock.picking` trạng thái `draft` sau khi bấm Xác nhận; hủy không tạo phiếu. | Phase 1 (`MVP-04, 05, 10`) |
| `FR-AI-004` | Là người duyệt, tôi muốn kiểm tra lại quyền và tồn kho, tránh tạo trùng và có phương án dự phòng khi AI lỗi. | Bấm đúp cùng đề xuất chỉ tạo tối đa một phiếu. Gửi lại lệnh trùng hiển thị phiếu cũ để mở hoặc xác nhận tạo thêm. Nếu lượng thiếu tăng, người duyệt cần xem lại. Thu hồi quyền trước xác nhận bị chặn. Khi AI lỗi, chuyển dự phòng hoặc báo lỗi an toàn. | Phase 1 (`MVP-07, 08, 09`) |
| `FR-AI-005` | Là Quản lý/Mua hàng, tôi muốn hỏi cảnh báo thiếu hàng, giá vốn FIFO/AVCO, trạng thái đơn và tạo nháp RFQ/Orderpoint. | Mở rộng thêm tool đọc/đề xuất nháp cho Phase 2 theo cùng quy tắc `env.user` & Human Confirmation. | Phase 2 |

### 3.3. `EPIC-WH` & `EPIC-PRODUCT` — Sản phẩm & Quản lý Đa kho
| Mã YC | User Story | Tiêu chí chấp nhận chính | Giai đoạn |
| :--- | :--- | :--- | :--- |
| `FR-PROD-001` | Là Quản lý SCM, tôi muốn quản lý biến thể sản phẩm (`product.product`, `type='consu'`, `is_storable=True`) kèm SKU và Barcode duy nhất. | Không lưu trùng Barcode giữa các biến thể đang hoạt động; hỗ trợ đơn vị tính `uom.uom`. | Phase 1 & 2 |
| `FR-WH-001` | Là Quản lý SCM, tôi muốn quản lý 2 kho ở MVP (`WH-A`, `WH-B`) và mở rộng thành 3 kho (`WH-CENTRAL`, `WH-HN`, `WH-HCM`) + `Transit`. | Tồn kho tách bạch theo cây `lot_stock_id` của từng kho; cấu hình tuyến điều chuyển hợp lệ. | Phase 1 & 2 |
| `FR-WH-002` | Là người dùng, tôi muốn theo dõi tách biệt `on_hand_qty`, `reserved_qty` và `unreserved_qty` theo kho. | Số liệu khớp `stock.quant` (`owner_id=False`); không tự biến số âm thành 0. | Phase 1 (`MVP-02`) |

### 3.4. `EPIC-PURCHASE` & `EPIC-SALES` — Chuỗi Mua hàng & Phân phối Đa kho (`Phase 2`)
| Mã YC | User Story | Tiêu chí chấp nhận chính | Giai đoạn |
| :--- | :--- | :--- | :--- |
| `FR-PUR-001` | Là Mua hàng, tôi muốn quản lý NCC, bảng giá nhập, Lead Time và lập `RFQ/PO` nhập hàng về `WH-CENTRAL`. | Confirm PO tự động sinh phiếu nhập kho gắn chứng từ gốc PO. | Phase 2 |
| `FR-PUR-002` | Là Nhân viên Kho, tôi muốn xác nhận nhập kho đủ hoặc nhập từng phần (`Backorder`). | Tồn `On Hand` tăng đúng bằng số thực nhận; phần thiếu tách Backorder hoặc đóng. | Phase 2 |
| `FR-SAL-001` | Là Điều phối Đơn (Sales), tôi muốn tạo `SO` cho Siêu thị/TMĐT và chọn kho xuất gần đối tác nhất. | Hiển thị tồn khả dụng tại kho được chọn trước khi Confirm; Confirm tự động giữ chỗ (`Reserved`). | Phase 2 |
| `FR-SAL-002` | Là Nhân viên Kho, tôi muốn xuất kho đúng lượng khả dụng và chặn xuất âm. | Không cho `Validate` vượt tồn khả dụng; hủy `SO` trước xuất tự giải phóng giữ chỗ. | Phase 2 |

### 3.5. `EPIC-BARCODE` — Quét Mã vạch trên Odoo 19 Community (`Phase 2`)
| Mã YC | User Story | Tiêu chí chấp nhận chính | Giai đoạn |
| :--- | :--- | :--- | :--- |
| `FR-BAR-001` | Là Nhân viên Kho, tôi muốn quét mã vạch bằng máy quét USB (HID) hoặc Camera Web ngay trong giao diện Odoo. | Quét đúng mã tự tăng số lượng thực hiện (`+1`); hỗ trợ thanh tiến độ Done/Demand. | Phase 2 |
| `FR-BAR-002` | Là Nhân viên Kho, tôi muốn áp dụng quét Barcode cho Nhập kho, Xuất kho, Điều chuyển và Kiểm kê. | Quét sai SKU không thuộc phiếu hoặc quét vượt `Demand` bị chặn và báo lỗi tức thì. | Phase 2 |

### 3.6. `EPIC-REORDER` — Tùy chỉnh Tái đặt hàng Thông minh 2 Tầng (`Phase 2`)
| Mã YC | User Story | Tiêu chí chấp nhận chính | Giai đoạn |
| :--- | :--- | :--- | :--- |
| `FR-REO-001` | Là Quản lý SCM, tôi muốn thiết lập Reordering Rules (`Min`/`Max`) theo từng kho tính trên `Forecasted Qty`. | Không đặt trùng hàng đang trên đường về (`Incoming`). | Phase 2 |
| `FR-REO-002` | Là Quản lý SCM, tôi muốn hệ thống ưu tiên Tầng 1 (Điều chuyển từ kho dư) trước Tầng 2 (RFQ mua NCC). | `WH-CENTRAL` dư trên ngưỡng an toàn → tạo nháp `Internal Transfer`; không đủ → tạo nháp `RFQ`. | Phase 2 |
| `FR-REO-003` | Là Quản lý SCM, tôi muốn nhận gợi ý điều chỉnh `Min/Max` dựa trên tốc độ bán 7–30 ngày và Lead Time. | Hiển thị `Min/Max` hiện tại vs gợi ý kèm giải thích; chỉ áp dụng khi Manager duyệt. | Phase 2 (Should) |

### 3.7. `EPIC-VALUATION` — Định giá Tồn kho FIFO / AVCO & Kiểm kê (`Phase 2`)
| Mã YC | User Story | Tiêu chí chấp nhận chính | Giai đoạn |
| :--- | :--- | :--- | :--- |
| `FR-VAL-001` | Là Quản lý SCM, tôi muốn cấu hình nhóm hàng dùng `FIFO` và nhóm hàng dùng `AVCO` trong cùng database. | Tự động ghi nhận lớp giá trị khi nhập PO, xuất bán SO (COGS) hoặc duyệt kiểm kê. | Phase 2 |
| `FR-VAL-002` | Là Quản lý SCM, tôi muốn đối chiếu lịch sử định giá và duyệt chênh lệch kiểm kê kèm lý do bắt buộc. | Nhân viên kho không tự `Apply` kiểm kê; số liệu báo cáo khớp `(Số lượng × Đơn giá lớp)`. | Phase 2 |

---

## 4. Đặc tả Use Case & Ánh xạ sang `architecture.md` / `tester.md`

| Mã Use Case | Tên Use Case | Tác nhân chính | Ánh xạ Requirement & Test |
| :--- | :--- | :--- | :--- |
| `UC-SGS-001` | Hỏi tồn kho theo sản phẩm & kho qua AI Chatbot | Warehouse, SCM Manager | `FR-AI-001, 002`, `FR-AUTH-002`, `MVP-01..03`, `TC-SGS-001..003, 006` |
| `UC-SGS-002` | Lập phiếu điều chuyển nháp có xác nhận qua AI Chatbot | SCM Manager | `FR-AI-003, 004`, `MVP-04..10`, `TC-SGS-004..012` |
| `UC-SGS-003` | Mua hàng từ NCC & quét Barcode nhập kho + FIFO/AVCO | Purchase, Warehouse | `FR-PUR-001..002`, `FR-BAR-001..002`, `FR-VAL-001` |
| `UC-SGS-004` | Phân phối đa kho cho Siêu thị/TMĐT & quét Barcode xuất | Sales, Warehouse | `FR-SAL-001..002`, `FR-BAR-001..002`, `FR-VAL-001` |
| `UC-SGS-005` | Chạy Reordering Rules 2 tầng & gợi ý Min/Max | SCM Manager, Purchase | `FR-REO-001..003`, `FR-AI-005` |
| `UC-SGS-006` | Điều chuyển liên kho qua `Transit` & Kiểm kê Barcode | Warehouse, SCM Manager | `FR-WH-001`, `FR-BAR-002`, `FR-VAL-002` |

*(Các bước chi tiết của `UC-SGS-001` và `UC-SGS-002` xem tại mục 18.3 `architecture.md` và mục 7.1–7.2 `tester.md`; các luồng `UC-SGS-003..006` xem tại [business_analysis.md](./business_analysis.md).)*

---

## 5. Yêu cầu Phi chức năng (Non-Functional Requirements)

| Mã NFR | Hạng mục | Tiêu chí đo lường |
| :--- | :--- | :--- |
| `NFR-01` | Toàn vẹn ORM & Giao dịch | 100% tạo phiếu nháp kiểm tra lại `state == 'draft'` ngay sau `stock.picking.create()`; không dùng `sudo()` lách quyền ở AI layer. |
| `NFR-02` | Chống thực thi trùng (Idempotency) | Một bản ghi `sgs.transfer.proposal` chỉ tạo tối đa 1 `stock.picking` kể cả khi bấm đúp hoặc gửi song song (`TC-SGS-007`). |
| `NFR-03` | Bảo mật & Bí mật | Kiểm tra quyền server-side (`ACL`, `Record Rules`, `has_access()`); không gửi API Key/mật khẩu/giá vốn ngoài phạm vi sang LLM; không ghi traceback ra UI/AI. |
| `NFR-04` | Hiệu năng & Chịu lỗi AI | Tra cứu/Barcode trên Odoo `<= 2s`; phản hồi AI mục tiêu `<= 8s` (timeout `25s`); lỗi AI không làm thay đổi hay hỏng trạng thái chứng từ Odoo (`TC-SGS-009`). |
| `NFR-05` | Bảo trì & Tuân thủ Odoo 19 | Addon `odoo_addons/sgs` độc lập, dùng `type='consu'` + `is_storable=True`, không sửa mã nguồn lõi Odoo. |

---

## 6. Ma trận Truy vết Yêu cầu (Requirement Traceability Matrix — RTM)

| Mã YC (SRS) | Mã MVP (`architecture.md`) | AI Tool / Endpoint | Model Odoo 19 liên quan | Mã Test (`tester.md` / Mở rộng) |
| :--- | :--- | :--- | :--- | :--- |
| `FR-AUTH-001..002` | `MVP-01, 06, 08` | Odoo Auth / ACL / Kho cho phép | `res.users`, `res.groups`, `stock.warehouse` | `TC-SGS-001, 006, 008` |
| `FR-AI-001..002` | `MVP-01, 02, 03` | `find_products`, `get_stock_summary` | `product.product`, `product.template`, `stock.quant` | `TC-SGS-001, 002, 003` |
| `FR-AI-003..004` | `MVP-04, 05, 07, 08, 09, 10` | `prepare_transfer_draft` + Confirm API | `sgs.transfer.proposal`, `stock.picking`, `stock.move` | `TC-SGS-004, 005, 007, 008, 009, 010, 011, 012` |
| `FR-PUR-001..002` | Phase 2 | Purchase Views + Barcode Scan | `purchase.order`, `stock.picking`, `stock.move` | `TC-PUR-01..03` *(bổ sung Phase 2)* |
| `FR-SAL-001..002` | Phase 2 | Sales Views + Barcode Scan | `sale.order`, `stock.picking`, `stock.quant` | `TC-SAL-01..03` *(bổ sung Phase 2)* |
| `FR-BAR-001..002` | Phase 2 | Custom Barcode OWL / Controller | `product.product`, `stock.move.line`, `stock.quant` | `TC-BAR-01..04` *(bổ sung Phase 2)* |
| `FR-REO-001..003` | Phase 2 | Smart Reorder Scheduler / AI Tool | `stock.warehouse.orderpoint`, `sgs.reorder.suggestion` | `TC-REO-01..03` *(bổ sung Phase 2)* |
| `FR-VAL-001..002` | Phase 2 | Category Costing & Adjustment | `product.category`, `stock_account` valuation | `TC-VAL-01..04` *(bổ sung Phase 2)* |

