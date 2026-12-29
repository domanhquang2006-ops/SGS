# SGS — Kiến trúc giải pháp và thiết kế tích hợp AI

Bản tích hợp `staging` tại `2cbbbe8` ngày 22/12/2026. Mục 17 và [luồng thực thi](sgs-integration.md) mô tả mã hiện có. Các mô hình mở rộng, sơ đồ đích và tiêu chí thiết kế ở phần khác phục vụ đối chiếu yêu cầu. Bộ kiểm thử dùng phản hồi AI mô phỏng.
Vai trò phụ trách: Solution Architect — Kiến trúc sư giải pháp.

## 1. Mục tiêu tài liệu

Mô tả cấu trúc hệ thống SGS, trách nhiệm từng thành phần, luồng dữ liệu,
cách tích hợp AI và các điều kiện cần kiểm chứng trước khi triển khai.

Tài liệu giúp người phát triển xác định vị trí triển khai chức năng,
người kiểm thử xác định các tình huống cần kiểm tra và nhóm thống nhất
những quyết định kỹ thuật.

Đọc [luồng nghiệp vụ, hợp đồng và điểm ghép](sgs-integration.md) trước khi sửa mã. Mục 19 ghi ràng buộc Odoo, mục 20 ghi các hợp đồng thiết kế. Khi triển khai, đối chiếu thêm `contracts.js` và hàm xử lý ở máy chủ.

## 2. Nguồn và trạng thái xác minh

Nguồn đề tài:
[Hệ thống SCM và Kho vận Thông minh trên Odoo & AI](../report/Hệ%20thống%20SCM%20và%20Kho%20vận%20Thông%20minh%20trên%20Odoo%20%26%20AI-1.pdf)

| Nội dung | Nguồn | Trạng thái |
| --- | --- | --- |
| Bán hàng, kho, mua hàng và kế toán | Trang 2 | Đã xác minh trong đề tài |
| Quy trình nhận đơn, giữ chỗ, điều phối, soạn hàng, bổ sung hàng | Trang 6 | Đã xác minh trong đề tài |
| Kiến trúc dữ liệu, cầu nối và dịch vụ AI | Trang 8 | Đã xác minh trong đề tài |
| Dự báo, Copilot, đánh giá nhà cung cấp, phát hiện bất thường | Trang 9 | Đã xác minh trong đề tài |
| Bốn nhóm người dùng trực tiếp | Trang 12 | Đã xác minh trong đề tài |
| Cài và nâng cấp SGS trên Odoo 19 Community | [CI 2cbbbe8](https://github.com/domanhquang2006-ops/SGS/actions/runs/50979489552) đạt 85 Python mỗi lượt bản mới, 49 HOOT, 3 tình huống đồng thời | Cần nghiệm thu riêng trên từng máy |
| Hiệu năng và hiệu quả kinh doanh | Chưa có kết quả đo của SGS | Chưa kiểm tra |

Các số liệu hiệu quả trong đề tài không được xem là kết quả của SGS
hoặc tiêu chí nghiệm thu đã thống nhất.

## 3. Trách nhiệm của Architect

- Chuyển yêu cầu nghiệp vụ thành thiết kế thành phần và luồng xử lý.
- Xác định ranh giới giữa Odoo, mô-đun tùy chỉnh và dịch vụ AI.
- Thiết kế đường đi của dữ liệu và các điểm tích hợp.
- Xác định yêu cầu xác thực, phân quyền và kiểm tra dữ liệu.
- Ghi nhận lựa chọn kỹ thuật, phương án thay thế và hệ quả.
- Phối hợp với người phụ trách nghiệp vụ, Odoo, AI và kiểm thử.
- Cập nhật thiết kế khi nhóm phê duyệt thay đổi.

Architect phối hợp xác định yêu cầu; không tự thay đổi phạm vi sản phẩm
hoặc thay thế phần đặc tả nghiệp vụ của nhóm.

## 4. Phạm vi nghiệp vụ

Đề tài hướng đến:

1. Tiếp nhận đơn hàng từ các kênh bán.
2. Giữ chỗ và quản lý tồn kho.
3. Điều phối hàng giữa các kho.
4. Soạn hàng và kiểm tra bằng mã vạch.
5. Đề xuất hoặc thực hiện bổ sung hàng theo quy tắc.
6. Hỗ trợ quản lý bằng AI và dữ liệu nghiệp vụ.

Các năng lực AI gồm:

- Dự báo nhu cầu.
- Trợ lý hội thoại kết hợp truy xuất tài liệu.
- Đánh giá nhà cung cấp.
- Phát hiện bất thường.

Nhóm cần xác nhận chức năng của phiên bản đầu tiên. Tài liệu này giữ
đầy đủ định hướng đề tài, chưa tự phân loại chức năng thành ngoài phạm vi.

## 5. Kiến trúc thành phần

Dashboard và Chat cùng gọi dịch vụ `sgs` trong trình duyệt. Bộ đăng ký ánh xạ tên tính năng sang đường dẫn và hợp đồng. Odoo xác thực, kiểm tra quyền và xử lý tồn kho. Bộ điều phối Chat và bộ kết nối AI nằm trong addon `sgs`. Bảng dưới là thiết kế đích, gồm cả kho tài liệu dự kiến.

| Thành phần | Trách nhiệm |
| --- | --- |
| Giao diện Odoo và chat | Nhận yêu cầu, hiển thị thông tin, xác nhận và kết quả |
| Mô-đun SGS trong Odoo | Điều phối nghiệp vụ và tích hợp, quản lý đề xuất thao tác |
| Lớp nghiệp vụ Odoo | Kiểm tra và thực hiện các thay đổi chứng từ |
| Lớp cầu nối AI | Chuẩn hóa yêu cầu, giới hạn công cụ, gọi AI và kiểm tra kết quả |
| Dịch vụ AI | Xử lý ngôn ngữ, dự báo, chấm điểm và phân tích bất thường |
| PostgreSQL của Odoo | Lưu dữ liệu nghiệp vụ chính thức |
| Kho tài liệu truy xuất | Lưu tài liệu được phép dùng cho câu trả lời có dẫn nguồn |

Odoo là System of Record — hệ thống giữ dữ liệu nghiệp vụ chính thức.
AI hỗ trợ phân tích và đề xuất; không tự quyết định số liệu tồn kho.

Dịch vụ AI tách biệt về trách nhiệm với nghiệp vụ Odoo. Việc triển khai
thành tiến trình riêng cần được kiểm chứng qua thử nghiệm kết nối.

## 6. Ranh giới xử lý

### Xử lý bằng nghiệp vụ xác định

- Kiểm tra quyền truy cập.
- Kiểm tra sản phẩm, kho, đơn vị tính và số lượng.
- Kiểm tra trạng thái chứng từ.
- Tính số liệu nghiệp vụ theo quy tắc đã thống nhất.
- Thực hiện giữ chỗ, điều chuyển và mua hàng.
- Kiểm tra điều kiện thực hiện và chống thao tác trùng.

### Xử lý bằng AI

- Diễn giải yêu cầu bằng ngôn ngữ tự nhiên.
- Hỏi bổ sung thông tin còn thiếu.
- Tóm tắt và giải thích kết quả từ công cụ.
- Tạo đề xuất để người dùng xem xét.
- Dự báo và phát hiện dấu hiệu bất thường.

AI không nhận quyền thực thi mã Python, SQL hoặc tên phương thức Odoo
tùy ý do người dùng cung cấp.

## 7. Luồng đọc dữ liệu qua trợ lý

1. Người dùng gửi câu hỏi trong phiên đăng nhập Odoo.
2. Máy chủ xác định người dùng và phạm vi dữ liệu.
3. AI diễn giải ý định hoặc yêu cầu bổ sung thông tin.
4. Máy chủ kiểm tra công cụ và tham số được đề nghị.
5. Công cụ đọc dữ liệu qua lớp nghiệp vụ và ORM của Odoo.
6. Kết quả được giới hạn theo quyền người dùng.
7. AI giải thích kết quả và giao diện hiển thị câu trả lời.

Kết quả phải phân biệt được không có dữ liệu, không đủ quyền và lỗi hệ thống.
Không dùng câu trả lời tự sinh để thay thế số liệu truy vấn thất bại.

## 8. Luồng ghi dữ liệu qua trợ lý

Tình huống tham chiếu: đề xuất tạo phiếu điều chuyển nội bộ.

1. Người dùng nêu yêu cầu.
2. Hệ thống thu thập sản phẩm, số lượng, kho nguồn và kho đích.
3. Máy chủ kiểm tra quyền và điều kiện nghiệp vụ ban đầu.
4. Hệ thống tạo đề xuất gắn với người dùng và nội dung cụ thể.
5. Giao diện hiển thị đề xuất để xác nhận hoặc hủy.
6. Khi xác nhận, máy chủ kiểm tra lại quyền và dữ liệu hiện tại.
7. Odoo thực hiện đúng hành động được phê duyệt.
8. Hệ thống trả trạng thái thực tế và ghi nhật ký.

Tạo phiếu nháp, xác nhận phiếu và hoàn tất dịch chuyển là các hành động
khác nhau; quyền và điều kiện phải được xác định riêng.

Đề xuất đã thực hiện hoặc bị hủy không được thực hiện lại.
Đề xuất thay đổi nội dung phải được người dùng xác nhận lại.

## 9. Tích hợp và hợp đồng dữ liệu

Mỗi công cụ cần xác định:

- Mục đích và thao tác đọc hoặc ghi.
- Tham số bắt buộc, kiểu dữ liệu và giới hạn giá trị.
- Quyền người gọi và phạm vi công ty/kho.
- Cấu trúc kết quả thành công.
- Các trường hợp lỗi.
- Điều kiện xác nhận và chống thực hiện trùng.
- Trường thông tin được phép gửi cho AI.

MCP là hướng tích hợp được nêu trong đề tài. Cần xác định vị trí máy chủ,
máy khách, cơ chế xác thực và danh sách công cụ qua thử nghiệm trước
khi coi thiết kế kết nối là đã hoàn tất.

Với sự kiện từ kênh bán, cần có định danh nguồn và sự kiện để xử lý
gửi lại; không mặc định rằng mỗi webhook chỉ đến một lần.

## 10. Phân quyền đề xuất

| Nhóm người dùng | Phạm vi nghiệp vụ cần xác nhận |
| --- | --- |
| Nhân viên kho | Xem và xử lý công việc tại kho được phân công |
| Chuyên viên thu mua | Xem đề xuất bổ sung và xử lý nghiệp vụ mua hàng |
| Quản lý chuỗi cung ứng | Xem tổng hợp, cảnh báo và phê duyệt theo thẩm quyền |
| Kế toán/vận hành | Xem, đối soát thông tin thuộc nhiệm vụ được giao |

Đây là ma trận định hướng, chưa phải cấu hình quyền đã được phê duyệt.

Quyền dùng công cụ AI không được mở rộng quyền dữ liệu của người dùng.
Mỗi công cụ phải kiểm tra quyền đọc/ghi và phạm vi bản ghi tương ứng.

## 11. Bảo vệ dữ liệu

- Giới hạn dữ liệu gửi ra dịch vụ AI theo nhu cầu tác vụ.
- Không đưa khóa API, mật khẩu hoặc token vào mã nguồn và nhật ký.
- Xác định quyền truy cập và thời gian lưu lịch sử hội thoại.
- Tài liệu truy xuất phải tuân theo phạm vi được phép xem.
- Nội dung người dùng, tài liệu truy xuất và đầu ra AI được xem là dữ liệu
  không đáng tin cậy, không có quyền thay đổi chính sách hệ thống.
- Đường thực thi công cụ nghiệp vụ sử dụng ORM theo quyền người dùng.
- Đường xuất dữ liệu phục vụ phân tích phải được thiết kế riêng; không cấp
  truy cập cơ sở dữ liệu trực tiếp cho LLM.

## 12. Xử lý lỗi và vận hành

| Tình huống | Hành vi đề xuất |
| --- | --- |
| AI hết thời gian chờ | Thông báo thất bại, không thực hiện thao tác chưa xác nhận |
| Kết quả AI sai cấu trúc | Từ chối thực thi, ghi nhận lỗi đã lọc thông tin nhạy cảm |
| Người dùng thiếu quyền | Dừng hành động, không tiết lộ dữ liệu bị hạn chế |
| Dữ liệu thay đổi sau đề xuất | Kiểm tra lại; yêu cầu xác nhận mới nếu nội dung thay đổi |
| Yêu cầu ghi được gửi lại | Nhận diện yêu cầu cũ và tránh thực hiện hai lần |
| Không đủ dữ liệu dự báo | Thông báo giới hạn, không trình bày dự báo như kết quả chắc chắn |
| Lỗi giao dịch nghiệp vụ | Không báo thành công; trả trạng thái thực tế |

Nhật ký cần liên kết yêu cầu, người dùng, hành động và kết quả bằng một
mã tương quan; hạn chế ghi nội dung hội thoại và dữ liệu nhạy cảm.

## 13. Quyết định kiến trúc cần kiểm chứng

| Nội dung | Trạng thái và việc cần làm |
| --- | --- |
| Odoo 19 Community | Đã cài và nâng cấp trong Docker. Lặp lại trên 5 máy theo SGS-13 |
| Barcode, Batch Picking và kế toán | Kiểm tra tính sẵn có, giấy phép và phụ thuộc trên bản dùng |
| FastAPI | Phương án dịch vụ AI trong đề tài; cần thử kết nối |
| Celery/Redis | Đánh giá nhu cầu tác vụ nền và cách vận hành |
| PostgreSQL Read Replica | Đánh giá nhu cầu phân tích, độ trễ và quyền truy cập |
| Vector DB/RAG | Xác định tài liệu nguồn, phân quyền và cách cập nhật |
| Prophet/XGBoost | Đánh giá theo dữ liệu thực tế và phương pháp cơ sở |
| MCP | Thử một công cụ đọc và một luồng ghi có xác nhận |
| Lịch triển khai | Đối chiếu kế hoạch 12 tuần trong đề tài với lịch lớp |

Chỉ đưa công nghệ vào cấu hình chạy chung sau khi có bằng chứng thử và nhu cầu cụ thể.

## 14. Kiểm chứng thiết kế

Các tình huống cần phối hợp với người kiểm thử:

1. Truy vấn hợp lệ trả dữ liệu đúng phạm vi.
2. Người dùng không đọc được dữ liệu ngoài quyền.
3. Thao tác ghi không chạy khi chưa xác nhận.
4. Người dùng hủy thì dữ liệu nghiệp vụ không thay đổi.
5. Gửi lại xác nhận không tạo thêm chứng từ.
6. Quyền hoặc dữ liệu thay đổi phải được phát hiện trước khi ghi.
7. AI lỗi không làm sai trạng thái giao dịch Odoo.
8. Tài liệu truy xuất không làm lộ dữ liệu ngoài quyền.
9. Dự báo được đánh giá trên dữ liệu tách khỏi dữ liệu huấn luyện.
10. Kết quả công cụ và trạng thái chứng từ có thể đối chiếu bằng bằng chứng.

Kết quả thực thi và bằng chứng sẽ được bổ sung sau khi có thử nghiệm.

## 15. Công việc tiếp theo của Architect

1. Đối chiếu SGS-13 trên 5 máy và kiểm tra nâng cấp có giữ cả DB lẫn tệp đính kèm.
2. Ghép dữ liệu thử #19, API #20 và dịch vụ đề xuất #21 trong môi trường biệt lập. Kiểm tra trạng thái trả về với `contracts.js`.
3. Kiểm thử ba công cụ được phép và quyền theo kho. Giữ `CHAT_API_READY` tắt tới khi cả bốn đường dẫn chat và đề xuất đạt kiểm thử.
4. Chốt điểm mở Chat của SGS-20, kiểm tra thẻ xác nhận, hủy, hết hạn và khôi phục sau mất mạng với hai vai trò.
5. Bàn giao bằng chứng cho QA theo [kế hoạch kiểm thử](tester.md). Quyết định công nghệ mở rộng dựa trên phạm vi và kết quả POC.

## 16. Tài liệu tham khảo kỹ thuật

Các liên kết dưới đây là nguồn để tiếp tục kiểm chứng, không thay thế
bằng chứng trên môi trường SGS:

- [Odoo 19 — Security](https://www.odoo.com/documentation/19.0/developer/reference/backend/security.html)
- [Odoo 19 — ORM](https://www.odoo.com/documentation/19.0/developer/reference/orm.html)
- [Odoo 19 — Restrict data access](https://www.odoo.com/documentation/19.0/developer/tutorials/restrict_data_access.html)

## 17. Kiến trúc mã nguồn tích hợp

### 17.1. Cây thư mục

Cây dưới đây liệt kê các tệp nguồn trong [addon sgs](../odoo_addons/sgs). Các đường dẫn dùng dấu phẩy nhóm những tệp cùng cấp.

```text
odoo_addons/sgs/
├── __init__.py, __manifest__.py
├── controllers/
│   └── __init__.py, dashboard.py, chat_controller.py
├── models/
│   └── __init__.py, res_users.py, ir_http.py, product_product.py, transfer_proposal.py
├── security/
│   └── sgs_groups.xml, ir.model.access.csv, transfer_rules.xml
├── demo/
│   └── warehouse_demo.xml, product_demo.xml
├── migrations/19.0.1.0.1/post-demo-stock.py
├── services/
│   ├── __init__.py, inventory_service.py, transfer_service.py, tool_registry.py
│   ├── chat_orchestrator.py, ai_adapter.py, prompts.py
│   ├── ai/
│   │   ├── __init__.py, demo.py, gemini_provider.py, grok_provider.py
│   │   └── system_prompt.py, tool_schemas.py
│   └── providers/
│       └── __init__.py, gemini.py, grok.py
├── views/
│   └── res_users_views.xml, dashboard.xml
├── static/
│   ├── src/
│   │   ├── core/
│   │   │   ├── contracts.js, feature_registry.js
│   │   │   └── api_client.js, sgs_service.js
│   │   ├── components/
│   │   │   └── controls.js, controls.xml
│   │   ├── dashboard/
│   │   │   └── dashboard.js, dashboard.xml, dashboard.scss
│   │   └── chat/
│   │       ├── chat_features.js, chat_session.js
│   │       └── chat_panel.js, chat_panel.xml, chat_panel.scss
│   └── tests/
│       └── sgs_service.test.js, dashboard.test.js, chat_panel.test.js
└── tests/
    ├── __init__.py, common.py, test_auth.py, test_dashboard.py
    ├── test_ai_adapter.py, test_ai_providers.py, test_chat_availability.py
    ├── test_chat_controller.py, test_tool_registry.py, test_mvp_base_data.py
    └── test_mvp_qa.py, test_transfer_proposal.py, test_transfer_concurrency.py
```

### 17.2. Trách nhiệm và giới hạn

| Vị trí | Trách nhiệm |
| --- | --- |
| `__init__.py`, `__manifest__.py` | Nạp gói Python, phụ thuộc, XML, tài nguyên cho giao diện và bộ kiểm thử riêng biệt |
| `security`, `models/res_users.py`, `views/res_users_views.xml` | Nhóm SGS, quyền sửa danh sách kho, kiểm tra người dùng, công ty và kho |
| `controllers/chat_controller.py`, `models/ir_http.py` | Phiên Odoo, cờ khả dụng, kiểm tra đầu vào và chuyển yêu cầu cho bộ điều phối |
| `services/inventory_service.py`, `tool_registry.py` | Đọc tồn dùng chung và giới hạn công cụ theo quyền |
| `services/chat_orchestrator.py`, `ai_adapter.py`, `providers/`, `ai/` | Chọn cách hiểu lệnh, giới hạn thời gian và vòng gọi công cụ |
| `services/transfer_service.py`, `models/transfer_proposal.py` | Kiểm tra tuyến, lập đề xuất, khóa bản ghi và tạo phiếu nháp |
| `demo/`, `models/product_product.py`, `migrations/` | Kho, tài khoản, giao dịch mẫu và bổ sung dữ liệu khi nâng cấp |
| `views/dashboard.xml`, `controllers/dashboard.py` | Menu và hành động Odoo, API đọc tồn theo quyền |
| `core/contracts.js`, `feature_registry.js` | Xác thực đầu vào, đầu ra và đăng ký khóa tính năng duy nhất |
| `core/api_client.js`, `sgs_service.js` | Gửi RPC, giới hạn thông báo lỗi, điều phối yêu cầu theo ID đề xuất |
| `components`, `dashboard` | Bộ chọn kho, tìm kiếm, trạng thái tải, chỉ số, bảng và chi tiết |
| `chat_features.js`, `chat_session.js` | Đăng ký bốn thao tác, quản lý vòng đời hội thoại và chọn nguồn dữ liệu |
| `chat_panel.js/xml/scss` | Xử lý bàn phím, hiển thị, bố cục thích ứng |
| `tests`, `static/tests` | Kiểm thử phía Odoo và phía trình duyệt bằng HOOT |

### 17.3. Hướng phụ thuộc

OWL gọi `sgs.call(key, payload)`. Chỉ lớp giao tiếp gửi RPC. Kiểm tra trên trình duyệt hỗ trợ trải nghiệm người dùng. Máy chủ kiểm tra lại quyền, tham số và nghiệp vụ cho từng lần gọi.

[Sơ đồ tích hợp](sgs-integration.md) theo sát đường đi từ giao diện tới các dịch vụ Odoo và phiếu nháp.

### 17.4. Nguyên tắc tổ chức

- Khởi đầu bằng một mô-đun Odoo SGS; chỉ tách mô-đun khi có ranh giới
  chức năng hoặc phụ thuộc rõ ràng.
- Tái sử dụng và mở rộng nghiệp vụ chuẩn đã kiểm chứng của Odoo.
- Không tạo bản sao bảng sản phẩm, kho hoặc đơn hàng chỉ để phục vụ chat.
- Không tạo trước các lớp repository, adapter hoặc base class nếu chưa
  giải quyết một nhu cầu cụ thể.
- MCP, dự báo, truy xuất tài liệu, hàng đợi và kết nối sàn được bố trí
  thêm sau khi chốt phạm vi và kết quả thử nghiệm.
- Phụ thuộc, dữ liệu nạp và tài nguyên giao diện của mô-đun phải được
  khai báo trong manifest khi triển khai.

### 17.5. Thứ tự dựng mã nguồn

1. Kiểm chứng môi trường và mô-đun Odoo tối thiểu có thể cài đặt.
2. Hoàn thiện quyền và một nghiệp vụ đọc dữ liệu.
3. Bổ sung giao diện chat và kết nối AI với dữ liệu tối thiểu.
4. Thêm một thao tác ghi có xác nhận và chống thực hiện trùng.
5. Kiểm thử luồng thành công, thiếu quyền, hủy và lỗi tích hợp.
6. Mở rộng các năng lực còn lại theo phạm vi nhóm đã phê duyệt.

Tham khảo cấu trúc mô-đun:
- https://www.odoo.com/documentation/19.0/developer/tutorials/server_framework_101/01_architecture.html
- https://www.odoo.com/documentation/19.0/developer/reference/backend/module.html
- https://www.odoo.com/documentation/19.0/developer/tutorials/define_module_data.html

## 18. Đề xuất MVP: Tra cứu tồn kho và lập phiếu điều chuyển nháp

Đường đọc tồn và xác nhận đề xuất đã nối với Odoo. Dùng các tiêu chí sau để nghiệm thu lại khi thay đổi vai trò, dữ liệu kho hoặc nhà cung cấp AI.

### 18.1. Mục tiêu và giá trị

Cho phép người dùng hỏi tồn kho bằng tiếng Việt và lập phiếu điều chuyển
nháp giữa hai kho qua chatbot, có kiểm tra quyền và xác nhận trước khi ghi.

Luồng này giúp chứng minh chatbot có thể sử dụng dữ liệu nghiệp vụ thật
và hỗ trợ một công việc kho vận cụ thể.

### 18.2. Phạm vi phiên bản đầu

Bao gồm:

- Mô-đun SGS có thể cài đặt trên Odoo 19 Community.
- Giao diện chat bên trong Odoo, sử dụng phiên đăng nhập hiện tại.
- Tìm sản phẩm và hỏi lại khi kết quả không rõ ràng.
- Tra cứu số liệu tồn tại kho được phép xem.
- Đề xuất lập phiếu điều chuyển nháp cho một sản phẩm mỗi yêu cầu.
- Hiển thị thông tin và nhận xác nhận trước khi tạo phiếu.
- Kiểm tra lại quyền và điều kiện nghiệp vụ khi thực thi.
- Trả mã phiếu, trạng thái và liên kết mở phiếu sau khi tạo thành công.
- Xử lý thiếu dữ liệu, thiếu quyền, hủy, gửi trùng và lỗi AI.

Giới hạn đề xuất:

- Một công ty, hai kho và sản phẩm không quản lý lô/sê-ri.
- Sử dụng đơn vị tính mặc định của sản phẩm.
- Chatbot dừng ở tạo phiếu nháp; không tự xác nhận, giữ chỗ hoặc hoàn tất
  dịch chuyển hàng.
- Không hỗ trợ điều chuyển liên công ty trong phiên bản đầu.

Các năng lực dự báo, RAG, đánh giá nhà cung cấp, phát hiện bất thường,
kết nối sàn và vận chuyển vẫn thuộc định hướng đề tài. Việc bố trí chúng
sau MVP phải được nhóm/người hướng dẫn chấp thuận, không mặc định loại bỏ.

### 18.3. Tình huống sử dụng chính

1. Quản lý kho hỏi tồn kho của sản phẩm X tại kho A.
2. Chatbot xác định đúng sản phẩm và kho; hỏi lại nếu chưa rõ.
3. Máy chủ đọc số liệu Odoo theo quyền người dùng.
4. Chatbot trả số liệu, đơn vị tính, kho và thời điểm truy vấn.
5. Người dùng yêu cầu lập phiếu chuyển một số lượng từ A sang B.
6. Máy chủ kiểm tra dữ liệu và tạo đề xuất chờ xác nhận.
7. Giao diện hiển thị sản phẩm, số lượng, đơn vị tính, kho nguồn,
   kho đích và hành động “Tạo phiếu nháp”.
8. Người dùng xác nhận hoặc hủy.
9. Nếu xác nhận, máy chủ kiểm tra lại và tạo phiếu nháp.
10. Hệ thống trả kết quả thực tế; người dùng mở phiếu để xử lý tiếp
    bằng quy trình Odoo.

Không diễn đạt số lượng trên phiếu nháp là số lượng đã được giữ chỗ.

### 18.4. Quyết định kiến trúc đề xuất cho MVP

| Quyết định | Lý do | Sự đánh đổi |
| --- | --- | --- |
| Một mô-đun SGS trong Odoo | Tập trung nghiệp vụ và quyền trong cùng ứng dụng | Phải kiểm soát thời gian chờ khi gọi AI |
| Gọi nhà cung cấp AI qua lớp tích hợp Python trong mô-đun | Giảm số tiến trình cần vận hành cho luồng đầu | Chưa tách triển khai AI độc lập |
| Chưa triển khai ai_service riêng trong MVP | Luồng đầu chỉ cần diễn giải và gọi công cụ | Cần đánh giá lại khi thêm dự báo hoặc tác vụ dài |
| Chỉ tạo phiếu nháp qua chatbot | Giới hạn thao tác ghi và giữ bước xử lý kho rõ ràng | Người dùng tiếp tục hoàn tất trong Odoo |
| Xác nhận bằng nút giao diện | Gắn xác nhận với đúng đề xuất do máy chủ lưu | Cần quản lý trạng thái đề xuất |
| Chưa dùng RAG cho số liệu tồn | Số liệu được lấy trực tiếp qua công cụ Odoo | Chưa hỗ trợ hỏi đáp tài liệu |

Hiện Odoo chạy mã điều phối ngay trong addon. Bản mô phỏng cần hai dịch vụ Odoo và PostgreSQL. Tách dịch vụ AI thành tiến trình riêng là phương án mở rộng.

MCP được đề tài nêu rõ nhưng chưa được xác định mức bắt buộc cho phiên bản
đầu. Nếu nhóm/người hướng dẫn yêu cầu MCP ngay trong MVP, phải bổ sung
thiết kế kết nối và thử nghiệm trước khi chốt kiến trúc này.

### 18.5. Điểm vào và đường đi dữ liệu

Giao diện chat gửi yêu cầu đến điểm vào của mô-đun SGS trong Odoo.

- Điểm vào xác thực phiên, kiểm tra cấu trúc và giới hạn đầu vào.
- Lớp điều phối hội thoại lựa chọn ngữ cảnh và gọi AI khi cần.
- Bộ thực thi công cụ chỉ nhận tên công cụ được cho phép.
- Phương thức nghiệp vụ kiểm tra quyền, dữ liệu và trạng thái.
- Dữ liệu được đọc/ghi qua ORM trong ngữ cảnh người dùng hiện tại.
- Kết quả công cụ được trả lại AI khi cần diễn giải.
- Kết quả tạo phiếu và liên kết phiếu do máy chủ cung cấp trực tiếp,
  không phụ thuộc vào việc AI diễn giải thành công.

Không nhận danh tính hoặc quyền người dùng do AI tự khai báo.
Dịch vụ AI không có kết nối trực tiếp đến PostgreSQL.

Nhà cung cấp/model, phương thức gọi API và phiên bản phụ thuộc cần được
chọn dựa trên nghiên cứu và thử nghiệm, trước khi đánh dấu sẵn sàng.

### 18.6. Hợp đồng công cụ dự kiến

Đây là tên giao diện do SGS đề xuất, không phải tên model/phương thức
Odoo đã được xác minh.

| Công cụ | Đầu vào chính | Đầu ra chính |
| --- | --- | --- |
| find_products | Từ khóa sản phẩm | Danh sách định danh, mã, tên và đơn vị tính được phép xem |
| get_stock_summary | Định danh sản phẩm và kho | Số liệu tồn đã định nghĩa, đơn vị tính, phạm vi và thời điểm đọc |
| prepare_transfer_draft | Sản phẩm, kho nguồn/đích, số lượng | Định danh đề xuất và nội dung chờ xác nhận |

Máy chủ kiểm tra:

- Định danh tồn tại và nằm trong quyền truy cập. Kho, loại hoạt động và
  vị trí nguồn/đích phải thuộc công ty hiện tại theo phạm vi MVP; sản phẩm
  được phép thuộc công ty hiện tại hoặc dùng chung với company_id = False.
- Số lượng là số hợp lệ, lớn hơn không, đúng độ chính xác đơn vị tính.
- Kho nguồn khác kho đích.
- Sản phẩm thuộc phạm vi hỗ trợ.
- Tuyến điều chuyển và cấu hình kho đáp ứng luồng đã chọn.

Tồn thực tế, lượng đã giữ chỗ và lượng khả dụng phải được phân biệt rõ.
Công thức và phạm vi vị trí kho được xác minh với người phụ trách Odoo;
không tự dùng một trường hoặc phép trừ chưa kiểm chứng.

Thao tác thực thi đề xuất không được cung cấp như công cụ ghi tự do cho AI.
Giao diện xác nhận gửi định danh đề xuất đến máy chủ để xử lý.

Kết quả công cụ chứa trạng thái, dữ liệu hoặc mã lỗi và mã tương quan.
Lỗi nội bộ không trả nguyên traceback hoặc thông tin kết nối cho AI.

### 18.7. Hội thoại và xác nhận

Trạng thái đề xuất:

- Đang thu thập thông tin.
- Chờ người dùng xác nhận.
- Đang xử lý.
- Thành công.
- Đã hủy.
- Hết hiệu lực.
- Thất bại.

Máy chủ lưu người sở hữu, tham số nghiệp vụ, trạng thái và kết quả.
Mỗi đề xuất chỉ được tạo tối đa một phiếu nháp, kể cả khi có yêu cầu
xác nhận đồng thời hoặc gửi lại.

Đề xuất có hiệu lực 10 phút theo cấu hình khởi đầu được đề xuất.
Thay đổi sản phẩm, số lượng hoặc kho tạo đề xuất mới và yêu cầu xác nhận lại.

Khi thực thi phải kiểm tra lại quyền, cấu hình và điều kiện nghiệp vụ.
Nếu điều kiện không còn đáp ứng thì không tạo phiếu và thông báo lý do.

Thông tin nghiệp vụ được lưu trong Odoo. Hội thoại chỉ gửi các lượt liên
quan đến tác vụ hiện tại cho AI; chính sách lưu/xóa hội thoại phải được
nhóm chốt trước khi sử dụng dữ liệu thật.

### 18.8. Phân quyền MVP

| Hành động | Nhân viên kho | Quản lý được cấp quyền |
| --- | --- | --- |
| Hỏi tồn kho | Trong phạm vi được phân công | Trong phạm vi được phân công |
| Xem đề xuất | Đề xuất của chính mình | Đề xuất của chính mình |
| Xác nhận tạo phiếu nháp | Không cấp trong MVP đề xuất | Có, nếu đủ quyền nghiệp vụ |
| Xác nhận/hoàn tất điều chuyển qua chatbot | Không | Không |

Hai kho cùng công ty không đồng nghĩa mọi người dùng đều được truy cập
cả hai. Quyền đối với nguồn và đích phải được kiểm tra riêng.

Không mặc định có sẵn quy tắc giới hạn người dùng theo kho trong Odoo.
Cách thực thi giới hạn này cần được nghiên cứu và kiểm thử.

### 18.9. Ngữ cảnh gửi AI và hành vi khi lỗi

Chỉ gửi thông tin cần cho tác vụ: câu hỏi, kết quả tìm sản phẩm, kho được
phép sử dụng, số liệu tồn liên quan và định nghĩa công cụ.

Không gửi khóa API, mật khẩu, thông tin kết nối cơ sở dữ liệu, dữ liệu
khách hàng hoặc giá vốn không cần thiết cho luồng này.

- Nhiều sản phẩm trùng tên: yêu cầu người dùng chọn.
- Thiếu kho hoặc số lượng: hỏi bổ sung.
- Thiếu quyền: từ chối, không tiết lộ số liệu bị hạn chế.
- AI lỗi hoặc trả công cụ không hợp lệ: không thực hiện nghiệp vụ.
- Người dùng hủy: không tạo chứng từ kho.
- Gửi lại xác nhận: trả kết quả đã có, không tạo thêm phiếu.
- AI lỗi sau khi tạo phiếu: vẫn hiển thị kết quả máy chủ đã ghi nhận.
- Chưa xác định kết quả thực thi: tra lại đề xuất trước khi cho phép thử lại.

### 18.10. Ánh xạ yêu cầu và tiêu chí nghiệm thu

Các mã MVP dưới đây là định danh cục bộ, cần liên kết sang SRS khi nhóm
ban hành mã yêu cầu chính thức.

| Mã | Yêu cầu | Cách kiểm chứng |
| --- | --- | --- |
| MVP-01 | Mô-đun SGS cài được trên Odoo 19 Community | Cài trên môi trường thử và mở được giao diện chat |
| MVP-02 | Trả tồn đúng sản phẩm, kho và quyền | Đối chiếu bộ dữ liệu cố định với Odoo trong cùng phạm vi |
| MVP-03 | Hỏi lại khi sản phẩm không rõ | Dữ liệu thử có sản phẩm trùng tên; chưa đọc/ghi nhầm sản phẩm |
| MVP-04 | Chỉ ghi sau xác nhận | Trước xác nhận không có phiếu; sau xác nhận có đúng một phiếu nháp |
| MVP-05 | Hủy không tạo phiếu | Kiểm tra không phát sinh chứng từ kho từ đề xuất đã hủy |
| MVP-06 | Không vượt quyền | Tài khoản hạn chế không đọc kho khác hoặc dùng đề xuất người khác |
| MVP-07 | Chống thực thi trùng | Gửi lại và gửi đồng thời xác nhận; chỉ có một phiếu |
| MVP-08 | Kiểm tra lại khi thực thi | Thu hồi quyền sau lúc đề xuất; yêu cầu bị từ chối |
| MVP-09 | Không làm sai nghiệp vụ khi AI lỗi | Giả lập timeout và đầu ra sai; không có thao tác ghi ngoài xác nhận |
| MVP-10 | Dừng đúng ở phiếu nháp | Tồn vật lý và lượng giữ chỗ không đổi do việc tạo phiếu nháp |

Bảng này là kế hoạch nghiệm thu nghiệp vụ. Kết quả tự động theo từng lớp được ghi riêng tại [mục 13 của kế hoạch kiểm thử](tester.md).

### 18.11. Các điểm phải xác minh trước khi chốt

1. Model, field, phương thức và cấu hình Odoo 19 Community cho luồng đọc
   tồn và tạo phiếu điều chuyển nháp; kèm nguồn hoặc bằng chứng thử.
2. Cách ánh xạ hai kho sang vị trí nguồn/đích và loại hoạt động phù hợp.
3. Cách giới hạn quyền theo phạm vi kho và giữ nguyên danh tính người dùng.
4. Khả năng gọi công cụ của nhà cung cấp/model AI được chọn.
5. Khả năng chống tạo trùng và trả lại kết quả khi kết nối bị gián đoạn.
6. Mức bắt buộc của MCP và các năng lực AI còn lại trong phạm vi học phần.

Thử nghiệm điểm 1–3 trước, tiếp theo là tích hợp AI và xác nhận chống trùng.
Mỗi thử nghiệm ghi câu hỏi, thiết lập, bước chạy, kết quả và quyết định.

Chỉ chuyển trạng thái từ đề xuất sang thiết kế đã thống nhất khi các lựa
chọn được nhóm duyệt và các điểm rủi ro quan trọng có bằng chứng.

## 19. Khảo sát mã nguồn Odoo 19 Community và đối chiếu với SGS

### 19.1. Nguồn và giới hạn kiểm chứng

Đã xác minh bằng cách đọc mã nguồn chính thức odoo/odoo, nhánh 19.0,
ghim tại commit:

b2d91ae393ddf57ebb0acc9e6062cf581a35c983

Các dẫn nguồn [O1]–[O13] ghi nhận hành vi đọc từ mã Odoo ở thời điểm khảo sát. Bản Docker dùng trong CI chạy Odoo 19, chưa đối chiếu từng tệp với commit Odoo ghim ở trên.

**Đối chiếu SGS ngày 22/12/2026.** Bản tích hợp `2cbbbe8` đã qua cài mới, nâng cấp và nâng cấp lại trong [CI](https://github.com/domanhquang2006-ops/SGS/actions/runs/50979489552). Bộ kiểm thử có dữ liệu hai kho, kiểm tra quyền, tạo phiếu nháp và ba tình huống đồng thời. Xem [kết quả và giới hạn](sgs-integration.md) ở mục 8.

Chưa đánh giá ảnh hưởng của các addon khác làm thay đổi quy trình kho. Cần nghiệm thu từng tiêu chí ở mục 18.11 trên môi trường đích trước khi phát hành.

### 19.2. Mô-đun nền tảng

Đã xác minh: mô-đun Inventory có tên kỹ thuật stock và có mã nguồn
trong kho Community, khai báo giấy phép LGPL-3. [O1]

[Manifest SGS](../odoo_addons/sgs/__manifest__.py) khai báo `base`, `web` và `stock`. CI đã cài addon cùng các phụ thuộc này và nạp tài nguyên OWL để chạy HOOT.

Không cần xây dựng bảng sản phẩm, kho hoặc phiếu điều chuyển thay thế
các model chuẩn dưới đây.

### 19.3. Model và field cần dùng

Các field trong bảng đã được xác minh trong mã nguồn tại commit đã ghim.

| Model | Field liên quan | Vai trò trong MVP | Nguồn |
| --- | --- | --- | --- |
| product.product | id, default_code, active, product_tmpl_id | Chọn đúng biến thể sản phẩm | O2 |
| product.template, được product.product kế thừa ủy quyền | name, uom_id, company_id | Tên, đơn vị tính và công ty của sản phẩm | O2, O3 |
| Phần mở rộng sản phẩm của stock | is_storable, tracking | Chỉ nhận sản phẩm theo dõi tồn, tracking = none | O4 |
| stock.warehouse | id, name, code, active, company_id, lot_stock_id, view_location_id, int_type_id | Xác định kho và vị trí/loại hoạt động | O5 |
| stock.location | id, complete_name, active, usage, location_id, company_id | Xác định vị trí nguồn, đích và cây vị trí | O6 |
| stock.quant | product_id, location_id, company_id, quantity, reserved_quantity, owner_id, lot_id | Tổng hợp tồn trong phạm vi được phép | O7 |
| stock.picking.type | code, warehouse_id, company_id, default_location_src_id, default_location_dest_id | Chọn loại hoạt động internal | O8 |
| stock.picking | name, picking_type_id, location_id, location_dest_id, move_ids, state, company_id, origin | Phiếu điều chuyển nháp | O8 |
| stock.move | product_id, product_uom_qty, product_uom, location_id, location_dest_id, picking_id, company_id, state, quantity, additional | Dòng nhu cầu điều chuyển | O9 |
| uom.uom | Các phương thức round(), compare(), is_zero() | So sánh/làm tròn số lượng theo cơ chế của bản kiểm chứng | O10 |

Lưu ý:

- Tồn được tra theo product.product, không cộng nhầm các biến thể chỉ vì
  chúng thuộc cùng product.template.
- Không mặc định default_code là định danh duy nhất.
- is_storable và tracking được stock bổ sung trên product.template.
- Không dùng điều kiện type = product theo ví dụ phiên bản cũ:
  bản mã nguồn đã kiểm tra dùng type = consu cho hàng hóa và is_storable
  để biểu thị theo dõi tồn. [O3, O4]
- company_id trên sản phẩm có thể để trống. SGS phải xử lý sản phẩm dùng
  chung; không chỉ chấp nhận sản phẩm có company_id bằng công ty hiện tại.
- company_id của stock.picking là field liên quan từ picking_type_id;
  không nhận một giá trị công ty tùy ý từ AI. [O8]

### 19.4. Định nghĩa số liệu tồn cho MVP

Đã xác minh:

- stock.quant.quantity là số lượng theo đơn vị tính mặc định của sản phẩm.
- stock.quant.reserved_quantity là lượng đã giữ chỗ.
- stock.quant.available_quantity được tính bằng quantity trừ
  reserved_quantity trên từng quant. [O7]

Đề xuất định nghĩa dữ liệu trả về:

- on_hand_qty: tổng quantity trong tập quant đã giới hạn.
- reserved_qty: tổng reserved_quantity trong cùng tập quant.
- unreserved_qty: on_hand_qty trừ reserved_qty.
- Kèm product_id, warehouse_id, đơn vị tính, phạm vi vị trí và thời điểm đọc.

Đây là tên trường phản hồi của SGS, không phải field mới đã có trong Odoo.

Nếu sản phẩm hợp lệ, người dùng có đủ quyền đối với toàn bộ phạm vi đã
công bố và truy vấn thành công nhưng không có quant phù hợp, ba số liệu
trả về đều bằng 0. Không dùng số 0 để thay cho lỗi truy vấn hoặc thiếu quyền.

Phạm vi đề xuất:

1. Công ty hiện tại đã được xác thực.
2. Sản phẩm đã được xác định rõ và người dùng được phép đọc.
3. Các vị trí internal đang hoạt động thuộc cây lot_stock_id của kho.
4. Người dùng được phép sử dụng đầy đủ phạm vi vị trí đang tổng hợp.
5. Chỉ lượng hàng không có chủ sở hữu bên ngoài: owner_id = False.
6. Sản phẩm không theo dõi lô/sê-ri, phù hợp giới hạn MVP.

Tên hiển thị phải diễn đạt đúng “tồn tại vị trí Stock và các vị trí con”.
Không gọi đây là toàn bộ tồn của kho nếu còn khu vực khác ngoài phạm vi.

Đề xuất tổng hợp bằng ORM trên stock.quant trong ngữ cảnh người dùng,
chẳng hạn _read_group() với quantity:sum và reserved_quantity:sum.
Đây là phương thức nội bộ, chỉ gọi từ mã máy chủ và phải có kiểm thử
khi thay đổi phiên bản. [O11]

Không cho AI truyền domain, context, danh sách field hoặc biểu thức
tổng hợp tùy ý.

Không tự động biến kết quả âm thành 0 hoặc coi số lượng chưa giữ chỗ là
cam kết có thể xuất hàng. Luồng MVP chưa thực hiện giữ chỗ.

Nếu người dùng chỉ được xem một phần vị trí, không trả tổng một phần rồi
gắn nhãn là toàn bộ phạm vi kho.

### 19.5. Các hàm tồn kho không nên dùng thiếu kiểm soát

Đã xác minh: stock.quant._get_available_quantity() gọi self.sudo(). [O7]

Vì vậy, không dùng hàm này như một phép đọc tự bảo đảm quyền cho chatbot.
Thiết kế MVP ưu tiên truy vấn ORM có giới hạn và không chủ động nâng quyền
trong lớp tích hợp SGS.

Đã xác minh: product.product có qty_available, free_qty và
virtual_available. Các field này phụ thuộc ngữ cảnh vị trí/kho; mã nguồn
đọc khóa warehouse_id và location. [O4]

Không đọc số liệu mặc định rồi gán nhãn cho một kho cụ thể.
Không đồng nhất free_qty với virtual_available:
một field biểu thị lượng còn tự do sử dụng, field kia là số lượng dự kiến
có tính đến các dịch chuyển liên quan.

MVP chọn hợp đồng tổng hợp quant tại mục 19.4 để làm rõ phạm vi,
thay vì trộn nhiều cách tính trong cùng một câu trả lời.

### 19.6. Ánh xạ kho sang phiếu nháp

Đã xác minh:

- stock.warehouse.lot_stock_id là vị trí Stock của kho.
- stock.warehouse.int_type_id liên kết loại hoạt động nội bộ.
- stock.picking.type.code có giá trị internal.
- Loại hoạt động nội bộ có thể mặc định cả nguồn và đích về vị trí Stock
  của chính kho đó. [O5, O8]

Đề xuất cho yêu cầu từ kho A sang kho B:

- picking_type_id: loại hoạt động nội bộ đã cấu hình và kiểm tra cho A.
- location_id: vị trí nguồn được máy chủ ánh xạ từ A.
- location_dest_id: vị trí đích được máy chủ ánh xạ từ B.
- Nguồn và đích khác nhau, đang hoạt động và thuộc cùng công ty.
- Không để AI tự chọn ID vị trí ngoài danh sách được phép.
- Không dựa vào onchange của giao diện để điền đúng nguồn/đích khi tạo
  qua ORM.

Đây là cách biểu diễn phiếu nháp đơn giản cho MVP.
Chưa xác nhận đây là quy trình vận chuyển liên kho đầy đủ có bước xuất,
quá cảnh và nhận. Nếu nghiệp vụ yêu cầu các bước đó, phải thiết kế bổ sung.

### 19.7. Phương thức tạo phiếu và giới hạn trạng thái

Đề xuất gọi stock.picking.create() trong một giao dịch để tạo phiếu cùng
một stock.move thông qua move_ids.

Dữ liệu phiếu do máy chủ chuẩn bị:

- picking_type_id.
- location_id và location_dest_id.
- origin để truy vết đề xuất SGS.
- move_ids chứa dòng nhu cầu.

Dữ liệu dòng nhu cầu:

- product_id.
- product_uom_qty: số lượng yêu cầu.
- product_uom: uom_id mặc định của sản phẩm.
- location_id và location_dest_id khớp phiếu.
- company_id khớp công ty của loại hoạt động.

Không truyền quantity thực hiện, move_line_ids hoặc additional = True.
Không nhận state hoặc từ điển giá trị create() tùy ý do AI cung cấp.

Đã xác minh:

- stock.move mặc định state = draft.
- product_uom_qty là nhu cầu dự kiến.
- quantity được tính từ số lượng trên các dòng thao tác chi tiết.
- stock.picking.state được tính theo trạng thái các move. [O8, O9]

Điểm cần kiểm soát:

stock.picking.create() gọi _autoconfirm_picking(). Hàm này có thể xác nhận
khi move.additional là True hoặc khi move nháp có quantity khác 0. [O8]

Do đó “chỉ gọi create()” không tự chứng minh phiếu luôn ở trạng thái nháp.

Sau khi tạo, SGS phải kiểm tra phiếu và các move vẫn draft.
Nếu trạng thái không đúng cam kết, phát sinh lỗi để giao dịch được
rollback; không trả kết quả thành công hoặc cố ép state trở lại draft.

Không gọi qua chatbot:

- stock.picking.action_confirm().
- stock.picking.action_assign().
- stock.picking.button_validate().
- stock.move._action_confirm(), _action_assign(), _action_done().

Đã xác minh: action_assign() có thể xác nhận phiếu nháp và giữ chỗ;
button_validate() có thể xác nhận rồi thực hiện bước hoàn tất. [O8]

**Đối chiếu SGS.** `test_confirm_and_retry` trong [test_transfer_proposal.py](../odoo_addons/sgs/tests/test_transfer_proposal.py) kiểm tra phiếu nháp và gửi lặp. [POC-02](../odoo_addons/sgs/tests/test_transfer_concurrency.py) đối chiếu tồn và lượng giữ chỗ trước, sau khi hai phiên cùng thao tác trên một đề xuất.

### 19.8. Quyền chuẩn Odoo và quyền bổ sung SGS

Đã xác minh trong ACL của stock:

| Model | Nhóm chuẩn | Quyền được cấp trong ACL đã kiểm tra |
| --- | --- | --- |
| product.product và product.template | stock.group_stock_user | Đọc |
| stock.warehouse | base.group_user | Đọc |
| stock.location | base.group_user | Đọc |
| stock.picking.type | base.group_user | Đọc |
| stock.quant | base.group_user | Đọc |
| stock.picking | stock.group_stock_user | Đọc, ghi, tạo, xóa |
| stock.move | stock.group_stock_user | Đọc, ghi, tạo |
| stock.picking và stock.move | stock.group_stock_manager | Đọc, ghi, tạo, xóa |

Nguồn: [O12]. Quyền thực tế còn phụ thuộc các nhóm khác và record rule.

stock.group_stock_manager kế thừa stock.group_stock_user.
Các record rule trong stock_security.xml đã kiểm tra chủ yếu giới hạn
theo công ty; không tạo sẵn danh sách kho riêng cho từng nhân viên. [O13]

Hệ quả đối với SGS:

- Không coi Inventory User là vai trò chỉ đọc.
- Không cấp Inventory Administrator chỉ để cho phép chatbot tạo phiếu.
- Nhóm `sgs.group_sgs_transfer_approver` cho phép xác nhận theo nghiệp vụ SGS.
- `_sgs_check_transfer_access` kiểm tra kho nguồn và kho đích trên máy chủ.
- Danh tính và công ty lấy từ phiên đăng nhập, không từ câu trả lời AI.
- Mọi điểm vào công khai của SGS đều phải kiểm tra lại quyền.

SGS dùng `check_access()` của ORM kết hợp kiểm tra kho trong `models/res_users.py`. Xem cơ chế của Odoo ở [O11].

Kiểm tra quyền tạo trên model không thay thế kiểm tra quyền đọc sản phẩm,
loại hoạt động, kho, vị trí hoặc các quy tắc áp dụng khi create().

Phạm vi cam kết của MVP là kiểm soát đường thao tác qua SGS.
Nếu cần cấm một người dùng tạo phiếu từ mọi giao diện/API Odoo, phải
thiết kế lại quyền toàn hệ thống; một nhóm SGS hoặc việc ẩn nút chat
không tự thu hồi quyền chuẩn mà người đó đã có.

### 19.9. Phần SGS đã bổ sung vào Odoo

| Yêu cầu từ khảo sát | Triển khai tại `2cbbbe8` |
| --- | --- |
| Quyền Chat, duyệt và phạm vi kho | [Nhóm SGS](../odoo_addons/sgs/security/sgs_groups.xml) và [người dùng](../odoo_addons/sgs/models/res_users.py) với `allowed_warehouse_ids` |
| Lưu đề xuất trước khi tạo phiếu | [`sgs.transfer.proposal`](../odoo_addons/sgs/models/transfer_proposal.py) lưu chủ sở hữu, công ty, sản phẩm, kho nguồn và đích, số lượng, đơn vị, hạn, trạng thái và liên kết `picking_id` |
| Chặn sửa trạng thái và phiếu kết quả qua RPC | [Quyền mô hình](../odoo_addons/sgs/security/ir.model.access.csv), [quy tắc bản ghi](../odoo_addons/sgs/security/transfer_rules.xml) và kiểm tra phía máy chủ chặn tạo, sửa, sao chép, xóa trực tiếp |
| Xác nhận và hủy đồng thời | [`_perform_action`](../odoo_addons/sgs/services/transfer_service.py) lấy khóa `try_lock_for_update()` trước khi ghi. Khi khóa thất bại, trả `OPERATION_FAILED`. Khi lấy được khóa, đọc lại bản ghi và kiểm tra quyền trước khi đổi trạng thái |
| Xác nhận lại sau khi đã thành công | Máy chủ trả kết quả của phiếu liên kết. Trường `origin` chứa `SGS/<số đề xuất>` để truy vết. Việc chống lặp dựa vào khóa và trạng thái của cùng đề xuất |

Đọc trạng thái không cần khóa ghi. Nếu mất phản hồi, tra cứu đề xuất cũ trước khi thao tác tiếp. Hai đề xuất khác ID có thể tạo hai phiếu dù nội dung giống nhau.

### 19.10. Danh sách đối chiếu khi nghiệm thu hoặc thay đổi cấu hình

| Thử nghiệm | Kết quả cần quan sát |
| --- | --- |
| Sản phẩm có nhiều biến thể | Tìm đúng product.product, không cộng nhầm |
| Tồn tại Stock và vị trí con | Tổng đúng phạm vi công bố |
| Có lượng giữ chỗ và hàng của chủ sở hữu khác | Phân biệt các lượng và loại đúng dữ liệu ngoài phạm vi |
| Người dùng không được phép vào kho B | Không đọc tồn B hoặc dùng B làm nguồn/đích |
| Sản phẩm dùng chung công ty | Được xử lý theo chính sách, không bị từ chối chỉ vì company_id trống |
| Tạo phiếu từ A sang B | Đúng loại hoạt động, nguồn/đích, sản phẩm, đơn vị và nhu cầu |
| Kiểm tra phiếu sau create() | Phiếu và move vẫn draft; tồn và lượng giữ chỗ không đổi |
| Payload có quantity/state/additional | SGS từ chối hoặc loại bỏ theo danh sách trường được phép |
| Inventory User không có nhóm SGS tạo phiếu | Bị từ chối ở điểm vào SGS dù có ACL stock chuẩn |
| Hai xác nhận đồng thời | Một đề xuất chỉ liên kết đúng một phiếu |
| Mất phản hồi sau thực thi | Tra lại kết quả, không tạo thêm phiếu |

Ghi lại kết quả từng tình huống với đúng phiên bản mã, người dùng và cấu hình kho. Các dòng trên là tiêu chí đối chiếu, kết quả tự động của bản tích hợp nằm ở [mục 8](sgs-integration.md).

### 19.11. Nguồn mã đã kiểm tra

Các đường dẫn và dòng dưới đây thuộc commit đã ghim, không trỏ theo
nhánh thay đổi liên tục.

[O1]: https://github.com/odoo/odoo/blob/b2d91ae393ddf57ebb0acc9e6062cf581a35c983/addons/stock/__manifest__.py
[O2]: https://github.com/odoo/odoo/blob/b2d91ae393ddf57ebb0acc9e6062cf581a35c983/addons/product/models/product_product.py#L17-L57
[O3]: https://github.com/odoo/odoo/blob/b2d91ae393ddf57ebb0acc9e6062cf581a35c983/addons/product/models/product_template.py#L49-L130
[O4]: https://github.com/odoo/odoo/blob/b2d91ae393ddf57ebb0acc9e6062cf581a35c983/addons/stock/models/product.py#L46-L87
[O5]: https://github.com/odoo/odoo/blob/b2d91ae393ddf57ebb0acc9e6062cf581a35c983/addons/stock/models/stock_warehouse.py#L24-L77
[O6]: https://github.com/odoo/odoo/blob/b2d91ae393ddf57ebb0acc9e6062cf581a35c983/addons/stock/models/stock_location.py#L29-L85
[O7]: https://github.com/odoo/odoo/blob/b2d91ae393ddf57ebb0acc9e6062cf581a35c983/addons/stock/models/stock_quant.py#L45-L122
[O8]: https://github.com/odoo/odoo/blob/b2d91ae393ddf57ebb0acc9e6062cf581a35c983/addons/stock/models/stock_picking.py
[O9]: https://github.com/odoo/odoo/blob/b2d91ae393ddf57ebb0acc9e6062cf581a35c983/addons/stock/models/stock_move.py
[O10]: https://github.com/odoo/odoo/blob/b2d91ae393ddf57ebb0acc9e6062cf581a35c983/addons/uom/models/uom_uom.py#L114-L134
[O11]: https://github.com/odoo/odoo/blob/b2d91ae393ddf57ebb0acc9e6062cf581a35c983/odoo/orm/models.py
[O12]: https://github.com/odoo/odoo/blob/b2d91ae393ddf57ebb0acc9e6062cf581a35c983/addons/stock/security/ir.model.access.csv#L1-L22
[O13]: https://github.com/odoo/odoo/blob/b2d91ae393ddf57ebb0acc9e6062cf581a35c983/addons/stock/security/stock_security.xml

## 20. Hợp đồng công cụ và xác nhận cho MVP

Trình duyệt đã nối năm tính năng qua dịch vụ `sgs`. Đọc [bảng API và điều kiện bật Chat](sgs-integration.md) để đối chiếu với thiết kế dưới đây.
Mục này cụ thể hóa mục 18.6–18.9 và sử dụng phạm vi dữ liệu tại mục 19.4.

### 20.1. Quy tắc chung

- Chỉ công cụ nằm trong danh sách máy chủ cho phép mới được thực thi.
- Máy chủ xác định người dùng, công ty và quyền từ phiên đăng nhập.
- Không nhận domain, context, tên model, phương thức hoặc trường ORM
  tùy ý từ AI.
- Kiểm tra cấu trúc và quyền trước khi đọc/ghi dữ liệu.
- ID do AI đề nghị vẫn phải được máy chủ xác minh.
- Phản hồi chỉ chứa các trường được định nghĩa cho tác vụ.

Tên công cụ và cấu trúc phản hồi dưới đây thuộc addon SGS. Xem [bộ đăng ký công cụ](../odoo_addons/sgs/services/tool_registry.py) để kiểm tra tên và tham số thực thi.

### 20.2. Cấu trúc phản hồi chung

| Trường | Kiểu | Ý nghĩa |
| --- | --- | --- |
| status | Chuỗi | ok, needs_input hoặc error |
| data | Đối tượng, mảng lựa chọn hoặc null | Kết quả theo thao tác. Chat cho phép danh sách sản phẩm khi cần hỏi lại |
| error_code | Chuỗi hoặc null | Mã lỗi chuẩn hóa |
| message | Chuỗi | Thông báo an toàn cho người dùng |
| correlation_id | Chuỗi | Mã liên kết yêu cầu với nhật ký |

needs_input dùng khi người dùng cần bổ sung hoặc lựa chọn thông tin.
error dùng khi yêu cầu bị từ chối hoặc xử lý thất bại.

Không trả traceback, khóa API, câu SQL hoặc thông tin kết nối.
Không dùng phản hồi lỗi để tiết lộ dữ liệu ngoài quyền.

### 20.3. find_products

Đầu vào:

| Trường | Kiểu | Quy tắc |
| --- | --- | --- |
| query | Chuỗi | Bắt buộc, không rỗng, tối đa 120 ký tự |
| limit | Số nguyên | Tùy chọn, từ 1 đến 20 |

Máy chủ tìm trong sản phẩm đang hoạt động mà người dùng được phép xem. Khi có nhiều lựa chọn, giao diện cần ID biến thể `product.product`, mã và tên để người dùng chọn. Không phụ thuộc vào thông tin đơn vị tính trong danh sách lựa chọn. Máy chủ kiểm tra lại đơn vị khi lập đề xuất.

Không coi mã nội bộ là duy nhất.
Không tự chọn khi còn nhiều kết quả phù hợp.
Không có kết quả thì thông báo không tìm thấy sản phẩm được phép xem.

Khi số kết quả vượt giới hạn, công cụ yêu cầu thu hẹp truy vấn. Một kết quả duy nhất có thêm `uom_id` và `uom_name`. Nhiều kết quả phù hợp trả `needs_input` để người dùng chọn.

### 20.4. get_stock_summary

Đầu vào bắt buộc:

- product_id: số nguyên.
- warehouse_id: số nguyên.

Máy chủ kiểm tra sản phẩm, kho và đầy đủ quyền đối với phạm vi tổng hợp.
Phạm vi và công thức phải tuân theo mục 19.4.

data khi thành công:

- product_id, warehouse_id.
- uom_id, uom_name.
- on_hand_qty, reserved_qty, unreserved_qty: số hữu hạn.
- scope_description: mô tả phạm vi vị trí và chủ sở hữu.
- observed_at: thời điểm đọc theo UTC.

Sản phẩm hợp lệ, đủ quyền và truy vấn thành công nhưng không có quant
phù hợp trả 0/0/0. Thiếu quyền hoặc lỗi truy vấn không trả thay bằng 0.
Số âm được giữ nguyên theo hợp đồng hiện tại.

Đây là số liệu tại thời điểm đọc, không phải cam kết giữ chỗ hàng.

### 20.5. prepare_transfer_draft

Đầu vào bắt buộc:

- product_id: số nguyên.
- source_warehouse_id: số nguyên.
- destination_warehouse_id: số nguyên.
- quantity: số hữu hạn, lớn hơn 0 theo độ chính xác được hỗ trợ.

Đơn vị tính lấy từ sản phẩm; công ty, vị trí và loại hoạt động được
máy chủ ánh xạ và kiểm tra.

Công cụ chỉ tạo đề xuất SGS, chưa tạo stock.picking hoặc stock.move.

data khi thành công:

- proposal_id: định danh do máy chủ cấp.
- product_id, tên sản phẩm, đơn vị tính.
- Kho nguồn, kho đích và số lượng.
- action: create_draft_transfer.
- expires_at: thời điểm hết hiệu lực.
- confirmation_required: true.

Thời hạn khởi đầu đề xuất là 10 phút kể từ lúc máy chủ tạo đề xuất.
Giao diện lấy thời hạn máy chủ trả về, không tự đặt lại khi tải trang.

Máy chủ đối chiếu người dùng, công ty, biến thể, đơn vị, số lượng và cặp kho có thứ tự.
Cùng yêu cầu đang chờ dùng lại mã và hạn cũ. Khóa duy nhất `request_key` gồm các giá trị
trên cùng ID lần đề xuất trước để chặn hai giao dịch cùng sinh một lượt mới.
Nếu đã có phiếu tương tự chưa hủy, thẻ có thêm `previous` gồm `picking_id`,
`picking_name`, `picking_state`. Người dùng có thể mở phiếu hoặc chọn **Tạo thêm phiếu mới**.
Câu “tạo lại phiếu đó” trong phiên dùng `transfer.status` của đề xuất gần nhất.

`source_stock` gồm `on_hand`, `reserved`, `shortage` của kho nguồn theo mục 19.4.
Lượng thiếu bằng phần dương của nhu cầu trừ tồn chưa giữ, làm tròn theo đơn vị sản phẩm.
Khi xác nhận, máy chủ đọc lại tồn. Nếu thiếu nhiều hơn mức đã báo, kết quả có
`state=pending`, `review_stock=true` và số mới để người dùng kiểm tra và xác nhận lại.

### 20.6. Xác nhận và hủy bằng giao diện

Xác nhận tạo phiếu không được cung cấp như công cụ ghi tự do cho AI.

Giao diện gửi proposal_id cùng phiên đăng nhập đến điểm xử lý xác nhận.
Máy chủ sử dụng tham số đã lưu; không lấy lại nội dung cần ghi từ một
thông điệp xác nhận bằng ngôn ngữ tự nhiên.

Trước thực thi, máy chủ kiểm tra:

1. Chủ sở hữu đề xuất và công ty.
2. Quyền SGS, quyền Odoo và quyền đối với nguồn/đích.
3. Trạng thái, thời hạn và tham số nghiệp vụ hiện tại.
4. Đề xuất chưa tạo phiếu thành công.

Nếu đề xuất đã thành công, sau khi kiểm tra quyền xem kết quả, trả lại
phiếu đã liên kết; không tạo phiếu khác hoặc áp dụng lại thao tác.

Nếu đề xuất đã hủy hoặc hết hiệu lực, từ chối thực thi.
Khi đổi sản phẩm, kho hoặc số lượng, người duyệt cần hủy đề xuất cũ còn chờ rồi gửi lệnh mới. Mô hình có phương thức nội bộ `_sgs_replace_proposal`. Gửi một lệnh Chat mới không bảo đảm tự hủy đề xuất trước.

Hủy chỉ áp dụng cho đề xuất đang chờ xác nhận.
Đề xuất đã tạo phiếu thành công không được coi là hủy phiếu bằng việc
bấm nút hủy đề xuất.

### 20.7. Giao dịch và kết quả ghi

Phiếu do SGS tạo có `sgs_wait_full=True` và `move_type=one`. Sau khi nhân viên
xác nhận phiếu trong Kho, Odoo hiển thị Waiting (`confirmed`) khi chưa giữ đủ,
rồi Ready (`assigned`) khi giữ đủ. Với loại thao tác giữ hàng lúc xác nhận và
tự giữ chỗ đang bật, nhập bổ sung kích hoạt phân bổ lại. Nếu giữ chỗ thủ công,
nhân viên dùng Kiểm tra khả dụng. Tại Validate, SGS kiểm tra lượng yêu cầu và
lượng đã giữ theo sản phẩm, vị trí nguồn, lô và kiện trên số tồn đã khóa.
Phiếu chỉ hoàn tất khi đủ hàng, kể cả khi nhân viên sửa số lượng trên dòng.

Khi xác nhận, `_perform_action` giữ khóa trên đề xuất, kiểm tra lại trạng thái và dùng điểm khôi phục khi tạo phiếu. `_sgs_transition` chỉ liên kết kết quả mới nếu phiếu và các dòng điều chuyển đều ở trạng thái nháp. Xem mục 19.9 và ba trường hợp POC-02.

Kết quả thành công do máy chủ trả gồm:

- proposal_id.
- picking_id.
- picking_name.
- picking_state bằng `draft` khi tạo mới. Khi tra cứu lại, máy chủ trả trạng thái hiện tại của phiếu.
- Thông tin mở phiếu được máy chủ tạo và kiểm soát.

Chỉ thông báo thành công khi giao dịch đã được hệ thống ghi nhận thành công.
Nếu phiếu hoặc move không còn draft, xử lý thất bại và rollback theo mục 19.7.

Khi chưa xác định giao dịch đã thành công hay chưa, giao diện tra lại kết
quả theo proposal_id; không tạo một đề xuất thay thế để thử lại tự động.

### 20.8. Mã lỗi dự kiến

| Mã | Trường hợp |
| --- | --- |
| INVALID_INPUT | Thiếu trường, sai kiểu hoặc số lượng không hợp lệ |
| NOT_FOUND | Không tìm được đối tượng phù hợp được phép sử dụng |
| ACCESS_DENIED | Không đủ quyền thực hiện yêu cầu |
| UNSUPPORTED_SCOPE | Yêu cầu vượt giới hạn MVP |
| PROPOSAL_EXPIRED | Đề xuất đã hết hiệu lực |
| PROPOSAL_CANCELLED | Đề xuất đã hủy |
| INVALID_PROPOSAL_STATE | Trạng thái không cho phép hành động yêu cầu |
| BUSINESS_CONDITION_CHANGED | Điều kiện nghiệp vụ không còn phù hợp |
| AI_UNAVAILABLE | Không lấy được kết quả AI hợp lệ |
| OPERATION_FAILED | Thao tác không hoàn thành và không được báo thành công |

Không trả chi tiết giúp phân biệt sự tồn tại của bản ghi bị hạn chế.
Thông báo cho người dùng phải phù hợp ngữ cảnh và không chứa lỗi nội bộ.

### 20.9. Điều kiện hoàn thiện trước triển khai

- Nhóm thống nhất hợp đồng này và liên kết với SRS.
- Chốt nhà cung cấp/model AI, giới hạn ngữ cảnh và thời gian chờ.
- Chốt chính sách lưu/xóa hội thoại.
- Chạy lại POC-02 nếu thay đổi cơ chế khóa hoặc xử lý giao dịch.
- Bổ sung ca kiểm thử tương ứng khi thay đổi hợp đồng.
- Giữ nguyên trạng thái chưa chạy đối với mọi thử nghiệm chưa có bằng chứng.
