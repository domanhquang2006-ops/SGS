# SGS từ câu hỏi tồn kho đến phiếu điều chuyển nháp

Bản đọc mã `staging` tại `2cbbbe8` ngày 22/12/2026. [Dựng bản nhóm](sgs-team.md) trước khi thử. [Cây thư mục](architecture.md) nằm ở mục 17. Các đường dẫn mã bên dưới tính từ [odoo_addons/sgs](../odoo_addons/sgs).

## 1. Thử một ca làm việc

1. **Nhân viên A kiểm tồn.** Đăng nhập `sgs_demo_staff_a` rồi mở Tổng quan. Chọn kho WHA và tìm `SKU-STD-01`. Trên dữ liệu mẫu mới, tồn thực tế là 12 + 8 = 20. Đã giữ 3 + 2 = 5 cho nhu cầu khác. Còn 15 chưa giữ. Hỏi WHB bằng tài khoản này để kiểm tra việc từ chối truy cập.
2. **Quản lý cân đối hai kho.** Dùng `sgs_demo_manager_a` có cả WHA và WHB. Ở Trợ lý SGS, chọn **Chuyển sang mô phỏng** rồi gửi `Tồn SKU-STD-01 WHA`. So sánh kết quả với cùng sản phẩm và cùng kho trên bảng. Chế độ này diễn giải mẫu câu bằng mã Python, còn dữ liệu được đọc trực tiếp từ Odoo.
3. **Soạn lệnh.** Gửi `Chuyển SKU-STD-01 3 WHA WHB`. Nút soạn lệnh chỉ điền ô Chat. Khi gửi, máy chủ kiểm tra sản phẩm, số lượng, hai kho và lập đề xuất có hạn 10 phút. Nếu có nhiều kết quả, chọn đúng biến thể theo ID rồi tiếp tục. Kiểm tra lại thẻ trước khi bấm.
4. **Quyết định.** Hủy sẽ kết thúc đề xuất. Xác nhận hợp lệ sẽ tạo một phiếu điều chuyển nháp. Mở phiếu, kiểm tra kho nguồn, đích, sản phẩm và số lượng yêu cầu 3. Tồn chưa giữ vẫn là 15 nếu không có giao dịch khác. Quy trình chuẩn của Odoo xử lý giữ hàng và giao nhận về sau.
5. **Khi mất kết nối.** Ghi lại số đề xuất, dùng chức năng tra cứu theo số để kiểm tra kết quả trước khi thử lại. Lịch sử Chat mất khi tải lại trang. Bản ghi đề xuất vẫn nằm trong PostgreSQL.

## 2. Các tầng trong một addon

`__manifest__.py` khai báo phụ thuộc `base`, `web`, `stock`. Odoo nạp mã Python, dữ liệu XML, quyền và tài nguyên trình duyệt. Hai dịch vụ Docker là Odoo và PostgreSQL. Dịch vụ `sgs` chạy trong trình duyệt, các dịch vụ Python chạy bên trong Odoo.

```mermaid
flowchart TD
    A["OWL · Tổng quan, bộ lọc, Trợ lý SGS"] --> B["sgs.call · đối chiếu hợp đồng và tên tính năng"]
    B --> C["api_client · RPC theo phiên Odoo"]
    C --> D["Dashboard"]
    C --> E["Chat và đề xuất"]
    D --> I["Đọc tồn theo người dùng"]
    E -->|Gửi câu hỏi| O["Điều phối Chat"]
    O <--> P["Mô phỏng hoặc Gemini và Grok"]
    O --> T["Danh sách công cụ theo vai trò"]
    T --> I
    T -->|Chuẩn bị| X["Dịch vụ điều chuyển"]
    E -->|Xác nhận, hủy, tra cứu| R["Đề xuất thuộc người dùng"]
    X --> R
    R -->|Xác nhận hợp lệ| K["Phiếu nháp và dòng yêu cầu"]
    I --> M["ORM Odoo"]
    K --> M
    R --> M
    M --> DB[(PostgreSQL)]
```

- **Giao diện.** `views/dashboard.xml` mở hành động `sgs.dashboard`. Trong `static/src/`, `dashboard/` kết hợp thanh điều hướng, bảng tồn, chi tiết, cảnh báo và báo cáo. `components/controls.*` dùng chung bộ chọn kho, ô tìm sản phẩm và trạng thái tải. Các mục giai đoạn 2 là kế hoạch mở rộng.
- **Phiên hội thoại.** `chat/chat_panel.js` quản lý tương tác. `chat/chat_session.js` giữ tối đa 40 mục trong bộ nhớ và giới hạn lịch sử gửi đi ở 10 tin gần nhất. Khi phạm vi người dùng hoặc công ty thay đổi, kiểm tra lại phiên. Chế độ tra cứu trực tiếp chỉ lấy dữ liệu cho phép rồi tìm trên trình duyệt.
- **Điểm gọi chung.** `core/feature_registry.js` đăng ký khóa tính năng, `core/contracts.js` kiểm tra dữ liệu hai chiều. `core/sgs_service.js` điều phối yêu cầu và khóa thao tác trùng. `core/api_client.js` gửi RPC. Khi thêm giao diện, gọi `sgs.call(key, payload)` để dùng lại hợp đồng.
- **Phía máy chủ.** `models/ir_http.py` cung cấp cờ khả dụng Chat, mô phỏng và quyền điều chuyển. Đường dẫn máy chủ vẫn kiểm tra quyền từ phiên đăng nhập. Dữ liệu do trình duyệt hoặc mô hình AI gửi đều cần được xác thực lại.

## 3. Hợp đồng giữa trình duyệt và Odoo

| Khóa tính năng | Đường dẫn POST | Dữ liệu và tác dụng |
| --- | --- | --- |
| `dashboard.summary` | `/sgs/home/summary` | `{}` hoặc `include_identifiers=true` để lấy thêm mã kho và mã vạch |
| `chat.send` | `/sgs/chat/send` | Câu hỏi `message`, lịch sử `history` và `expected_mode` để kiểm tra chế độ |
| `transfer.confirm` | `/sgs/proposal/confirm` | Chỉ `proposal_id`. Kiểm tra lại và tạo phiếu nháp nếu hợp lệ |
| `transfer.cancel` | `/sgs/proposal/cancel` | Chỉ `proposal_id`. Hủy đề xuất còn chờ |
| `transfer.status` | `/sgs/proposal/status` | Chỉ `proposal_id`. Đọc trạng thái và liên kết phiếu nếu có |

`controllers/dashboard.py` phục vụ dòng đầu. `controllers/chat_controller.py` phục vụ bốn dòng sau. Khi máy chủ cũ từ chối tham số bổ sung bằng `INVALID_INPUT`, bảng có thể thử lại truy vấn đọc với `{}`. Không tự phát lại lệnh ghi. Nếu chế độ trên máy chủ đã đổi, `CHAT_MODE_CHANGED` ngăn gửi câu hỏi theo chế độ ngoài ý muốn.

**Cách tính tồn.** `services/inventory_service.py` dùng `_read_group` trên `stock.quant` theo sản phẩm và vị trí nội bộ đang hoạt động dưới `lot_stock_id` của kho, bao gồm chính vị trí gốc. Loại hàng có chủ sở hữu riêng. Trong mẫu, 25 đơn vị ở vị trí ngoài phạm vi và 7 đơn vị ký gửi không tham gia phép tính WHA. Từ chối nếu quyền đọc không đủ. Chỉ coi lượng trống là 0 sau khi kiểm tra quyền. Giữ nguyên hiệu số âm để người dùng thấy thiếu hụt.

**Vì sao hai kết quả có thể khác?** Bảng lọc sản phẩm lưu kho đang hoạt động, mã bắt đầu bằng `SKU-`, đơn vị cái và không theo dõi lô. Ô tìm trực tiếp ưu tiên mã chính xác, sau đó tìm gần đúng theo mã hoặc tên. Công cụ Chat có thể tìm sản phẩm hợp lệ ngoài bộ lọc của bảng. So sánh bằng cùng ID sản phẩm, kho, công ty và thời điểm.

## Phân quyền SGS-28 · FR-AUTH-003

Sau khi nâng cấp SGS, mở Cài đặt → Người dùng → Quyền truy cập. Chọn một vai trò
SGS cho từng tài khoản. Kiểm tra lại nhóm Odoo cũ và danh sách kho trước khi lưu.
Việc nâng cấp không tự đoán vai trò của các tài khoản cũ.

| Vai trò | Phạm vi |
| --- | --- |
| Quản trị SGS | Quản lý người dùng, mua, bán và kho. Cấp riêng quyền giá vốn và duyệt AI khi cần. |
| Quản lý SCM | Mua, bán, vận hành kho và giá vốn. Duyệt AI trong các kho đã gán. |
| Mua hàng | PO, giá nhà cung cấp, giá vốn và tồn trong các kho được gán. Cần gán WH-CENTRAL để nhận về tổng kho. |
| Bán hàng | SO và đọc tồn đa kho trong công ty hiện tại. |
| Nhân viên kho | Nhận, giao và ghi số đếm trong các kho được gán. |

Khi Mua hàng sửa số lượng hoặc thêm dòng trên PO đã xác nhận, Odoo đồng bộ
nhu cầu vào phiếu nhập còn mở. Đổi ngày dự kiến, đơn giá hoặc chiết khấu
trên dòng PO cũng cập nhật dịch chuyển liên quan. Tồn thực tế chỉ tăng khi
Kho xác nhận nhận hàng. Mua hàng và Bán hàng được mở phiếu trong phạm vi
được phép để xem, không được sửa hay xác nhận trực tiếp. Form chỉ tải
lô/serial trên dòng dịch chuyển cho người dùng có quyền Kho của Odoo.

Nhóm `sgs.group_sgs_cost_viewer` bảo vệ giá vốn, tổng giá trị và định giá trên
sản phẩm, lô, dịch chuyển và quants. Tài khoản quản trị mặc định được cấp một
lần khi cài. Quyền mua gốc vẫn cho phép đọc giá trên PO và nhà cung cấp.
Không cấp quyền mua, quản trị hoặc xem giá vốn cho vai trò Kho/Bán hàng.
Khi Odoo xác nhận hoặc hoàn thành dịch chuyển, chỉ quy trình nội bộ được
tính giá trị. Cờ từ RPC không mở được quyền này. Dashboard và Chat kiểm tra
cùng một danh sách kho. Quyền duyệt không mở quyền xem đề xuất người khác.

## 4. Giới hạn quyền và công cụ AI

- `models/res_users.py` và `security/sgs_groups.xml` kiểm tra người dùng nội bộ, nhóm Chat User và phạm vi kho theo vai trò trong công ty phù hợp. Quyền truy cập dữ liệu kho gốc của Odoo vẫn có hiệu lực. Nhóm quản lý quyền `base.group_erp_manager` mới được chỉnh danh sách kho qua tài khoản thông thường.
- Draft Transfer Approver kế thừa Chat User. Người duyệt cần quyền cả hai kho. `security/ir.model.access.csv` và `security/transfer_rules.xml` giới hạn đề xuất theo người sở hữu và công ty. Quyền duyệt không cho phép xác nhận thay người khác.
- `services/chat_orchestrator.py` giới hạn bốn vòng gọi công cụ. Kết quả `ok` chứa dữ liệu, `needs_input` yêu cầu bổ sung thông tin hoặc chọn lại, `error` báo lỗi. Dùng `correlation_id` để đối chiếu khi có sự cố. Không ghi khóa, thông tin đăng nhập hay toàn bộ hội thoại vào báo cáo lỗi.
- `services/ai_adapter.py` chọn `ai/demo.py` cho bản nhóm. Ở chế độ trực tuyến, Gemini là đầu nối chính. Grok chỉ dự phòng khi được bật và cấu hình, trong phần thời gian còn lại của cùng yêu cầu. Đọc `services/prompts.py`, `providers/` và `ai/` khi thay đổi cách trao đổi với nhà cung cấp.

| Công cụ trong `services/tool_registry.py` | Đầu vào | Giới hạn |
| --- | --- | --- |
| `find_products` | `query`, tùy chọn `limit` | Tối đa 120 ký tự và 20 kết quả. Cần phân biệt biến thể trùng mã |
| `get_stock_summary` | `product_id`, `warehouse_id` | Dùng cùng hàm đọc tồn với bảng, kiểm tra quyền kho |
| `prepare_transfer_draft` | `product_id`, `source_warehouse_id`, `destination_warehouse_id`, `quantity` | Chỉ người duyệt. Tạo đề xuất chờ quyết định |

Mô hình chỉ có thể đề nghị các công cụ trên. Các thao tác xác nhận, hủy và tra cứu trạng thái đi qua yêu cầu riêng của người dùng. Không thực thi SQL hay mã do mô hình sinh.

## 5. Từ đề xuất đến phiếu nháp

```mermaid
sequenceDiagram
    actor U as Người duyệt
    participant C as Trợ lý SGS
    participant O as Điều phối Chat
    participant T as Dịch vụ điều chuyển
    participant R as Đề xuất
    participant P as Kho Odoo
    U->>C: Gửi lệnh
    C->>O: chat.send
    O->>T: prepare_transfer_draft
    T->>R: Kiểm tra kho và dùng lại đề xuất còn hạn nếu trùng
    R-->>C: Thẻ có số đề xuất, hạn, tồn nguồn và phiếu cũ nếu có
    alt Người dùng hủy
        C->>R: transfer.cancel
        R-->>C: cancelled
    else Người dùng xác nhận
        C->>R: transfer.confirm
        R->>R: Khóa, đọc lại, kiểm tra
        alt Lượng thiếu tăng
            R-->>C: pending, review_stock=true, chờ xác nhận lại
        else Còn hợp lệ
            R->>P: Tạo picking và move
            P-->>R: ID phiếu và trạng thái draft
            R-->>C: succeeded
        else Quá hạn hoặc thiếu quyền
            R-->>C: Từ chối, không tạo phiếu
        end
    end
```

`services/transfer_service.py` kiểm tra số lượng dương, hữu hạn, đúng độ chính xác đơn vị và hai kho khác nhau. Tuyến dùng loại điều chuyển nội bộ của kho nguồn. Phiếu nháp chỉ ghi nhu cầu, chưa bảo đảm đủ tồn khi xuất.

`services/transfer_service.py` khóa bản ghi `sgs.transfer.proposal` trước khi xác nhận hoặc hủy. `models/transfer_proposal.py` kiểm tra chuyển trạng thái. Đọc lại trạng thái sau khóa giúp lần xác nhận tiếp theo nhận kết quả hiện có. Máy chủ dùng điểm khôi phục giao dịch để hoàn tác phần tạo phiếu nếu kết quả sai. Dòng `stock.move` ghi `product_uom_qty`. Không cấp lượng đã thực hiện và không tự gọi `button_validate()`.

```mermaid
stateDiagram-v2
    [*] --> pending
    pending --> pending : Xem lại khi lượng thiếu tăng
    pending --> cancelled : Hủy hoặc thay thế
    pending --> expired : Máy chủ xác định quá hạn
    pending --> processing : Nhận quyền xử lý
    processing --> succeeded : Liên kết phiếu nháp
    processing --> failed : Ghi nhận lỗi thực thi
```

- Chỉ trình duyệt đã xác thực gửi ID đề xuất tới ba đường dẫn `proposal`. Dùng `sgs_confirm_proposal`, `sgs_cancel_proposal`, `sgs_get_proposal_status` trên mô hình #21. Không tạo thêm bộ đường dẫn `transfer` trùng chức năng.
- Thẻ chứa `source_stock` gồm tồn thực, lượng đã giữ và lượng thiếu. Nếu có `previous`, hiển thị mã phiếu cũ và nút mở. Chỉ nút **Tạo thêm phiếu mới** xác nhận tạo thêm một nháp cho yêu cầu trùng.
- Máy chủ khóa, kiểm tra chủ sở hữu, công ty, quyền, hai kho, hạn và tồn hiện tại. Nếu thiếu nhiều hơn, `pending` kèm `review_stock=true` yêu cầu người dùng xem lại, chưa có phiếu mới. Tạo thành công trả `succeeded` và `picking_state=draft` cùng ID và tên phiếu. Không diễn giải `confirmed` hay dữ liệu rỗng thành thành công.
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

Bản nhóm dùng thêm `docker-compose.team.yml`, cổng `18080` và DB `sgs_team_demo`. Xem [các bước thiết lập](sgs-team.md). Tệp `migrations/19.0.1.0.1/post-demo-stock.py` kiểm tra dữ liệu mẫu trước khi bổ sung tồn. Nếu đã có giao dịch hoặc số dư liên quan, không tự dựng lại kịch bản ban đầu.

## 7. Điểm bàn giao giữa năm người

| Người phụ trách theo kế hoạch | Phạm vi phối hợp | Bằng chứng cần bàn giao |
| --- | --- | --- |
| Quang | Dịch vụ chung #33, Dashboard #34, khung C.1 và nghiệp vụ #21 | Hợp đồng nhất quán, kiểm thử hồi quy, khóa và chống tạo phiếu trùng |
| Kiệt | SGS-13, SGS-20 | Lặp lại cài đặt trên 5 máy. Kiểm tra ChatPanel, thẻ xác nhận, hủy, tra cứu trạng thái và mở phiếu theo vai trò |
| Giang Anh | #29, SGS-16 và SGS-19 | Danh sách công cụ phía máy chủ, quyền từng vai trò và phản hồi khi thiếu thông tin hoặc nhà cung cấp lỗi |
| Khánh | Dữ liệu #19, API #20 và kết nối #30 | Dữ liệu thử, bốn đường dẫn dùng chung, xử lý phản hồi sai và tương thích #16/#21 |
| Nhã | #31, #32 và SGS-22 | Ma trận vai trò, nhiều phiên, mất mạng, số phiếu nháp và tồn trước/sau |

## 8. Lịch sử tích hợp và cách kiểm tra

Nền đã có phân quyền #10, nghiệp vụ điều chuyển #21, dịch vụ chung #33, Dashboard #34, Chat trong phiên #35, chọn Chat qua API #36 và thẻ xác nhận #38. Số PR khác số công việc Jira. Bảng dưới ghi các mốc tích hợp vào `staging`.

| PR | Phần được ghép | Kiểm tra khi phát triển tiếp |
| --- | --- | --- |
| [#40](https://github.com/domanhquang2006-ops/SGS/pull/40) | Tích hợp dữ liệu và API từ công việc #19, #20, thêm nâng cấp dữ liệu mẫu | Cài mới, nâng cấp lại, phản hồi sai không được báo thành công |
| [#41](https://github.com/domanhquang2006-ops/SGS/pull/41) | Hàm đọc tồn chung và ba công cụ | Đối chiếu số liệu cùng kho và từ chối công cụ ngoài danh sách |
| [#42](https://github.com/domanhquang2006-ops/SGS/pull/42) | Bộ kết nối AI, mô phỏng và giới hạn thời gian | Đổi vai trò, kiểm tra công cụ và thời gian chờ |
| [#43](https://github.com/domanhquang2006-ops/SGS/pull/43) | Compose nhóm, giao diện toàn màn hình, tra cứu đề xuất và hội thoại nhiều lượt | Thử mã trùng, đổi chế độ và mất phản hồi |
| [#39](https://github.com/domanhquang2006-ops/SGS/pull/39) | Dữ liệu kiểm thử dùng chung và kịch bản MVP | Kiểm tra quyền, tồn và số phiếu trước/sau |
| [#44](https://github.com/domanhquang2006-ops/SGS/pull/44) | Lớp giao tiếp nhà cung cấp và kiểm thử phản hồi | Thử lỗi với mô phỏng Gemini và Grok |

[Quy trình CI](../.github/workflows/ci.yml) chạy với PR vào `staging` và `main`, cùng lượt đẩy lên `staging`. [Nhật ký 2cbbbe8](https://github.com/domanhquang2006-ops/SGS/actions/runs/50979489552/job/157383872992) ghi kết quả sau lần nhập cuối.

| Bước | Bằng chứng và ý nghĩa |
| --- | --- |
| [Kiểm tra tĩnh](../scripts/ci/validate.py) | Kiểm tra cú pháp, đăng ký mô-đun, manifest và tệp XML, CSV |
| [Odoo](../scripts/ci/test_odoo.sh) | Cài mới 85/85. Bản nền trước lần ghép cuối 74/74. Nâng cấp lên mã mới 85/85 rồi nâng cấp lại 85/85. Ba lượt 85 chạy lại cùng bộ kiểm thử |
| Đồng thời POC-02 | Chạy riêng `tests/test_transfer_concurrency.py`. Xác nhận hai lần cho 1 phiếu, xác nhận trước hủy cho 1 phiếu, hủy trước xác nhận cho 0 phiếu. Tồn không đổi |
| [Chrome và HOOT](../scripts/ci/test_hoot.mjs) | 49/49 gồm 13 bài dịch vụ, 11 Dashboard và 25 Chat. Đọc báo cáo trình duyệt và đối chiếu số bài đã đăng ký |

CI dùng DB tạm và phản hồi nhà cung cấp mô phỏng. Cần nghiệm thu riêng trên năm máy, đo hiệu năng và kiểm tra nhà cung cấp thực trước khi đưa ra kết luận về môi trường vận hành. Workflow này không tự triển khai. Xem [quy trình nhánh cá nhân → staging → main](sgs-team.md).

## Đơn bán đa kho SGS-25 · FR-SAL-001/002

Trong Bán hàng → Báo giá, chọn **Kho xuất** cạnh khách hàng. Các cột Thực tế,
Đã giữ và Khả dụng trên dòng hàng dùng đơn vị bán của dòng đó. Chỉ tính hàng
của công ty tại vị trí nội bộ đang hoạt động dưới vị trí tồn của kho. Khả dụng
bằng thực tế trừ đã giữ. Giá trị âm được giữ nguyên. Đổi kho hoặc sản phẩm để
xem lại trước khi xác nhận. Đây là số liệu tại thời điểm đọc.

Dùng chế độ giữ chỗ khi xác nhận của kho SGS và chính sách giao từng phần.
Xác nhận SO tạo phiếu giao theo quy tắc Odoo. Chưa có hàng thì phiếu chờ
(`confirmed`). Nếu có một phần, giao lượng đã giữ và chọn tạo Backorder.
Khi hàng về, kiểm tra khả dụng trên phần còn lại rồi giao tiếp. Hủy trước giao
giải phóng giữ chỗ. Máy chủ khóa và đối chiếu tồn theo sản phẩm, vị trí, lô,
kiện và công ty lúc xuất. Tồn phải đủ cho mọi giữ chỗ, kể cả các đơn khác.
Điều chuyển AI của SGS-23 vẫn yêu cầu đủ toàn bộ. Quy tắc giao SO không áp
dụng cho phiếu độc lập dùng để tạo dữ liệu thử tồn âm của MVP.

## SGS-33 · Quét mã vạch bằng Odoo 19 Community

Vào **SGS → Quét mã vạch** với vai trò Kho hoặc Quản lý SCM. Chọn **Phiếu kho**
và nhập mã phiếu, hoặc **Kiểm kê** và nhập mã vị trí. Quét USB HID kết thúc
bằng Enter hoặc nhập tay và bấm **Ghi nhận**. Mỗi lần bật **Camera** nhận một
mã rồi đóng luồng hình. Cần quyền camera và HTTPS hoặc localhost. Odoo Web
cung cấp bộ đọc cùng ZXing dự phòng.

### Giao tiếp đề xuất với SGS-34

SGS-33 gọi qua `sgs.call`. Phản hồi giả lập chỉ dùng trong kiểm thử. Khi chưa
có controller SGS-34, mở phiếu thật sẽ báo dịch vụ chưa sẵn sàng. Cần đối
chiếu các trường sau với SGS-34 trước khi tích hợp.

| Lệnh | Đường dẫn đề xuất | Tham số |
| --- | --- | --- |
| `barcode.open` (đọc) | `/sgs/barcode/open` | `scope` là `picking` hoặc `inventory`, `reference` là mã phiếu hoặc vị trí trong công ty hiện tại |
| `barcode.scan` (ghi) | `/sgs/barcode/scan` | `scope`, `id` do lệnh mở trả về, `barcode` dạng chuỗi giữ số 0 ở đầu |

Phản hồi SGS gồm `status`, `data`, `error_code`, `message`, `correlation_id`.
Khi thành công, `data` gồm `id`, `reference`, `warehouse`, `operation`
(`incoming`, `outgoing`, `internal`, `inventory`) và toàn bộ `lines`.
Mỗi dòng gồm `id`, `sku`, `name`, `uom`, `done`, `demand`. Lệnh quét trả thêm
`line_id` để đánh dấu dòng vừa quét. Dùng `done` đã thực hiện theo máy chủ,
tách riêng lượng giữ chỗ. Kiểm kê trả số đã đếm và `demand = null`.
Phiếu có nhiều đơn vị tính hiển thị tổng số dòng đủ hàng.

Ví dụ với phiếu xuất đã giữ đủ 5 hộp, trước khi quét lần đầu `done` vẫn là 0.
Gửi `{"scope":"picking","id":4,"barcode":"00123"}` đến `barcode.scan`.
Sau khi ghi nhận một hộp, phản hồi dự kiến như sau.

```json
{
  "status": "ok",
  "data": {
    "id": 4, "reference": "WHC/OUT/04", "warehouse": "WHC", "operation": "outgoing",
    "line_id": 7,
    "lines": [
      {"id": 7, "sku": "SKU-7", "name": "Trà", "uom": "Hộp", "done": 1, "demand": 5}
    ]
  },
  "error_code": null, "message": "", "correlation_id": "example-scan-1"
}
```

Với `barcode.open`, gửi `{"scope":"picking","reference":"WHC/OUT/04"}` và
trả cùng cấu trúc, bỏ trường `line_id`. Mỗi dòng có ID riêng, kể cả khi
trùng SKU. Trình duyệt kiểm tra đúng các trường trên, từ chối dữ liệu thừa
và yêu cầu tải lại khi kết quả quét không khớp phiếu. Lỗi nghiệp vụ trả
`status = "error"`, `data = null` và mã lỗi trong `error_code`.

SGS-34 cần kiểm tra tài khoản, công ty, kho, trạng thái và dòng hàng trong
mỗi lệnh. Các lỗi `BARCODE_NOT_FOUND`, `WRONG_SKU`, `EXCEEDS_DEMAND` giữ
nguyên tiến độ. Khi mất phản hồi, dùng **Tải lại số lượng** để đối chiếu
trước khi quét tiếp. Nút này chỉ đọc. Xác nhận phiếu và duyệt kiểm kê
thực hiện ở màn hình nghiệp vụ tương ứng.
