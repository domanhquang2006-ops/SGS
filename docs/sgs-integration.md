# SGS · Từ Dashboard đến nghiệp vụ kho

**Mốc C.1 · 17/12/2026 · Odoo 19 Community**
[Chạy trên máy](../README.md) · [Cây thư mục và quyền](architecture.md) · [Quy trình](business_analysis.md) · [Kiểm thử](tester.md)

## 1. Phần nào đã chạy được?

| Người sử dụng | Đã chạy trên bản C.1 | Còn chờ tích hợp |
| --- | --- | --- |
| Nhân viên kho | Xem tổng, lọc kho, mở chi tiết và hỏi bằng mã hoặc tên | Hiểu câu hỏi tự nhiên và hỏi lại qua AI |
| Người duyệt | Tra cứu theo phạm vi được cấp | Xem đề xuất thật, xác nhận, hủy và mở phiếu |
| Quản trị | Gán nhóm SGS và kho trên người dùng nội bộ | Xác minh môi trường phát triển trên cả 5 máy |

**Cách đọc sơ đồ.** Mũi tên liền là đường gọi trong C.1. Nét đứt trong sơ đồ này là phần chờ ghép. Cả nhóm phát triển trong một addon `sgs`. Dịch vụ `sgs` chạy trong trình duyệt, còn Odoo chịu trách nhiệm kiểm tra quyền và dữ liệu.

```mermaid
flowchart TD
    D[Dashboard] --> S[SGS Service]
    C[ChatPanel] --> H[Phiên chat trong bộ nhớ]
    H --> S
    S --> A[API Client]
    A --> R[Feature Registry và hợp đồng]
    A --> O[Odoo · đọc tồn]
    O --> P[(PostgreSQL)]
    A -.-> T[Chat và đề xuất · chờ ghép]
    T -.-> P
```

Mã nguồn theo thứ tự đọc — [khai báo tài nguyên](../odoo_addons/sgs/__manifest__.py) → [hành động Odoo](../odoo_addons/sgs/views/dashboard.xml) → [Dashboard](../odoo_addons/sgs/static/src/dashboard/dashboard.js) → [phiên chat](../odoo_addons/sgs/static/src/chat/chat_session.js) → [dịch vụ](../odoo_addons/sgs/static/src/core/sgs_service.js) → [máy chủ](../odoo_addons/sgs/controllers/dashboard.py).

## 2. Cấu trúc giao diện OWL

```mermaid
flowchart TD
    A["SGS → Tổng quan · sgs.dashboard"] --> D["Dashboard · bộ lọc và chatOpen"]
    D --> W[WarehousePicker]
    D --> L[ViewState]
    D --> P[ProductSearch]
    D --> B[Chỉ số, biểu đồ và bảng]
    D --> C[ChatPanel khi mở]
    C --> H[sgs.chat_session]
```

| Vùng | Dashboard | Trợ lý bên phải |
| --- | --- | --- |
| Đầu | Chọn kho, làm mới, mở Trợ lý | Trạng thái kết nối và thu gọn |
| Thân | Số mã, tồn, đã giữ, chưa giữ. Top 5 theo tồn dương và phân bố theo số chưa giữ | Lối tắt khi trống, hội thoại và thông báo đang tải hoặc lỗi |
| Cuối | Tìm mã/tên, lọc trạng thái, chọn tên để xem chi tiết từng kho | Soạn tin, gửi, xóa hội thoại |

- Mở từ `/odoo/sgs-home`. [Template](../odoo_addons/sgs/static/src/dashboard/dashboard.xml) giữ bảng bên trái. [SCSS](../odoo_addons/sgs/static/src/chat/chat_panel.scss) đặt chiều rộng chat từ 400 đến 440 px. Từ 960 px trở xuống, chat chiếm vùng nội dung khi mở. Thu gọn để trở lại bảng.
- Chọn kho đổi cả chỉ số và dòng chi tiết. Tìm kiếm và lọc trạng thái chỉ đổi danh sách. **Chat đọc lại tất cả kho được phép**. Số liệu có thể khác bảng nếu đang lọc một kho hoặc bảng chưa làm mới.
- Enter gửi, Shift+Enter xuống dòng, Escape thu gọn. Đang ghép dấu thì không gửi. Trong lúc chờ, khóa gửi. Nút tìm sản phẩm điền sẵn `SKU-` để nhập tiếp.
- `sgs.chat_session` giữ tối đa 40 tin trong bộ nhớ của ứng dụng đang mở. Thu gọn vẫn giữ lịch sử. Tải lại trang hoặc xóa hội thoại sẽ mất lịch sử. Khi mở, gửi và nhận, kiểm tra người dùng và danh sách công ty. Nếu phạm vi thay đổi, xóa phiên và bỏ phản hồi cũ. `ACCESS_DENIED` cũng xóa phiên.

## 3. Tra cứu thật trong C.1

```mermaid
sequenceDiagram
    actor U as Nhân viên
    participant C as Trợ lý
    participant S as Dịch vụ SGS
    participant O as Odoo
    U->>C: Nhập SKU-B-01
    C->>S: dashboard.summary với đối tượng rỗng
    S->>O: POST /sgs/home/summary
    O->>O: Kiểm tra quyền và tổng hợp theo kho
    O-->>S: warehouses và products hoặc lỗi
    S-->>C: Kiểm tra hợp đồng trả về
    C->>C: Tìm SKU chính xác trước, rồi tên hoặc mã gần đúng
    C-->>U: Số liệu theo kho hoặc yêu cầu nhập rõ hơn
```

Câu hỏi ở lại trình duyệt. Nếu nhiều kết quả, hiển thị tối đa 5 gợi ý. Nếu chưa có kho được cấp, hiển thị trạng thái chưa cấp kho. Nếu bị từ chối, không dùng số liệu cũ để trả lời.

**Phạm vi dữ liệu** theo [quyền SGS](../odoo_addons/sgs/models/res_users.py) và [controller](../odoo_addons/sgs/controllers/dashboard.py).

1. Người dùng nội bộ có Chat User. Kho phải đang hoạt động, thuộc công ty hiện tại và nằm trong `allowed_warehouse_ids`. Quyền đọc Odoo vẫn áp dụng. Khi quy tắc lọc vị trí hoặc tồn không cho phép xác minh đủ phạm vi, máy chủ từ chối.
2. Chỉ lấy hàng đang hoạt động, mã bắt đầu `SKU-`, loại `consu`, có theo dõi tồn, không lô hoặc sê-ri, đơn vị `uom.product_uom_unit`, sản phẩm dùng chung hoặc cùng công ty.
3. Cộng `quantity` và `reserved_quantity` từ vị trí Stock và các vị trí nội bộ con đang hoạt động, cùng công ty, không ký gửi. Không có dòng tồn thì dùng cặp số 0.
4. **Chưa giữ = tồn thực tế − đã giữ**. Giữ nguyên số âm. Ví dụ trên dữ liệu thử, Hà Nội có 220 và giữ 30, còn 190. TP.HCM có 190 và giữ 20, còn 170. Tổng hai kho còn 360. Đó là số chưa giữ, không cam kết giao hàng.

## 4. Hợp đồng chung và cách thêm một tính năng

| Khóa | Thao tác | Đường dẫn | Đầu vào | C.1 |
| --- | --- | --- | --- | --- |
| `dashboard.summary` | Đọc | `/sgs/home/summary` | `{}` | Đã nối |
| `chat.send` | Có thể ghi đề xuất | `/sgs/chat/send` | `message`, `history` | Đăng ký, chưa bật |
| `transfer.confirm` | Ghi | `/sgs/proposal/confirm` | `proposal_id` | Đăng ký |
| `transfer.cancel` | Ghi | `/sgs/proposal/cancel` | `proposal_id` | Đăng ký |
| `transfer.status` | Đọc | `/sgs/proposal/status` | `proposal_id` | Đăng ký |

[Danh mục tính năng](../odoo_addons/sgs/static/src/core/feature_registry.js) lưu duy nhất một định nghĩa cho mỗi khóa. Có khóa chưa chứng minh máy chủ đã sẵn sàng. [Cờ CHAT_API_READY](../odoo_addons/sgs/static/src/chat/chat_features.js) đang tắt.

1. Thống nhất khóa, đường dẫn, quyền, loại đọc/ghi và mẫu thành công, hỏi lại, thất bại. Đặt bộ kiểm tra đầu vào, đầu ra theo [contracts.js](../odoo_addons/sgs/static/src/core/contracts.js).
2. Đăng ký một lần bằng `registerFeature({ key, route, operation, contract })` trong phần sở hữu tính năng. Nạp tài nguyên qua manifest và dùng lại điều khiển trong `components`.
3. Từ OWL lấy `useService("sgs")` rồi gọi `await this.sgs.call("dashboard.summary", {})` như Dashboard. Phần giao diện chỉ xử lý hiển thị. [API Client](../odoo_addons/sgs/static/src/core/api_client.js) chuẩn hóa yêu cầu, kiểm tra phản hồi và giới hạn lỗi hiển thị.
4. Máy chủ lấy người dùng từ phiên, kiểm tra quyền và tham số lại. Thêm kiểm thử Python cho nghiệp vụ, HOOT cho giao diện và ca tích hợp thật trước khi bật. Tránh sửa logic của tính năng khác.

Phản hồi gồm đúng `status`, `data`, `error_code`, `message`, `correlation_id`. Mã cuối dùng đối chiếu nhật ký. Ví dụ kết quả hợp lệ khi chưa cấp kho.

```json
{"status":"ok","data":{"warehouses":[],"products":[]},"error_code":null,"message":"","correlation_id":"demo-1"}
```

Với Chat, mỗi tin tối đa 2.000 ký tự sau khi bỏ khoảng trắng hai đầu. Khi nối API, gửi tối đa 10 tin trước đó. `needs_input` cho phép `data` rỗng dạng `null` hoặc 1–20 lựa chọn có `product_id` nguyên dương duy nhất, `name` tối đa 256 ký tự, `code` tối đa 128 ký tự hoặc `null`/`false`. Chọn gợi ý điền lại ô nhập. Phản hồi lỗi dùng mã an toàn, không chuyển nguyên văn lỗi nội bộ ra giao diện.

## 5. Đích tích hợp điều chuyển

Luồng này cần [API #20](https://github.com/domanhquang2006-ops/SGS/pull/20), [nghiệp vụ #21](https://github.com/domanhquang2006-ops/SGS/pull/21) và công cụ #29. C.1 mới có mẫu thẻ chỉ đọc. [Sơ đồ tương tác từng bước](business_analysis.md) tách yêu cầu qua AI khỏi nút do người dùng bấm.

```mermaid
flowchart TD
    C[Chat] --> A[Controller đã xác thực]
    A --> L[AI đề nghị công cụ]
    L --> V[Odoo kiểm tra tên, quyền và tham số]
    V --> R[find_products và get_stock_summary]
    V --> P[prepare_transfer_draft]
    P --> Q[(sgs.transfer.proposal)]
    U[Người duyệt bấm xác nhận] --> Q
    Q --> D[stock.picking nháp sau kiểm tra]
```

AI chỉ được đề nghị ba công cụ đã duyệt. Chuẩn bị đề xuất đòi quyền Draft Transfer Approver và quyền với cả hai kho. Máy chủ xác định sản phẩm, đơn vị, số lượng, tuyến và hạn 10 phút. Việc chuẩn bị chưa tạo phiếu. Đổi thông tin cần thay đề xuất và xác nhận lại.

```mermaid
stateDiagram-v2
    [*] --> pending
    pending --> cancelled : Hủy hoặc thay thế
    pending --> expired : Máy chủ xác định quá hạn
    pending --> processing : Nhận quyền xử lý
    processing --> succeeded : Liên kết phiếu nháp
    processing --> failed : Ghi nhận lỗi thực thi
```

- Chỉ trình duyệt đã xác thực gửi ID đề xuất tới ba đường dẫn `proposal`. Dùng `sgs_confirm_proposal`, `sgs_cancel_proposal`, `sgs_get_proposal_status` trên mô hình #21. Không tạo thêm bộ đường dẫn `transfer` trùng chức năng.
- Máy chủ khóa, kiểm tra chủ sở hữu, công ty, quyền, hai kho, hạn và điều kiện nghiệp vụ hiện tại. Khi xác nhận thành công phải trả `succeeded` và `picking_state=draft` cùng ID và tên phiếu. Không diễn giải `confirmed` hay dữ liệu rỗng thành thành công.
- Giao diện khóa theo ID đang xử lý (`PROPOSAL_BUSY`). Mất phản hồi khi ghi thì tra `transfer.status` trước khi tiếp tục (`STATUS_REQUIRED`). Nếu còn `processing`, tiếp tục chờ. Chỉ mở lại thao tác khi máy chủ trả `pending` với hạn còn hiệu lực. Trạng thái cuối khóa thao tác ghi (`PROPOSAL_CLOSED`).
- Khi đọc lại một phiếu đã được xử lý tiếp trong Odoo, hiển thị trạng thái hiện tại. Dùng ID hợp lệ để mở phiếu. Không chạy hành động tùy ý từ phản hồi. Phiếu nháp không tự xác nhận hay cập nhật trực tiếp `stock.quant`.

## 6. Môi trường phát triển SGS-13

```mermaid
flowchart LR
    B[Trình duyệt cùng máy] -->|127.0.0.1| W
    subgraph NET[Docker Compose]
        W[web · Odoo 19] -->|5432| DB[db · PostgreSQL 16]
        W --> F[(filestore)]
        DB --> PG[(pgdata)]
    end
    M[odoo_addons] -->|Chỉ đọc| W
```

Mỗi thành viên chạy bản mã của mình và dữ liệu thử riêng. Cấu hình Compose dùng cổng 8069 mặc định, không công khai cổng PostgreSQL. `pgdata` giữ dữ liệu quan hệ, `filestore` giữ tệp của Odoo. Cần giữ cả hai khi nâng cấp. [Hướng dẫn cài và nâng cấp](../README.md). Dữ liệu minh họa của máy đã thử không tự xuất hiện trên máy mới.

## 7. Điểm bàn giao giữa năm người

| Người phụ trách theo kế hoạch | Phạm vi phối hợp | Bằng chứng cần bàn giao |
| --- | --- | --- |
| Quang | Dịch vụ chung #33, Dashboard #34, khung C.1 và nghiệp vụ #21 | Hợp đồng nhất quán, kiểm thử hồi quy, khóa và chống tạo phiếu trùng |
| Kiệt | SGS-13, SGS-20 | Lặp lại cài đặt trên 5 máy. Chốt menu riêng `sgs.chat_action` theo Jira hoặc thống nhất dùng nút hiện tại. Dùng lại ChatPanel, thêm thẻ xác nhận, hủy, kiểm tra trạng thái và mở phiếu |
| Giang Anh | #29, SGS-16 và SGS-19 | Danh sách công cụ phía máy chủ, quyền từng vai trò và phản hồi khi thiếu thông tin hoặc nhà cung cấp lỗi |
| Khánh | Dữ liệu #19, API #20 và kết nối #30 | Dữ liệu thử, bốn đường dẫn dùng chung, xử lý phản hồi sai và tương thích #16/#21 |
| Nhã | #31, #32 và SGS-22 | Ma trận vai trò, nhiều phiên, mất mạng, số phiếu nháp và tồn trước/sau |

**Thứ tự ghép đề xuất** — lấy [nền #33](https://github.com/domanhquang2006-ops/SGS/pull/33) → [Dashboard #34](https://github.com/domanhquang2006-ops/SGS/pull/34) → C.1. Trong môi trường tích hợp, kiểm tra [dữ liệu #19](https://github.com/domanhquang2006-ops/SGS/pull/19), ghép #20 với #21 và công cụ #29. Chạy hợp đồng và kiểm thử xuyên suốt #30/#32 trước khi bật Chat thật. Đây là thứ tự kiểm tra, không xác nhận các nhánh đã hợp nhất.
