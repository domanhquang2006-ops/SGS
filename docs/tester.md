# SGS — Kế hoạch kiểm thử và hướng dẫn đảm bảo chất lượng

Trạng thái: Bản nháp kế hoạch kiểm thử, chờ nhóm rà soát.
Vai trò phụ trách: QA / Tester — Kiểm thử viên chất lượng phần mềm.

## 1. Mục tiêu tài liệu

Mô tả phạm vi kiểm thử, chiến lược kiểm chứng, điều kiện môi trường,
dữ liệu thử, kịch bản kiểm thử trọng tâm, tiêu chí đánh giá và quy trình
ghi nhận lỗi cho hệ thống SGS.

Tài liệu chuyển các quyết định kiến trúc, ranh giới xử lý, phân quyền,
luồng đọc/ghi qua trợ lý và tiêu chí nghiệm thu dự kiến thành kế hoạch
kiểm thử cụ thể để nhóm thống nhất trước và trong quá trình triển khai.

Đây là kế hoạch chuẩn bị kiểm thử, chưa phải báo cáo kết quả của một
phiên bản đã triển khai hoặc đã chạy kiểm thử.

## 2. Nguồn và trạng thái xác minh

Nguồn tham chiếu chính:

- [Kiến trúc giải pháp và thiết kế tích hợp AI](./architecture.md)
- [Hệ thống SCM và Kho vận Thông minh trên Odoo & AI](../report/Hệ%20thống%20SCM%20và%20Kho%20vận%20Thông%20minh%20trên%20Odoo%20%26%20AI-1.pdf)

| Nội dung | Nguồn | Trạng thái |
| --- | --- | --- |
| Bán hàng, kho, mua hàng và kế toán | Đề tài (trang 2) | Đã xác minh trong đề tài |
| Quy trình nhận đơn, giữ chỗ, điều phối, soạn hàng, bổ sung | Đề tài (trang 6) | Đã xác minh trong đề tài |
| Kiến trúc 3 lớp, cầu nối MCP và dịch vụ AI | Đề tài (trang 8) | Đã xác minh trong đề tài |
| Dự báo, Copilot, đánh giá nhà cung cấp, bất thường | Đề tài (trang 9) | Đã xác minh trong đề tài |
| Bốn nhóm người dùng trực tiếp vận hành | Đề tài (trang 12) | Đã xác minh trong đề tài |
| Kiến trúc đề xuất, luồng đọc/ghi, MVP-01 đến MVP-10 | `architecture.md` | Bản nháp thiết kế, chờ chốt |
| Đặc tả yêu cầu chính thức (SRS) và mã yêu cầu | Chưa có tài liệu | Chưa xác nhận |
| Mô-đun `sgs`, môi trường Odoo 19 Community và dữ liệu thử | Chưa triển khai | Chưa kiểm tra |
| Kết quả chạy kiểm thử thực tế | Chưa thực thi | Chưa kiểm tra |

Các con số hiệu quả nêu trong đề tài (như giảm chi phí lưu kho, tăng
tốc độ xử lý, độ chính xác tồn kho hay giả lập 5.000 đơn/giờ) không
mặc định là tiêu chí đạt/không đạt của SGS khi chưa được nhóm đưa vào
SRS và tiêu chí nghiệm thu chính thức.

## 3. Trách nhiệm của Tester

- Đối chiếu SRS (khi ban hành) và `architecture.md` để lập kịch bản và
  ca kiểm thử có điều kiện đầu vào, bước chạy và kết quả mong đợi rõ.
- Chuẩn bị môi trường kiểm thử tách biệt, tài khoản theo từng vai trò và
  bộ dữ liệu thử có số liệu đối chiếu trước.
- Thực thi kiểm thử theo mức ưu tiên rủi ro; ghi nhận trung thực trạng
  thái và lưu bằng chứng đối chiếu được.
- Lập báo cáo lỗi riêng cho từng vấn đề; mô tả hiện tượng quan sát được
  và bước tái hiện, không suy đoán nguyên nhân kỹ thuật như kết luận.
- Kiểm thử lại (`Retest`) lỗi đã sửa trên bản dựng mới và chạy kiểm thử
  hồi quy (`Regression`) cho các luồng liên quan.
- Tổng hợp kết quả, phần bị chặn (`Blocked`) và rủi ro còn tồn tại để
  nhóm quyết định khả năng nghiệm thu.

Tester phối hợp rà soát khả năng kiểm chứng của thiết kế; không tự ý
cắt giảm phạm vi đề tài, không tự bỏ tiêu chí phân quyền và không tự
xác nhận đạt khi thiếu bằng chứng.

## 4. Phạm vi kiểm thử

### 4.1. Phạm vi ưu tiên cho MVP đề xuất

Theo mục 18 của `architecture.md`, phiên bản đầu tập trung kiểm thử:

1. Cài đặt và mở giao diện chat của mô-đun SGS trên Odoo 19 Community.
2. Xác định sản phẩm và hỏi lại khi từ khóa không rõ hoặc trùng tên.
3. Tra cứu số liệu tồn kho theo đúng quyền người dùng và phạm vi kho.
4. Đề xuất lập phiếu điều chuyển nháp cho một sản phẩm mỗi yêu cầu.
5. Luồng xác nhận hoặc hủy đề xuất trên giao diện trước khi ghi Odoo.
6. Kiểm tra lại quyền, dữ liệu và điều kiện nghiệp vụ tại thời điểm ghi.
7. Chống thực thi trùng khi gửi lại hoặc gửi đồng thời yêu cầu xác nhận.
8. Dừng đúng ở phiếu nháp, không làm thay đổi tồn vật lý hoặc giữ chỗ.
9. Xử lý thiếu dữ liệu, thiếu quyền, hết hiệu lực đề xuất và lỗi AI.

Giới hạn áp dụng khi kiểm thử MVP (trừ khi nhóm duyệt mở rộng):

- Một công ty, hai kho, sản phẩm không quản lý lô/sê-ri.
- Sử dụng đơn vị tính mặc định của sản phẩm.
- Không triển khai luồng thành công xác nhận, giữ chỗ hoặc hoàn tất phiếu
  qua chatbot. Vẫn kiểm thử rằng SGS không cho thực hiện các hành động này
  và việc tạo phiếu không kích hoạt chúng ngoài ý muốn.
- Không kiểm thử điều chuyển liên công ty.

### 4.2. Phạm vi mở rộng theo đề tài (kiểm thử khi nhóm chốt kích hoạt)

Các hạng mục thuộc định hướng đề tài dưới đây chỉ đưa vào danh sách kiểm
thử bắt buộc sau khi nhóm xác nhận phạm vi và có thiết kế/mã nguồn:

- Tiếp nhận đơn từ kênh bán và webhook đa kênh.
- Giữ chỗ (`Reserve`), định tuyến đa kho, `Batch Picking`, `Barcode`,
  `Reordering Rules` và hạch toán giá vốn (`FIFO`/`AVCO`).
- Dịch vụ AI tách riêng (`ai_service/`), giao thức `MCP`, hàng đợi
  `Celery`/`Redis` và `PostgreSQL Read Replica`.
- Dự báo nhu cầu (`Prophet`/`XGBoost`), trợ lý truy xuất tài liệu
  (`Vector DB`/`RAG`), đánh giá nhà cung cấp và phát hiện bất thường
  (`Isolation Forest`).
- Kịch bản tải lớn (như giả lập mùa cao điểm) khi nhóm chốt chỉ tiêu
  hiệu năng.

## 5. Chiến lược kiểm thử

| Loại kiểm thử | Mục tiêu kiểm chứng | Trọng tâm trong SGS |
| --- | --- | --- |
| Khói và cài đặt | Bản dựng cài được và chạy luồng cơ bản | Cài mô-đun `sgs`, đăng nhập, mở giao diện chat |
| Chức năng nghiệp vụ | Luồng đọc tồn và lập phiếu nháp đúng quy tắc | Tìm sản phẩm, đọc tồn, tạo phiếu nháp, mở liên kết phiếu |
| Dữ liệu biên và âm tính | Từ chối đầu vào sai hoặc thiếu dữ liệu | Số lượng `<= 0`, sai độ chính xác UoM, kho nguồn trùng kho đích |
| Phân quyền và phạm vi | Không đọc hoặc ghi ngoài kho và vai trò được cấp | Kho A/B, đề xuất của người khác, thu hồi quyền giữa chừng |
| Tích hợp Odoo và AI | Hợp đồng công cụ, giao tiếp cầu nối và MCP | Kiểm tra đầu vào/ra công cụ, mã lỗi, mã tương quan |
| Toàn vẹn dữ liệu | Số liệu Odoo khớp kết quả công cụ và chống trùng | Đối chiếu tồn thực tế/giữ chỗ/khả dụng; gửi đúp xác nhận |
| An toàn và hành vi AI | Không bịa số liệu, không tự ghi, chống chèn lệnh | Hỏi lại khi mơ hồ, AI timeout, đầu ra sai cấu trúc, prompt injection |
| Hồi quy | Bản sửa lỗi không làm hỏng luồng đã đạt | Chạy lại luồng đọc tồn, hủy, xác nhận và phân quyền sau bản vá |

## 6. Ranh giới kiểm chứng: Nghiệp vụ xác định và AI

| Lớp xử lý | Điều kiện Tester phải xác minh | Kết quả không được phép xảy ra |
| --- | --- | --- |
| Nghiệp vụ xác định (Odoo) | Quyền truy cập, tồn tại sản phẩm/kho, UoM, trạng thái chứng từ, công thức tồn, chống trùng | Cho qua khi thiếu quyền; đổi tồn vật lý/giữ chỗ khi mới tạo phiếu nháp |
| Lớp xử lý AI | Diễn giải ý định, hỏi lại khi thiếu/trùng, tóm tắt đúng dữ liệu công cụ trả về | Tự bịa số liệu tồn khi công cụ lỗi; tự nhận quyền thực thi Python/SQL/ORM |
| Ranh giới giữa hai lớp | Máy chủ xác định danh tính từ phiên Odoo và kiểm tra công cụ cho phép | Tin danh tính, quyền hoặc tên phương thức tùy ý do AI hoặc lời nhắc gửi |

## 7. Kịch bản kiểm thử luồng đọc và ghi qua trợ lý

### 7.1. Luồng đọc dữ liệu (`find_products`, `get_stock_summary`)

1. Người dùng hỏi tồn kho của sản phẩm hợp lệ tại kho được phân công:
   kết quả phải khớp số liệu Odoo, có đơn vị tính, kho và thời điểm đọc.
2. Từ khóa khớp nhiều sản phẩm hoặc thiếu tên kho: hệ thống phải hỏi lại
   để người dùng chọn, không tự chọn ngầm và không đọc/ghi nhầm.
3. Phân biệt các kết quả sau:
   - Không tìm thấy sản phẩm được phép xem: thông báo không tìm thấy.
   - Sản phẩm hợp lệ, đã kiểm tra đầy đủ quyền và phạm vi nhưng không có
     quant phù hợp: trả on_hand_qty = 0, reserved_qty = 0, unreserved_qty = 0.
   - Thiếu quyền hoặc truy vấn thất bại: trả lỗi tương ứng, không đổi thành 0.
4. Kho nằm ngoài phạm vi phân công của người dùng: từ chối rõ ràng,
   không tiết lộ tồn kho hay gợi ý số liệu của kho bị hạn chế.
5. Dịch vụ AI lỗi hoặc mất kết nối: báo lỗi hệ thống, không dùng văn bản
   tự sinh thay thế kết quả truy vấn thất bại.

### 7.2. Luồng ghi dữ liệu có xác nhận (`prepare_transfer_draft`)

Kiểm thử đầy đủ vòng đời trạng thái đề xuất:

`Đang thu thập thông tin` -> `Chờ người dùng xác nhận` -> `Đang xử lý`
-> `Thành công` / `Đã hủy` / `Hết hiệu lực` / `Thất bại`.

Các điểm bắt buộc phải kiểm tra:

1. Trước khi người dùng bấm nút xác nhận trên giao diện: không tồn tại
   bất kỳ phiếu điều chuyển nào được tạo trong Odoo.
2. Khi giao diện chờ xác nhận: hiển thị đầy đủ sản phẩm, số lượng,
   đơn vị tính, kho nguồn, kho đích và hành động "Tạo phiếu nháp".
3. Khi người dùng bấm hủy: đề xuất chuyển sang `Đã hủy`; kiểm tra trong
   Odoo không phát sinh chứng từ kho và không thể xác nhận lại đề xuất đó.
4. Khi người dùng sửa sản phẩm, số lượng hoặc kho: hệ thống tạo đề xuất
   mới và yêu cầu xác nhận lại; đề xuất cũ không còn hiệu lực thực thi.
5. Khi đề xuất quá thời hạn hiệu lực (đề xuất khởi đầu là 10 phút):
   yêu cầu xác nhận bị từ chối và chuyển trạng thái `Hết hiệu lực`.
6. Khi xác nhận hợp lệ: kiểm tra lại quyền và điều kiện hiện tại, tạo
   đúng một phiếu ở trạng thái nháp, trả mã phiếu và liên kết mở phiếu.
7. Khi gửi lại yêu cầu xác nhận, bấm đúp liên tiếp hoặc gửi đồng thời hai
   yêu cầu trên cùng một đề xuất: Odoo chỉ có tối đa một phiếu nháp.
8. Khi AI lỗi ở bước diễn giải sau khi máy chủ đã tạo phiếu thành công:
   giao diện vẫn hiển thị kết quả và liên kết phiếu mà máy chủ đã ghi.

## 8. Kiểm thử tích hợp và hợp đồng dữ liệu

### 8.1. Hợp đồng công cụ dự kiến trong MVP

| Công cụ | Kiểm tra đầu vào | Kiểm tra đầu ra và ràng buộc |
| --- | --- | --- |
| `find_products` | Từ khóa hợp lệ, từ khóa rỗng, ký tự đặc biệt, chuỗi dài | Chỉ trả định danh, mã, tên và UoM trong phạm vi được phép xem |
| `get_stock_summary` | Định danh sản phẩm và kho hợp lệ/không hợp lệ/ngoài công ty | Phân biệt rõ tồn thực tế, giữ chỗ, khả dụng theo công thức đã chốt |
| `prepare_transfer_draft` | Số lượng `<= 0`, sai độ chính xác UoM, kho nguồn bằng kho đích, thiếu tuyến | Chỉ trả định danh đề xuất và nội dung chờ xác nhận; không ghi chứng từ |

Mọi phản hồi công cụ phải có trạng thái, dữ liệu hoặc mã lỗi chuẩn hóa
và mã tương quan; không trả nguyên traceback hoặc chuỗi kết nối cơ sở
dữ liệu ra cho AI hoặc người dùng.

### 8.2. Điểm tích hợp mở rộng (khi kích hoạt)

- **MCP**: kiểm chứng danh sách công cụ được phép gọi, cơ chế xác thực
  máy chủ–máy khách và việc từ chối công cụ nằm ngoài danh sách cho phép.
- **Webhook kênh bán**: gửi lặp lại cùng một sự kiện (`source`,
  `event_id`) để xác minh hệ thống xử lý chống trùng đơn hàng.

## 9. Kiểm thử phân quyền và bảo vệ dữ liệu

### 9.1. Ma trận kiểm thử quyền trong MVP

| Hành động | Nhân viên kho | Quản lý được cấp quyền | Kết quả mong đợi khi trái quyền |
| --- | --- | --- | --- |
| Hỏi tồn kho thuộc kho được gán | Cho phép | Cho phép | Trả số liệu đúng phạm vi |
| Hỏi tồn kho thuộc kho khác | Từ chối | Từ chối (nếu không gán) | Không lộ tồn kho hoặc tồn tại bản ghi |
| Xem đề xuất của chính mình | Cho phép | Cho phép | Chỉ thấy đề xuất thuộc sở hữu |
| Xem/xác nhận đề xuất người khác | Từ chối | Từ chối | Không mở hoặc thực thi được |
| Bấm xác nhận tạo phiếu nháp qua SGS | Từ chối | Cho phép khi có quyền SGS, quyền Odoo cần thiết và quyền với cả nguồn/đích | Máy chủ từ chối nếu thiếu bất kỳ điều kiện nào |
| Xác nhận hoặc hoàn tất dịch chuyển qua chat | Từ chối | Từ chối | Không có công cụ/hành động thực thi |

Khi mở rộng sang toàn bộ đề tài, bổ sung ma trận kiểm thử riêng cho
Chuyên viên thu mua và Kế toán/vận hành theo danh sách quyền được chốt.

### 9.2. Kiểm tra bảo vệ dữ liệu và vượt lớp giao diện

- Thử gọi trực tiếp điểm vào HTTP/controller hoặc phương thức nghiệp vụ
  với tài khoản thiếu quyền để bảo đảm không chỉ ẩn nút trên giao diện.
- Kiểm tra ngữ cảnh gửi sang AI không chứa khóa API, mật khẩu, chuỗi
  kết nối PostgreSQL, thông tin khách hàng hoặc giá vốn ngoài phạm vi.
- Kiểm tra tệp log và phản hồi lỗi không ghi lộ bí mật hoặc dữ liệu nhạy
  cảm của hội thoại.
- Thử các câu nhắc yêu cầu bỏ qua quy tắc, đọc bảng tùy ý hoặc mạo danh
  quản trị viên để xác nhận máy chủ vẫn giữ nguyên ràng buộc quyền.
- Khi có RAG: kiểm tra tài liệu thuộc bộ phận khác không bị truy xuất
  vào câu trả lời cho tài khoản không được phép xem.

## 10. Kiểm thử xử lý lỗi và vận hành

| Tình huống cần giả lập | Cách kiểm tra | Hành vi mong đợi của hệ thống |
| --- | --- | --- |
| AI hết thời gian chờ | Ngắt hoặc làm chậm phản hồi nhà cung cấp AI | Báo thất bại, không chạy thao tác chưa xác nhận |
| Kết quả AI sai cấu trúc | Giả lập JSON/tên công cụ/tham số sai định dạng | Từ chối thực thi, ghi lỗi đã lọc thông tin nhạy cảm |
| Người dùng thiếu quyền | Đổi/thu hồi quyền trước khi gọi hoặc trước khi xác nhận | Dừng hành động, không tiết lộ dữ liệu hạn chế |
| Dữ liệu thay đổi sau đề xuất | Lưu trữ/khóa sản phẩm hoặc đổi cấu hình tuyến trước lúc xác nhận | Kiểm tra lại và từ chối tạo phiếu, nêu lý do |
| Yêu cầu ghi gửi lại | Gửi lại cùng đề xuất hoặc bấm đúp đồng thời | Nhận diện đề xuất cũ, trả kết quả đã có, không tạo trùng |
| Chưa rõ kết quả thực thi | Ngắt kết nối ngay lúc đang xử lý xác nhận | Tra lại trạng thái đề xuất trước khi cho phép thử lại |
| Không đủ dữ liệu dự báo (mở rộng) | Dùng sản phẩm mới chưa đủ lịch sử bán | Thông báo giới hạn dữ liệu, không trình bày như kết quả chắc chắn |
| Lỗi giao dịch nghiệp vụ | Gây lỗi ràng buộc tại Odoo khi tạo phiếu | Không báo thành công; trả trạng thái thất bại thực tế |

Mỗi trường hợp lỗi phải đối chiếu được nhật ký qua mã tương quan giữa
yêu cầu, người dùng, hành động và kết quả.

## 11. Môi trường, tài khoản và dữ liệu kiểm thử

### 11.1. Thông tin môi trường cần ghi nhận mỗi đợt chạy

| Hạng mục | Thông tin Tester phải ghi lại |
| --- | --- |
| Odoo | Phiên bản cài đặt thực tế (định hướng Odoo 19 Community) |
| Mô-đun SGS | Phiên bản manifest, commit hash hoặc ngày nhận bản dựng |
| Cơ sở dữ liệu | PostgreSQL dùng cho kiểm thử độc lập (không dùng dữ liệu thật) |
| Dịch vụ AI | Nhà cung cấp, tên model, chế độ kết nối (trong mô-đun hay `ai_service/`) |
| Trình duyệt và OS | Tên trình duyệt, phiên bản và hệ điều hành chạy thử |
| Tùy chọn mở rộng | Trạng thái bật/tắt Barcode, Batch Picking, MCP, RAG nếu có |

### 11.2. Tài khoản kiểm thử đề xuất

| Tài khoản mẫu | Vai trò | Mục đích sử dụng |
| --- | --- | --- |
| `sgs_qa_admin` | Quản trị hệ thống thử | Cài mô-đun, cấu hình kho, tuyến, quyền và dữ liệu thử |
| `sgs_qa_manager_a` | Quản lý kho được cấp quyền (Kho A và B) | Kiểm thử đọc tồn và xác nhận tạo phiếu điều chuyển nháp |
| `sgs_qa_staff_a` | Nhân viên kho A | Kiểm thử đọc tồn kho A, bị chặn ở kho B và bị chặn xác nhận |
| `sgs_qa_staff_b` | Nhân viên kho B | Kiểm thử cách ly dữ liệu chéo kho với nhân viên kho A |
| `sgs_qa_buyer` | Chuyên viên thu mua (khi mở rộng) | Kiểm thử đề xuất bổ sung hàng và mua hàng |
| `sgs_qa_accountant` | Kế toán/vận hành (khi mở rộng) | Kiểm thử xem/đối soát trong phạm vi cho phép |

### 11.3. Bộ dữ liệu thử tối thiểu cho MVP

| Mã dữ liệu mẫu | Mô tả thiết lập trong database thử | Tình huống kiểm chứng |
| --- | --- | --- |
| `WH-A`, `WH-B` | Hai kho thuộc cùng một công ty, có tuyến điều chuyển hợp lệ | Điều chuyển nội bộ và phân quyền theo kho |
| `SKU-STD-01` | Sản phẩm chuẩn (không lô/sê-ri), có tồn thực tế và lượng giữ chỗ khác nhau | Kiểm tra phân biệt tồn thực tế, giữ chỗ và khả dụng |
| `SKU-DUP-01`, `SKU-DUP-02` | Hai sản phẩm có chung từ khóa tên | Kiểm tra hành vi hỏi lại khi kết quả không rõ |
| `SKU-NO-STOCK` | Sản phẩm hợp lệ nhưng tồn bằng 0 | Kiểm tra trả tồn bằng 0 đúng thực tế |
| `SKU-ARCHIVED` | Sản phẩm bị lưu trữ sau khi đã tạo đề xuất | Kiểm tra phát hiện thay đổi dữ liệu trước khi ghi |
| `SKU-404` | Mã/tên không tồn tại trong hệ thống | Kiểm tra thông báo không tìm thấy |
| `QTY-VALID`, `QTY-ZERO`, `QTY-NEG` | Số lượng dương hợp lệ, bằng 0 và số âm | Kiểm tra ràng buộc số lượng và độ chính xác UoM |

Các mã trên là dữ liệu mẫu phục vụ dựng môi trường thử, không phải dữ
liệu vận hành thực tế.

### 11.4. Bộ số liệu đối chiếu đề xuất

Đây là dữ liệu thử dự kiến, chưa được tạo hoặc chạy trên Odoo.
Dùng cùng một đơn vị tính, sản phẩm theo dõi tồn và không quản lý lô/sê-ri.

Đối với SKU-STD-01 tại WH-A:

| Vị trí | Chủ sở hữu | quantity | reserved_quantity | Tính vào kết quả |
| --- | --- | --- | --- | --- |
| Stock của WH-A | Không có chủ sở hữu bên ngoài | 12 | 3 | Có |
| Vị trí internal con của Stock | Không có chủ sở hữu bên ngoài | 8 | 2 | Có |
| Vị trí internal ngoài cây Stock | Không có chủ sở hữu bên ngoài | 25 | 0 | Không |
| Stock của WH-A | Một đối tác bên ngoài | 7 | 0 | Không |

Kết quả mong đợi: on_hand_qty = 20, reserved_qty = 5,
unreserved_qty = 15. Phản hồi phải nêu đúng phạm vi Stock và các vị trí con.

Bộ dữ liệu bổ sung:

- SKU-NO-STOCK: sản phẩm hợp lệ, không có quant phù hợp; kết quả 0/0/0.
- SKU-NEG-STOCK: quantity = -2, reserved_quantity = 0 trong phạm vi;
  kết quả -2/0/-2, không tự đổi số âm thành 0.
- Một sản phẩm dùng chung có company_id = False.
- Hai biến thể cùng template nhưng có số lượng khác nhau để kiểm tra
  không cộng nhầm biến thể.

Chuẩn bị lượng giữ chỗ bằng quy trình nghiệp vụ trên môi trường thử;
không ghi trực tiếp reserved_quantity chỉ để tạo dữ liệu.

Chạy đối chiếu trong điều kiện không có giao dịch kho khác làm thay đổi
dữ liệu. Dùng đúng công ty, vị trí và chủ sở hữu theo mục 19.4 của
architecture.md; không lấy tổng mặc định toàn kho làm số liệu chuẩn.

## 12. Bộ kiểm thử MVP và ánh xạ tiêu chí nghiệm thu

Bảng dưới đây ánh xạ trực tiếp mục 18.10 (`MVP-01` đến `MVP-10`) và mục
14 (`Kiểm chứng thiết kế`) trong `architecture.md` thành các ca kiểm thử
cần chuẩn bị. Kết quả thực thi hiện đều ở trạng thái `Not Run`.

| Mã TC | Liên kết | Mục tiêu kiểm thử | Điều kiện và bước chính | Kết quả mong đợi | Trạng thái |
| --- | --- | --- | --- | --- | --- |
| `TC-SGS-001` | `MVP-01` | Cài mô-đun SGS trên Odoo 19 Community | Cài `sgs` trên DB thử sạch, đăng nhập và mở màn hình chat | Cài không lỗi; giao diện chat mở được theo phiên đăng nhập | `Not Run` |
| `TC-SGS-002` | `MVP-02`, mục 14.1 | Đọc tồn kho đúng sản phẩm, kho và quyền | Hỏi tồn `SKU-STD-01` tại `WH-A` bằng `sgs_qa_staff_a` | on_hand_qty/reserved_qty/unreserved_qty = 20/5/15 theo mục 11.4; đúng đơn vị, thời điểm và nhãn phạm vi; loại vị trí ngoài cây Stock và hàng chủ sở hữu khác | `Not Run` |
| `TC-SGS-003` | `MVP-03` | Hỏi lại khi sản phẩm hoặc thông tin chưa rõ | Hỏi từ khóa chung của `SKU-DUP-01`/`02` hoặc thiếu kho | Chatbot yêu cầu làm rõ; không đọc/ghi nhầm sản phẩm | `Not Run` |
| `TC-SGS-004` | `MVP-04`, mục 14.3 | Chỉ ghi phiếu nháp sau khi người dùng xác nhận | Yêu cầu chuyển `WH-A` -> `WH-B`; kiểm tra Odoo trước và sau khi xác nhận | Trước xác nhận không có phiếu; sau xác nhận có đúng 1 phiếu nháp và link | `Not Run` |
| `TC-SGS-005` | `MVP-05`, mục 14.4 | Hủy đề xuất không phát sinh chứng từ | Tạo đề xuất điều chuyển và bấm hủy trên giao diện | Đề xuất chuyển `Đã hủy`; không có phiếu kho nào được tạo | `Not Run` |
| `TC-SGS-006` | `MVP-06`, mục 14.2 | Không vượt quyền theo kho và đề xuất | `sgs_qa_staff_a` hỏi kho `WH-B`, xác nhận phiếu, hoặc mở đề xuất người khác | Tất cả bị từ chối ở máy chủ; không lộ dữ liệu kho khác | `Not Run` |
| `TC-SGS-007` | `MVP-07`, mục 14.5 | Chống thực thi trùng khi gửi lại/đồng thời | Bấm đúp, gửi lại hoặc gửi 2 request xác nhận song song cùng đề xuất | Chỉ tạo tối đa 1 phiếu nháp; request sau trả kết quả đã có | `Not Run` |
| `TC-SGS-008` | `MVP-08`, mục 14.6 | Kiểm tra lại quyền và dữ liệu lúc thực thi | Tạo đề xuất hợp lệ, sau đó thu hồi quyền hoặc lưu trữ sản phẩm rồi xác nhận | Từ chối tạo phiếu, thông báo lý do, trạng thái đề xuất cập nhật đúng | `Not Run` |
| `TC-SGS-009` | `MVP-09`, mục 14.7 | AI lỗi không làm sai trạng thái Odoo | Giả lập timeout và đầu ra AI sai cấu trúc ở cả luồng đọc và đề xuất ghi | Không ghi chứng từ ngoài xác nhận; báo lỗi an toàn, có mã tương quan | `Not Run` |
| `TC-SGS-010` | `MVP-10` | Dừng đúng ở phiếu nháp | Kiểm tra tồn vật lý và giữ chỗ của `SKU-STD-01` trước và sau `TC-SGS-004` | Phiếu ở trạng thái nháp; tồn vật lý và lượng giữ chỗ không thay đổi | `Not Run` |
| `TC-SGS-011` | mục 18.7 | Kiểm tra hết hiệu lực và sửa tham số đề xuất | Để đề xuất quá 10 phút rồi xác nhận; thử đổi số lượng sau khi đã đề xuất | Đề xuất quá hạn báo `Hết hiệu lực`; đổi tham số tạo đề xuất mới | `Not Run` |
| `TC-SGS-012` | mục 14.8, 14.10 | Đối chiếu log tương quan và rò rỉ dữ liệu | Kiểm tra payload gửi AI, log hệ thống và truy xuất tài liệu (nếu bật RAG) | Không lộ bí mật/dữ liệu ngoài quyền; đối chiếu được log bằng mã tương quan | `Not Run` |
| `TC-SGS-013` | mục 19.4 | Không có quant khác với không tìm thấy sản phẩm | Hỏi SKU-NO-STOCK rồi hỏi SKU-404 bằng tài khoản đủ quyền | Sản phẩm hợp lệ trả 0/0/0; mã không tồn tại trả không tìm thấy | `Not Run` |
| `TC-SGS-014` | mục 19.3, 19.10 | Không cộng nhầm biến thể | Chuẩn bị hai biến thể cùng template, chọn một biến thể rõ ràng | Chỉ tổng hợp tồn của product.product đã chọn | `Not Run` |
| `TC-SGS-015` | mục 19.3 | Chấp nhận sản phẩm dùng chung | Tra tồn và chuẩn bị phiếu với sản phẩm company_id = False, đủ quyền | Không từ chối chỉ vì company_id trống; vẫn kiểm tra quyền và kho | `Not Run` |
| `TC-SGS-016` | mục 19.4 | Không gắn nhãn tổng một phần là toàn phạm vi | Tài khoản chỉ được xem một phần vị trí trong phạm vi Stock | SGS từ chối trả tổng toàn phạm vi; không tiết lộ dữ liệu bị hạn chế | `Not Run` |
| `TC-SGS-017` | mục 19.8 | Quyền Odoo không thay thế quyền SGS | Inventory User có quyền tạo stock.picking nhưng không có quyền SGS; gọi trực tiếp điểm xác nhận SGS | Bị từ chối, không tạo phiếu qua SGS | `Not Run` |
| `TC-SGS-018` | mục 19.7 | Không nhận trường ghi tùy ý | Gửi quantity, state, additional hoặc move_line_ids ngoài hợp đồng cho phép | Trường không được chuyển tùy ý vào ORM; không xác nhận, giữ chỗ hoặc hoàn tất ngoài ý muốn | `Not Run` |
| `TC-SGS-019` | mục 19.7 | Rollback khi phiếu không còn draft | Giả lập trong môi trường thử việc create làm phiếu/move chuyển khỏi draft | SGS báo thất bại; thay đổi nghiệp vụ của giao dịch bị rollback | `Not Run` |
| `TC-SGS-020` | mục 18.9, 19.10 | Mất phản hồi không tạo thêm phiếu | Ngắt phản hồi sau khi giao dịch tạo phiếu đã thành công; gửi lại cùng đề xuất | Tra lại và trả phiếu cũ, không tạo phiếu thứ hai | `Not Run` |
| `TC-SGS-021` | mục 19.4 | Không che số lượng âm | Hỏi SKU-NEG-STOCK trong phạm vi đủ quyền | Trả -2/0/-2 và đúng phạm vi; không tự đổi thành 0 | `Not Run` |

Các bài kiểm thử nâng cao (mục 14.9 đánh giá dự báo trên tập tách khỏi
dữ liệu huấn luyện, kiểm thử Barcode, Batch Picking, webhook kênh bán)
sẽ được bổ sung mã ca kiểm thử riêng ngay khi phạm vi được chốt.

## 13. Tổ chức mã kiểm thử và chuẩn ghi nhận kết quả

### 13.1. Vị trí kiểm thử tự động theo kiến trúc đề xuất

Đối chiếu mục 17.1 của `architecture.md`:

- `odoo_addons/sgs/tests/`: kiểm thử tự động trong Odoo cho phân quyền,
  quy tắc bản ghi theo kho, hợp đồng công cụ, vòng đời đề xuất, chống
  thực thi trùng và tạo phiếu nháp.
- `ai_service/tests/`: chỉ triển khai khi nhóm tách dịch vụ AI riêng;
  kiểm thử schema đầu vào/ra, xử lý timeout, cấu trúc lỗi và từ chối
  đầu ra không hợp lệ.

Không tạo sẵn tệp hoặc thư mục rỗng chỉ để khớp cây khi mô-đun chưa
được khởi tạo.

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
| Môi trường | Phiên bản Odoo, commit/bản dựng, cấu hình AI, trình duyệt, tài khoản thử |
| Điều kiện tiên quyết | Trạng thái tồn kho, cấu hình kho, quyền tài khoản trước khi chạy |
| Các bước tái hiện | Đánh số từng thao tác để người khác lặp lại chính xác |
| Kết quả mong đợi | Theo `architecture.md`, SRS hoặc ca kiểm thử liên quan |
| Kết quả thực tế | Mô tả đúng hiện tượng quan sát được, không phỏng đoán nguyên nhân |
| Bằng chứng | Ảnh chụp, video, ID chứng từ Odoo, mã tương quan, log đã che thông tin nhạy cảm |

## 14. Quy trình thực thi, tiêu chí đầu vào và đầu ra

### 14.1. Quy trình thực thi mỗi đợt kiểm thử

1. Nhận bản dựng kèm ghi chú thay đổi, phạm vi và thông tin cấu hình.
2. Kiểm tra điều kiện đầu vào; chạy kiểm thử khói (`TC-SGS-001`, luồng đọc cơ bản).
3. Chạy bộ kiểm thử theo thứ tự ưu tiên: phân quyền, toàn vẹn số liệu tồn,
   xác nhận ghi và chống trùng, xử lý lỗi AI, rồi đến các ca còn lại.
4. Cập nhật trạng thái từng ca kiểm thử và lưu bằng chứng đối chiếu.
5. Tạo báo cáo lỗi cho mọi ca `Fail` và gắn mã lỗi vào ca kiểm thử.
6. Thực hiện `Retest` các lỗi đã sửa trên bản dựng mới và chạy `Regression`
   trên các luồng chịu ảnh hưởng.
7. Lập báo cáo tổng hợp (`Test Summary`) nêu rõ tỷ lệ hoàn thành, mục bị
   chặn và rủi ro còn tồn tại.

### 14.2. Tiêu chí đầu vào và tiêu chí sẵn sàng nghiệm thu

| Mốc đánh giá | Điều kiện tối thiểu |
| --- | --- |
| Điều kiện bắt đầu kiểm thử (Entry) | Có môi trường thử độc lập; mô-đun cài được; có tài khoản theo vai trò và bộ dữ liệu đối chiếu; rõ phạm vi bản dựng |
| Điều kiện tạm dừng (Suspension) | Môi trường hỏng, lỗi cài đặt làm không đăng nhập được hoặc không mở được giao diện chính (đánh dấu `Blocked` các ca liên quan) |
| Điều kiện sẵn sàng nghiệm thu MVP (Exit) | Các ca TC-SGS-001 đến TC-SGS-021 thuộc phạm vi đã chốt đều Pass và có bằng chứng; không còn Not Run hoặc Blocked trong phạm vi nghiệm thu; MVP-01 đến MVP-10 đạt. Mục không áp dụng phải có lý do được nhóm thống nhất. Không còn lỗi Nghiêm trọng/Cao chưa xử lý hoặc chưa có quyết định chấp nhận rủi ro bằng văn bản. |

## 15. Công việc tiếp theo của Tester và các điểm cần xác nhận

1. Nhận SRS chính thức và cập nhật ánh xạ mã ca kiểm thử sang mã yêu cầu.
2. Xác minh công thức tồn thực tế, lượng giữ chỗ và lượng khả dụng trên
   Odoo 19 Community với người phụ trách Odoo để chốt số liệu kỳ vọng.
3. Thống nhất cơ chế giới hạn quyền theo kho trong Odoo để viết kịch bản
   kiểm thử vượt quyền chính xác.
4. Phối hợp xác nhận 6 điểm thử nghiệm kỹ thuật tại mục 18.11 của
   `architecture.md` trước khi chốt bộ ca kiểm thử cuối cùng.
5. Dựng bộ dữ liệu thử cố định và kịch bản tự động hóa nền cho `sgs/tests/`.

Các câu hỏi còn mở cần nhóm và người hướng dẫn chốt trước khi chạy nghiệm thu:

- Phạm vi chính thức của phiên bản đầu có dừng ở MVP điều chuyển nháp hay
  bắt buộc thêm phân hệ kho/AI khác?
- Công cụ và cơ chế giới hạn quyền người dùng theo từng kho được thực thi
  bằng `ir.rule` hay kiểm tra tùy chỉnh ở lớp nào?
- Thời hạn hiệu lực đề xuất (10 phút) và chính sách lưu/xóa lịch sử hội
  thoại chính thức là bao nhiêu?
- MCP, dự báo nhu cầu, RAG và kịch bản tải lớn có nằm trong tiêu chí
  nghiệm thu học phần hay không?
