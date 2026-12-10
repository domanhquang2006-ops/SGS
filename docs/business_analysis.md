# SGS — Phân tích Nghiệp vụ & Quy trình Vận hành (Business Analysis & Workflow)

> **Mã tài liệu:** BA-SGS-2026-V1.0  
> **Owner:** Role 2 — Business Analysis & SRS *(xem bảng phân công tại [README.md](../README.md))*  
> **Liên kết đồng bộ:** [Project Brief](./project_brief.md) · [SRS](./srs.md) · [Kiến trúc giải pháp](./architecture.md) · [Kế hoạch kiểm thử](./tester.md)

---

## 1. Bối cảnh Nghiệp vụ (Business Context)

### 1.1. Mô hình Tổng kho Phân phối B2B (`Wholesale Distribution Hub`)
**SGS** giải quyết bài toán quản lý chuỗi cung ứng (SCM) và kho vận thông minh cho doanh nghiệp **Tổng kho Phân phối trung gian** phục vụ các **Siêu thị, Chuỗi bán lẻ và Kênh Thương mại điện tử**:
* **Đầu vào (`Purchase`):** Doanh nghiệp nhập hàng số lượng lớn (thùng/lô/kiện) từ các Công ty sản xuất / Nhà cung cấp (NCC) về kho trung tâm.
* **Mạng lưới Đa kho (`Multi-warehouse`):**
  * **Phiên bản đầu (`Phase 1 — MVP` theo `architecture.md`):** 1 công ty, 2 kho (`WH-A`, `WH-B`) để chứng minh trọn vẹn luồng tra cứu tồn đa kho và lập phiếu điều chuyển nháp có xác nhận qua AI Chatbot.
  * **Phiên bản mở rộng (`Phase 2 — Full SCM` theo Đề tài):** 3 kho vật lý (`WH-CENTRAL` Kho Tổng, `WH-HN` Kho Miền Bắc, `WH-HCM` Kho Miền Nam) liên kết qua vị trí trung chuyển (`Transit`) và quy tắc cung ứng nội bộ.
* **Đầu ra (`Sales`):** Tiếp nhận đơn đặt nhập hàng (`SO`) từ Siêu thị, Chuỗi bán lẻ hoặc Gian hàng TMĐT, lựa chọn kho vùng phù hợp và đóng gói xuất giao.

### 1.2. Tác nhân & Ma trận Trách nhiệm (Actors)

| Tác nhân (Actor) | Mã quyền | Trách nhiệm nghiệp vụ chính | Giới hạn & Kiểm soát |
| :--- | :--- | :--- | :--- |
| **Quản trị viên (`Admin`)** | `ROLE-ADMIN` | Cấp tài khoản, cấu hình nhóm quyền, cài đặt module `sgs` và quản trị cấu hình `.env`. | Không thao tác nghiệp vụ kho/mua/bán hàng ngày. |
| **Quản lý Chuỗi cung ứng (`SCM Manager`)** | `ROLE-SCM-MGR` | Quản trị đa kho, tuyến điều chuyển, Reordering Rules, định giá **FIFO/AVCO**, duyệt kiểm kê và xác nhận đề xuất điều chuyển/bổ sung qua AI. | Quyền phê duyệt cao nhất trong vận hành SCM. |
| **Chuyên viên Mua hàng (`Purchase Officer`)** | `ROLE-PURCHASE` | Quản lý NCC, bảng giá nhập, xử lý cảnh báo thiếu hàng, lập/gửi **RFQ/PO** nhập hàng từ công ty sản xuất. | Không tự sửa tồn kho hoặc duyệt kiểm kê. |
| **Điều phối Đơn (`Sales / Distribution Staff`)** | `ROLE-SALES` | Tiếp nhận đơn đặt hàng (`SO`) từ Siêu thị/Kênh TMĐT, kiểm tra tồn khả dụng đa kho, chọn kho vùng xuất hàng và xác nhận đơn. | **Không** xem giá vốn nhập (FIFO/AVCO) và không tự sửa tồn kho. |
| **Nhân viên Kho (`Warehouse Staff`)** | `ROLE-WH-STAFF` | Quét **Barcode** thực hiện Nhập kho từ NCC, Soạn/đóng gói xuất cho Siêu thị, Điều chuyển giữa các kho, Đếm kiểm kê. | **Không** xem giá vốn, **không** tự duyệt chênh lệch kiểm kê; ở MVP không tự xác nhận tạo phiếu qua AI nếu thiếu quyền `sgs`. |
| **Trợ lý AI Chatbot (`ACT-AI`)** | `ACT-AI` | Diễn giải tiếng Việt, gọi tool đọc tồn kho theo `env.user`, tạo đề xuất (`sgs.transfer.proposal`) chờ người dùng xác nhận. | Kế thừa quyền `env.user`; không tự Confirm/Validate chứng từ kho. |

---

## 2. Hiện trạng (As-Is) vs Quy trình Đề xuất (To-Be)

### 2.1. Điểm nghẽn vận hành (As-Is Pain Points)
1. **Sai sót khi soạn & kiểm đếm khối lượng lớn:** Hàng hóa nhiều biến thể SKU khi nhập từ hãng hoặc xuất kiện cho Siêu thị dễ nhầm mã nếu chỉ kiểm bằng mắt và giấy.
2. **Mất cân đối tồn giữa các kho:** Kho vùng (như `WH-HCM`) hết hàng lại đặt mua NCC mới ngay trong khi `WH-CENTRAL` vẫn còn tồn dư; hoặc phát hiện thiếu quá muộn dẫn tới trễ giao cho Siêu thị.
3. **Giá vốn thay đổi theo đợt nhập:** Giá nhập từ công ty sản xuất thay đổi theo lô/khuyến mãi; tính tay giá vốn `FIFO/AVCO` cuối tháng dễ sai lệch.
4. **Truy vấn thông tin kho chậm:** Nhân sự vận hành phải mở nhiều màn hình lọc kho/vị trí để biết tồn thực tế, giữ chỗ, khả dụng và tạo phiếu điều chuyển.

### 2.2. 5 Luồng Nghiệp vụ Trọng tâm (To-Be)

#### Luồng 1: Tra cứu Tồn kho & Đề xuất Điều chuyển nháp qua AI Chatbot *(Phase 1 — MVP)*
* **Trigger:** Người dùng mở khung chat trong Odoo và hỏi tồn kho hoặc yêu cầu chuyển hàng giữa 2 kho (`WH-A` → `WH-B`).
* **Các bước:**
  1. Chatbot xác định sản phẩm bằng `find_products`; nếu từ khóa mơ hồ/trùng nhiều SKU hoặc thiếu tên kho thì hỏi lại người dùng.
  2. Máy chủ đọc số liệu tồn theo đúng phạm vi kho và quyền `env.user` qua `get_stock_summary` (tách rõ `on_hand_qty`, `reserved_qty`, `unreserved_qty` tại vị trí Stock và các vị trí con).
  3. Khi người dùng yêu cầu lập phiếu chuyển, máy chủ gọi `prepare_transfer_draft` kiểm tra tham số (`qty > 0`, nguồn ≠ đích, đủ quyền kho) và lưu 1 đề xuất trạng thái `Chờ người dùng xác nhận` (hiệu lực 10 phút) trong `sgs.transfer.proposal`.
  4. Người dùng bấm **Xác nhận** → Máy chủ kiểm tra lại quyền/dữ liệu, chống double-submit và tạo đúng 1 `stock.picking` trạng thái `draft` (chưa giữ chỗ, chưa đổi tồn vật lý) kèm link mở phiếu.
* **Ngoại lệ:** Thiếu quyền truy cập kho đích/nguồn, hết hiệu lực 10 phút, bấm Hủy, bấm đúp liên tiếp, hoặc dịch vụ Gemini/Grok lỗi/timeout (xem chi tiết ở mục 18.9 của [architecture.md](./architecture.md) và mục 7–10 của [tester.md](./tester.md)).

#### Luồng 2: Mua hàng từ NCC & Nhập kho bằng Barcode + Định giá (`Purchase → Inventory`) *(Phase 2)*
* **Trigger:** `Purchase Officer` xác nhận `PO` nhập hàng từ Công ty sản xuất về `WH-CENTRAL`.
* **Quy trình:** Odoo sinh `Incoming Shipment` → `Warehouse Staff` dùng màn hình Barcode quét mã từng kiện/sản phẩm → Bấm `Validate` → Cộng tồn `On Hand` và tự động ghi nhận lớp giá vốn theo **FIFO** hoặc **AVCO**.
* **Ngoại lệ:** Quét sai mã không có trong PO (chặn ngay); giao thiếu số lượng (tạo *Backorder* hoặc đóng phần thiếu).

#### Luồng 3: Phân phối Đa kho cho Siêu thị/TMĐT & Xuất kho Barcode (`Sales → Delivery → COGS`) *(Phase 2)*
* **Trigger:** Siêu thị hoặc Kênh TMĐT đặt đơn (`SO`).
* **Quy trình:** `Sales / Distribution Staff` chọn kho vùng gần nhất còn đủ `Available` (`WH-HN` hoặc `WH-HCM`) → Confirm `SO` (Odoo giữ chỗ `Reserved` + tạo `Delivery Order`) → `Warehouse Staff` quét Barcode khi đóng kiện → `Validate` xuất kho → Trừ tồn và hạch toán **Giá vốn hàng bán (`COGS`)** theo FIFO/AVCO.
* **Ngoại lệ:** Kho vùng thiếu hàng khả dụng (cảnh báo điều phối sang `WH-CENTRAL` hoặc điều chuyển bổ sung); hủy đơn trước khi xuất (giải phóng `Reserved`).

#### Luồng 4: Tái đặt hàng Thông minh 2 Tầng (`Smart Reordering Rules`) *(Phase 2)*
* **Trigger:** `Forecasted Qty < Min Qty` tại một kho vùng (VD: `WH-HCM`).
* **Quy trình 2 tầng:**
  * **Tầng 1 (Ưu tiên điều chuyển nội bộ):** Kiểm tra `WH-CENTRAL` có tồn khả dụng vượt ngưỡng an toàn → Tạo đề xuất / nháp điều chuyển từ `WH-CENTRAL` sang `WH-HCM`.
  * **Tầng 2 (Mua mới từ NCC):** Nếu cả Tổng kho cũng thiếu → Sinh nháp `RFQ` tới NCC ưu tiên để nhập bù lên `Max Qty`.
  * **Gợi ý Min/Max động:** Phân tích tốc độ bán 7–30 ngày + Lead Time NCC để gợi ý `SCM Manager` điều chỉnh Min/Max.

#### Luồng 5: Điều chuyển qua `Transit` & Kiểm kê Barcode (`Internal Transfer & Inventory Adjustment`) *(Phase 2)*
* **Điều chuyển:** Kho nguồn quét Barcode xuất lên `Transit`; kho đích quét Barcode xác nhận nhập kho.
* **Kiểm kê:** `Warehouse Staff` quét Barcode đếm `Counted Qty`; chỉ `SCM Manager` mới được duyệt (`Apply`) chênh lệch kèm lý do bắt buộc để cập nhật tồn và giá trị FIFO/AVCO.

---

## 3. Quy tắc Nghiệp vụ Cốt lõi (Business Rules)

| Mã Rule | Tên quy tắc | Nội dung chi tiết |
| :--- | :--- | :--- |
| **BR-01** | **Tách bạch số liệu tồn kho** | Mọi báo cáo và phản hồi Chatbot phải phân biệt rõ `on_hand_qty` (tồn thực tế), `reserved_qty` (đã giữ chỗ) và `unreserved_qty` (khả dụng chưa giữ chỗ) kèm phạm vi vị trí kho và thời điểm đọc. |
| **BR-02** | **Chính sách định giá FIFO / AVCO** | Áp dụng theo Nhóm sản phẩm (`Product Category`): nhóm giá trị cao/theo đợt dùng **FIFO**, nhóm hàng tiêu dùng nhanh dùng **AVCO** (Phase 2). |
| **BR-03** | **Chặn xuất vượt tồn khả dụng** | Không cho phép `Validate` phiếu xuất vượt quá tồn khả dụng thực tế để tránh tồn âm làm sai lệch định giá. |
| **BR-04** | **Tái đặt hàng 2 tầng theo Forecasted Qty** | Kích hoạt dựa trên `Forecasted Qty = On Hand - Outgoing + Incoming`; ưu tiên kéo hàng dư từ `WH-CENTRAL` trước khi sinh `RFQ` mua NCC. |
| **BR-05** | **Phân quyền kiểm kê & giá vốn** | Chỉ `SCM Manager` được `Apply` điều chỉnh kiểm kê; `Warehouse Staff` và `Sales Staff` không được xem giá vốn nhập FIFO/AVCO. |
| **BR-06** | **Human-in-the-loop & Hiệu lực đề xuất AI** | Mọi thao tác ghi qua AI Chatbot chỉ tạo chứng từ trạng thái **Nháp (`draft`/`RFQ`)**, có hiệu lực xác nhận trong **10 phút**, chống thực thi trùng và chạy đúng quyền `env.user`. |

---

## 4. Sơ đồ Swimlane Quy trình Nghiệp vụ (Slide 10)

### 4.1. Swimlane Luồng Chatbot Tra cứu & Đề xuất Điều chuyển nháp (`Phase 1 — MVP`)

```mermaid
sequenceDiagram
    autonumber
    actor User as Người dùng Odoo
    participant UI as Giao diện Chat (Odoo)
    participant Srv as Máy chủ SGS (Odoo Controller/Service)
    participant AI as Gemini / Grok API (Untrusted)
    participant ORM as Odoo ORM + Access Control

    User->>UI: 1. Nhập câu hỏi / yêu cầu chuyển hàng
    UI->>Srv: 2. Gửi message + session (xác thực phiên Odoo)
    Srv->>AI: 3. Gửi ngữ cảnh tối thiểu + Tool Schema

    alt Lỗi mạng / Timeout / Sai cấu hình AI
        AI-->>Srv: Lỗi / Timeout
        Srv-->>UI: Chuyển Fallback Provider hoặc báo lỗi an toàn
    else AI trả về Tool Call (find_products / get_stock_summary)
        AI-->>Srv: 4. Đề xuất gọi tool + tham số
        Srv->>Srv: 5. Kiểm tra tên tool cho phép & validate tham số
        Srv->>ORM: 6. Truy vấn bằng env.user (không sudo)
        alt Thiếu quyền kho hoặc Không tìm thấy SKU
            ORM-->>Srv: AccessError / Kết quả rỗng
            Srv-->>UI: Từ chối rõ ràng hoặc hỏi lại SKU/kho
        else Hợp lệ
            ORM-->>Srv: Trả tồn thực tế, giữ chỗ, khả dụng
            Srv->>AI: Trả kết quả công cụ
            AI-->>UI: Hiển thị số liệu kèm đơn vị tính & phạm vi kho
            opt Người dùng yêu cầu lập phiếu điều chuyển nháp
                Srv->>ORM: Kiểm tra lại quyền nguồn/đích & tuyến
                Srv-->>UI: 7. Tạo sgs.transfer.proposal + hiện nút Xác nhận / Hủy
                alt Người dùng Hủy hoặc quá 10 phút
                    User->>UI: 8a. Bấm Hủy
                    Srv-->>UI: Đánh dấu Đã hủy / Hết hiệu lực, không tạo picking
                else Người dùng Xác nhận
                    User->>UI: 8b. Bấm Xác nhận
                    Srv->>ORM: 9. Kiểm tra quyền lại + chống trùng -> tạo picking draft
                    ORM-->>Srv: Mã phiếu draft + link mở phiếu
                    Srv-->>UI: 10. Trả mã phiếu & trạng thái thực tế
                end
            end
        end
    end
```

### 4.2. Swimlane Chuỗi cung ứng Tổng kho Phân phối B2B (`Phase 2 — Full SCM`)

```mermaid
flowchart TD
    subgraph P["Purchase Officer (Đầu vào NCC)"]
        P1["Lập & Confirm PO nhập từ Công ty sản xuất"]
        P2["Xử lý RFQ từ Tầng 2 đặt mua NCC"]
    end

    subgraph W["Warehouse Staff (Kho + Barcode)"]
        W1["Quét Barcode nhập vào WH-CENTRAL"]
        W2["Điều chuyển về WH-HN / WH-HCM qua Transit"]
        W3["Quét Barcode đóng kiện xuất cho Siêu thị / TMĐT"]
    end

    subgraph D["Sales / Distribution Staff (Đầu ra)"]
        D1["Nhận SO từ Siêu thị / Kênh TMĐT"]
        D2["Chọn kho vùng còn hàng & Confirm SO"]
    end

    subgraph O["Odoo 19 Core + Smart Reorder"]
        O1["Cộng tồn & ghi nhận giá vốn FIFO / AVCO"]
        O2["Giữ chỗ Reserved & tạo Delivery Order"]
        O3["Trừ tồn & hạch toán COGS"]
        O4{"Forecasted < Min?"}
        O5{"WH-CENTRAL đủ dư?"}
        O6["Tạo nháp Điều chuyển nội bộ (Tầng 1)"]
        O7["Tạo nháp RFQ mua NCC (Tầng 2)"]
    end

    P1 --> W1 --> O1 --> W2
    D1 --> D2 --> O2 --> W3 --> O3 --> O4
    O4 -- "Có" --> O5
    O5 -- "Có" --> O6 --> W2
    O5 -- "Không" --> O7 --> P2 --> P1
```

