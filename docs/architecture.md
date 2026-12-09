# SGS — Kiến trúc giải pháp và thiết kế tích hợp AI

Trạng thái: Bản nháp thiết kế, chờ nhóm rà soát.
Vai trò phụ trách: Solution Architect — Kiến trúc sư giải pháp.

## 1. Mục tiêu tài liệu

Mô tả cấu trúc hệ thống SGS, trách nhiệm từng thành phần, luồng dữ liệu,
cách tích hợp AI và các điều kiện cần kiểm chứng trước khi triển khai.

Tài liệu giúp người phát triển xác định vị trí triển khai chức năng,
người kiểm thử xác định các tình huống cần kiểm tra và nhóm thống nhất
những quyết định kỹ thuật.

Đây là thiết kế đề xuất, chưa phải mô tả một hệ thống đã triển khai.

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
| Khả năng cài đặt và vận hành trên Odoo Community | Chưa có bằng chứng chạy | Chưa kiểm tra |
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

## 5. Kiến trúc thành phần đề xuất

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
| Odoo 19 Community | Đối chiếu yêu cầu lớp và thử cài mô-đun tùy chỉnh |
| Barcode, Batch Picking và kế toán | Kiểm tra tính sẵn có, giấy phép và phụ thuộc trên bản dùng |
| FastAPI | Phương án dịch vụ AI trong đề tài; cần thử kết nối |
| Celery/Redis | Đánh giá nhu cầu tác vụ nền và cách vận hành |
| PostgreSQL Read Replica | Đánh giá nhu cầu phân tích, độ trễ và quyền truy cập |
| Vector DB/RAG | Xác định tài liệu nguồn, phân quyền và cách cập nhật |
| Prophet/XGBoost | Đánh giá theo dữ liệu thực tế và phương pháp cơ sở |
| MCP | Thử một công cụ đọc và một luồng ghi có xác nhận |
| Lịch triển khai | Đối chiếu kế hoạch 12 tuần trong đề tài với lịch lớp |

Chưa có kết quả thử nghiệm cho các mục trên. Không coi danh sách công
nghệ trong đề tài là cấu hình đã triển khai.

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

1. Nhận SRS và xác nhận phạm vi phiên bản đầu.
2. Lập bảng ánh xạ yêu cầu sang thành phần và cách kiểm thử.
3. Kiểm chứng mô-đun, phiên bản và khả năng của Odoo Community.
4. Hoàn thiện sơ đồ thành phần và triển khai theo kết quả kiểm chứng.
5. Chốt hợp đồng công cụ và luồng xác nhận với người phụ trách Odoo/AI.
6. Hoàn thiện ma trận quyền với người phụ trách nghiệp vụ.
7. Ghi quyết định kỹ thuật kèm bằng chứng và phương án thay thế.

Các quyết định còn mở:

- Những chức năng nào phải hoàn thành trong phiên bản đầu?
- Phạm vi MCP và các mô hình AI được yêu cầu đến mức nào?
- Môi trường, dữ liệu thử và lịch lớp thực tế là gì?

## 16. Tài liệu tham khảo kỹ thuật

Các liên kết dưới đây là nguồn để tiếp tục kiểm chứng, không thay thế
bằng chứng trên môi trường SGS:

- [Odoo 19 — Security](https://www.odoo.com/documentation/19.0/developer/reference/backend/security.html)
- [Odoo 19 — ORM](https://www.odoo.com/documentation/19.0/developer/reference/orm.html)
- [Odoo 19 — Restrict data access](https://www.odoo.com/documentation/19.0/developer/tutorials/restrict_data_access.html)

## 17. Kiến trúc mã nguồn đề xuất

Trạng thái: Đề xuất tổ chức mã nguồn, chưa tạo các thư mục hoặc tệp
trong cây dưới đây, ngoại trừ report/ và docs/architecture.md đang có.

### 17.1. Cây thư mục

```text
SGS/
├── report/                         # Tài liệu đề tài gốc
├── docs/
│   └── architecture.md             # Kiến trúc và quyết định thiết kế
├── odoo_addons/
│   └── sgs/
│       ├── __init__.py
│       ├── __manifest__.py
│       ├── models/                 # Dữ liệu mở rộng và nghiệp vụ Odoo
│       ├── controllers/            # Điểm nhận yêu cầu HTTP nếu cần
│       ├── security/               # Nhóm quyền, quyền model, quy tắc bản ghi
│       ├── views/                  # Giao diện, menu và action
│       ├── data/                   # Dữ liệu cấu hình của mô-đun
│       ├── static/
│       │   └── src/                # Thành phần giao diện chat và tài nguyên
│       └── tests/                  # Kiểm thử nghiệp vụ và quyền trong Odoo
└── ai_service/                     # Chỉ triển khai sau khi chốt dịch vụ riêng
    ├── pyproject.toml              # Phụ thuộc và cấu hình dự án Python
    ├── app/
    │   ├── __init__.py
    │   ├── main.py                 # Khởi tạo ứng dụng dịch vụ AI
    │   ├── api/                    # Điểm nhận yêu cầu và phản hồi
    │   ├── schemas/                # Cấu trúc dữ liệu đầu vào, đầu ra
    │   ├── services/               # Điều phối tác vụ AI
    │   ├── providers/              # Tích hợp nhà cung cấp AI
    │   └── prompts/                # Chỉ dẫn và mẫu lời nhắc
    └── tests/                      # Kiểm thử dịch vụ AI
```

Không tạo thư mục rỗng chỉ để khớp cây. Khi triển khai, bổ sung tệp
khởi tạo và cấu hình cần thiết theo công nghệ được nhóm lựa chọn.

### 17.2. Trách nhiệm và giới hạn

| Vị trí | Trách nhiệm | Giới hạn |
| --- | --- | --- |
| models/ | Mở rộng mô hình Odoo, xử lý điều kiện nghiệp vụ, đề xuất và xác nhận | Không để AI quyết định quyền truy cập |
| controllers/ | Xác thực yêu cầu, kiểm tra cấu trúc và chuyển đến nghiệp vụ | Không chứa toàn bộ xử lý kho hoặc mua hàng |
| security/ | Khai báo quyền theo nhóm và phạm vi bản ghi | Không chỉ dựa vào việc ẩn nút trên giao diện |
| views/ và static/src/ | Hiển thị dữ liệu, chat và xác nhận thao tác | Không giữ bí mật hoặc quyết định quyền ghi |
| ai_service/app/api/ | Tiếp nhận yêu cầu nội bộ đã xác thực | Không mở điểm thực thi Odoo tùy ý |
| ai_service/app/schemas/ | Mô tả dữ liệu và kiểm tra cấu trúc | Không thay thế kiểm tra nghiệp vụ tại Odoo |
| ai_service/app/services/ | Điều phối hội thoại và xử lý kết quả AI | Không trực tiếp thay đổi dữ liệu nghiệp vụ |
| ai_service/app/providers/ | Đóng gói cách gọi nhà cung cấp AI | Không chứa quy tắc kho hoặc quyền người dùng |
| ai_service/app/prompts/ | Quản lý chỉ dẫn theo tác vụ | Không lưu khóa API hoặc dữ liệu người dùng cố định |

### 17.3. Hướng phụ thuộc

- Giao diện gửi yêu cầu đến Odoo.
- Controller chuyển yêu cầu đến phương thức nghiệp vụ được kiểm soát.
- Nghiệp vụ Odoo kiểm tra quyền và điều kiện trước khi đọc hoặc ghi.
- Khi cần AI, lớp tích hợp gửi ngữ cảnh tối thiểu đến dịch vụ AI.
- Dịch vụ AI trả câu trả lời hoặc đề xuất công cụ.
- Odoo kiểm tra đề xuất và thực hiện luồng xác nhận trước khi ghi.
- Dịch vụ AI không kết nối trực tiếp cơ sở dữ liệu nghiệp vụ.

Phương thức nghiệp vụ phải tự bảo vệ quyền và điều kiện thực thi,
kể cả khi được gọi từ điểm vào khác controller.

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

Trạng thái: Đề xuất chờ nhóm và người hướng dẫn xác nhận.
Các lựa chọn dưới đây chưa được xem là khả năng đã kiểm chứng trên Odoo.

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

Cây ai_service/ tại mục 17 là hướng mở rộng, không phải thành phần bắt buộc
khởi tạo cho MVP này.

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

- Định danh tồn tại, thuộc công ty hiện tại và nằm trong quyền truy cập.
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

Kết quả kiểm thử thực tế chưa có; bảng này là kế hoạch nghiệm thu.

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
