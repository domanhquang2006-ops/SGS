**ITC × ANTKING**

# BỘ HỒ SƠ DỰ ÁN TẬP THỂ
## STOCKFLOW – HỆ THỐNG QUẢN LÝ KHO LOGISTICS

*Pre-Development Documentation*  
Research • Requirements • Solution Design • Engineering Readiness

Phiên bản 1.0 – Draft for Team & Mentor Review  
Ngày lập: 09/12/2026  
Trạng thái: Hồ sơ tổng hợp trước phát triển

---

## THÔNG TIN KIỂM SOÁT TÀI LIỆU

| Thông tin | Nội dung |
| --- | --- |
| Tên dự án | StockFlow – Warehouse Management System cho Logistics |
| Loại tài liệu | Bộ hồ sơ tiền phát triển của tập thể |
| Đơn vị đào tạo | ITC × AntKing |
| Nền tảng bắt buộc theo brief | Odoo Community custom module, Python, Odoo 19, AI API OpenAI hoặc Claude |
| Nhóm thực hiện | Chưa có danh sách thành viên trong dữ liệu đầu vào |
| Nhóm trưởng | Chưa cung cấp |
| Người hướng dẫn / Product Owner | Mentor / đại diện nghiệp vụ AntKing – cần xác nhận |
| Phiên bản | 1.0 – Draft for Review |
| Phạm vi tài liệu | Tổng hợp yêu cầu, nghiệp vụ, nghiên cứu kỹ thuật, thiết kế, kế hoạch và readiness |

Nguyên tắc sử dụng: Ba bộ PowerPoint D1, D2 và D3 là căn cứ định hướng học phần và yêu cầu nộp hồ sơ. SRS StockFlow hiện có được dùng làm nguồn tham khảo nghiệp vụ. Những nội dung chưa có bằng chứng thực nghiệm hoặc chưa được AntKing xác nhận được ghi rõ là giả định/cần xác nhận, không trình bày như kết luận đã kiểm chứng.

## MỤC LỤC

- 1. Tóm tắt dự án và yêu cầu chính thức
- 2. Project Brief
- 3. Business Analysis và quy trình nghiệp vụ
- 4. Phạm vi sản phẩm và MVP
- 5. SRS – yêu cầu chức năng, phi chức năng và tiêu chí nghiệm thu
- 6. Nghiên cứu kỹ thuật Odoo
- 7. Nghiên cứu AI Chatbot
- 8. Technical Feasibility và POC
- 9. Solution Architecture
- 10. Thiết kế luồng tích hợp AI
- 11. Kế hoạch phát triển và backlog Sessions 5–19
- 12. Engineering Context: Git, README, AGENTS.md
- 13. Chiến lược kiểm thử
- 14. Phân công trách nhiệm tập thể
- 15. Rủi ro, câu hỏi mở và readiness gate
- 16. Kế hoạch nộp và nguồn tham chiếu

## 1. TÓM TẮT DỰ ÁN VÀ YÊU CẦU CHÍNH THỨC

### 1.1. Mục tiêu của bộ hồ sơ

Bộ hồ sơ này giúp toàn bộ thành viên có cùng cách hiểu về sản phẩm, người dùng, quy trình kho, phạm vi cần xây dựng, cách tích hợp AI với Odoo và cách chia công việc. Tài liệu được thiết kế để Developer có thể xác định phần cần làm, Tester có thể xác định cách kiểm tra và Mentor có thể đánh giá mức độ sẵn sàng.

### 1.2. Các yêu cầu bắt buộc từ brief của Mentor

| Mã | Yêu cầu chính thức | Cách đáp ứng trong StockFlow |
| --- | --- | --- |
| OFF-01 | AI Chatbot phải tích hợp trong custom module Odoo Community có thể cài đặt. | Chatbot là một phần của addon StockFlow; không làm chatbot độc lập tách khỏi Odoo. |
| OFF-02 | Python là ngôn ngữ chính; code sạch và có cấu trúc. | Dùng Python cho model, service, controller và tích hợp; phân lớp rõ ràng. |
| OFF-03 | Module Odoo phải hỗ trợ workflow nghiệp vụ của topic. | Hỗ trợ quy trình quản lý kho Logistics: nhập, xuất, điều chuyển, kiểm kê và tra cứu. |
| OFF-04 | Baseline: Python 3.x, Odoo 19, OpenAI hoặc Claude API. | Chốt phiên bản Python/PostgreSQL và nhà cung cấp AI trước khi triển khai. |
| OFF-05 | Nhóm tự cung cấp API key và chịu chi phí sử dụng. | Quản lý key bằng biến môi trường/secret; không commit lên Git. |
| OFF-06 | Có live demo, giải thích code và báo cáo chi tiết. | Kế hoạch phát triển bao gồm demo, kiểm thử, báo cáo và bàn giao. |

### 1.3. Sản phẩm cuối khóa

Sản phẩm cuối khóa là một custom module cài đặt được trên Odoo Community, mở rộng quy trình quản lý kho và tích hợp AI Chatbot để người dùng hỏi đáp dữ liệu nghiệp vụ. Sản phẩm phải cài đặt, chạy, kiểm chứng được và có thể giải thích cấu trúc code; không chỉ là giao diện chatbot minh họa.

## 2. PROJECT BRIEF

### 2.1. Tổng quan

StockFlow là hệ thống quản lý kho hàng hướng đến hoạt động Logistics. Hệ thống hỗ trợ quản lý danh mục sản phẩm, kho và vị trí lưu trữ; tiếp nhận hàng; xuất/giao hàng; điều chuyển nội bộ; kiểm kê và theo dõi số lượng tồn. Hệ thống sử dụng Odoo Community làm nền tảng ERP, đồng thời phát triển custom addon bằng Python để bổ sung chức năng phù hợp với phạm vi dự án.

### 2.2. Vấn đề nghiệp vụ

- Thông tin sản phẩm, số lượng và vị trí lưu trữ cần được tập trung để tránh tra cứu phân tán.
- Nhân viên kho cần theo dõi trạng thái phiếu nhập, phiếu xuất, điều chuyển và kiểm kê.
- Việc xác nhận giao dịch cần tuân thủ quyền hạn và quy tắc nghiệp vụ để hạn chế sai lệch tồn kho.
- Quản lý cần báo cáo tình hình tồn, biến động và các chứng từ đang chờ xử lý.
- Người dùng cần một cách tra cứu nhanh bằng ngôn ngữ tự nhiên; chatbot có thể hỗ trợ truy vấn nhưng không thay thế logic kiểm soát của Odoo.

### 2.3. Mục tiêu

1. Xây dựng module StockFlow có thể cài đặt trên Odoo Community 19.
2. Quản lý các nghiệp vụ kho cơ bản trong phạm vi MVP.
3. Tích hợp AI Chatbot để tiếp nhận câu hỏi và hỗ trợ tra cứu dữ liệu kho.
4. Đảm bảo dữ liệu được truy cập theo quyền người dùng và giao dịch kho đi qua workflow hợp lệ.
5. Có tài liệu, kiểm thử, demo và hướng dẫn cài đặt đủ để nhóm khác tiếp nhận.

### 2.4. Đối tượng sử dụng

| Vai trò | Nhiệm vụ |
| --- | --- |
| Quản trị hệ thống | Cấu hình hệ thống, tài khoản, nhóm quyền và module. |
| Quản lý kho | Theo dõi tồn, quản lý nghiệp vụ, xem xét các điều chỉnh cần phê duyệt. |
| Nhân viên kho | Thực hiện nhập, xuất, điều chuyển, kiểm kê và tra cứu. |
| Nhân viên CRM/Sales | Tra cứu đơn bán và trạng thái xử lý kho trong phạm vi được cấp quyền. |
| Nhân viên Logistics | Tiếp nhận bàn giao hàng hóa và cập nhật thông tin liên quan nếu nằm trong phạm vi. |
| Người dùng Chatbot | Đặt câu hỏi, tra cứu thông tin hoặc yêu cầu hỗ trợ trong quyền được cấp. |

### 2.5. Giá trị kỳ vọng

StockFlow hướng đến việc chuẩn hóa thao tác kho, tăng khả năng truy vết, giảm thời gian tra cứu và giúp thành viên vận hành hiểu được tình trạng xử lý. Chatbot hỗ trợ truy vấn tự nhiên, nhưng mọi dữ liệu và giao dịch chính thức vẫn do Odoo quản lý.

## 3. BUSINESS ANALYSIS VÀ QUY TRÌNH NGHIỆP VỤ

### 3.1. Phạm vi nghiệp vụ

Nghiệp vụ trọng tâm là quản lý luồng hàng trong kho: dữ liệu sản phẩm → tiếp nhận/nhập kho → lưu trữ theo vị trí → xuất/giao hàng hoặc điều chuyển → kiểm kê và báo cáo. CRM/Sales có thể là nguồn tham chiếu cho nhu cầu xuất hàng; Logistics có thể tiếp nhận bàn giao. Phạm vi tích hợp thực tế cần được đại diện AntKing xác nhận.

### 3.2. Quy trình nhập kho đề xuất

1. Nhân viên kho nhận thông tin hàng cần nhập từ chứng từ/đơn mua hoặc nguồn tiếp nhận được cấu hình.
2. Kiểm tra sản phẩm, số lượng, đơn vị tính, kho và vị trí nhận.
3. Tạo phiếu nhập trên Odoo và kiểm tra các dòng hàng.
4. Người có quyền xác nhận phiếu theo workflow Odoo.
5. Odoo ghi nhận dịch chuyển kho và cập nhật số lượng theo nghiệp vụ chuẩn.
6. Nhân viên kiểm tra kết quả và lịch sử chứng từ.

### 3.3. Quy trình xuất kho đề xuất

1. Nhân viên kho nhận yêu cầu xuất từ đơn bán hoặc yêu cầu được phân quyền.
2. Kiểm tra sản phẩm, số lượng, kho nguồn và tồn khả dụng.
3. Tạo phiếu xuất và chuẩn bị hàng theo vị trí.
4. Kiểm tra số lượng thực xuất và các điều kiện xác nhận.
5. Người có quyền xác nhận; Odoo thực hiện workflow xuất kho.
6. Trả trạng thái xử lý cho bộ phận liên quan theo quyền.

### 3.4. Quy trình điều chuyển nội bộ

1. Nhân viên chọn kho/vị trí nguồn và kho/vị trí đích.
2. Chọn sản phẩm và số lượng điều chuyển.
3. Hệ thống kiểm tra nguồn, đích, quyền và số lượng khả dụng.
4. Người có quyền xác nhận điều chuyển.
5. Odoo ghi nhận dịch chuyển; lịch sử và số lượng theo vị trí được cập nhật.

### 3.5. Quy trình kiểm kê

1. Quản lý hoặc người có quyền tạo đợt kiểm kê theo kho/vị trí/sản phẩm.
2. Nhân viên kiểm đếm và nhập số lượng thực tế.
3. Hệ thống tính chênh lệch so với dữ liệu đang ghi nhận.
4. Nhân viên nhập lý do và gửi duyệt nếu có chênh lệch.
5. Người được phân quyền xem xét và xác nhận điều chỉnh.
6. Odoo ghi nhận điều chỉnh qua cơ chế tồn kho chuẩn và lưu lịch sử.

### 3.6. Quy trình chatbot và Odoo

| Bước | Người dùng | Chatbot | Odoo |
| --- | --- | --- | --- |
| 1 | Gửi câu hỏi/yêu cầu. | Nhận nội dung và phiên hội thoại. | Xác thực phiên và người dùng. |
| 2 | Bổ sung thông tin nếu được hỏi. | Phân loại ý định; hỏi lại nếu thiếu dữ liệu. | Kiểm tra quyền truy cập chức năng. |
| 3 | Chờ kết quả. | Yêu cầu dữ liệu cần thiết. | Truy vấn qua ORM theo quyền user. |
| 4 | Xem đề xuất. | Diễn giải kết quả hoặc đề xuất thao tác. | Kiểm tra nghiệp vụ và tham số. |
| 5 | Xác nhận hoặc hủy. | Chờ xác nhận; không tự quyết định thay người dùng. | Nếu xác nhận hợp lệ, thực hiện workflow; nếu hủy thì không ghi. |
| 6 | Nhận kết quả. | Trình bày kết quả hoặc lỗi dễ hiểu. | Lưu trạng thái và lịch sử nghiệp vụ. |

### 3.7. Ngoại lệ cần xử lý

- Không tìm thấy sản phẩm, kho, vị trí hoặc chứng từ.
- Thiếu dữ liệu bắt buộc hoặc số lượng không hợp lệ.
- Người dùng không đủ quyền xem, tạo, sửa hoặc xác nhận.
- Tồn khả dụng không đủ hoặc chứng từ đã thay đổi trạng thái.
- Người dùng hủy thao tác trước khi xác nhận.
- Xảy ra xung đột khi nhiều người cùng xử lý dữ liệu.
- AI API timeout, hết quota, trả dữ liệu sai định dạng hoặc không khả dụng.

## 4. PHẠM VI SẢN PHẨM VÀ MVP

| Mức ưu tiên | Phạm vi chức năng | Lý do |
| --- | --- | --- |
| MUST HAVE | Custom Odoo Community module cài đặt được; Python là ngôn ngữ chính; AI Chatbot tích hợp API; bảo vệ API key. | Yêu cầu chính thức của Mentor. |
| MUST HAVE | Danh mục sản phẩm; kho/vị trí cơ bản; nhập kho; xuất kho; điều chuyển; kiểm kê; tra cứu tồn. | Workflow lõi của đề tài quản lý kho. |
| MUST HAVE | Chatbot tra cứu sản phẩm, tồn kho, chứng từ; xử lý thiếu dữ liệu và lỗi API. | Chatbot phải gắn với nghiệp vụ thực tế. |
| MUST HAVE | Kiểm tra quyền server-side; xác nhận thao tác ghi; audit/trace cơ bản. | Bảo vệ dữ liệu và tính toàn vẹn. |
| SHOULD HAVE | Liên kết CRM/Sales ở mức tra cứu đơn và trạng thái giao hàng; dashboard; cảnh báo tồn thấp. | Tăng giá trị sử dụng nếu nguồn lực cho phép. |
| COULD HAVE | Barcode, lot/serial, báo cáo nâng cao, lịch sử hội thoại đầy đủ. | Chỉ thực hiện khi workflow MVP ổn định và có xác nhận. |
| OUT OF SCOPE | Tối ưu tuyến xe, GPS đội xe, tính cước vận tải phức tạp, sản xuất, RFID/robot, mobile native. | Không cần thiết để chứng minh MVP và làm tăng rủi ro. |

Nguyên tắc: các yêu cầu bắt buộc trong brief chính thức luôn thuộc MVP, kể cả khi có độ khó cao. Những phần bổ sung phải được ưu tiên theo giá trị, công sức và thời gian.

## 5. SRS – YÊU CẦU VÀ TIÊU CHÍ NGHIỆM THU

Phần này tóm tắt các yêu cầu cốt lõi của StockFlow để liên kết với SRS chi tiết hiện có. Mỗi yêu cầu có mã định danh để truy vết sang thiết kế, backlog và test case.

### 5.1. Yêu cầu chức năng

| ID | Yêu cầu | Đầu vào / xử lý chính | Kết quả mong đợi |
| --- | --- | --- | --- |
| FR-PROD-01 | Quản lý sản phẩm/SKU | Tên, mã, đơn vị tính, barcode nếu dùng; kiểm tra trùng và quyền. | Sản phẩm được tạo/cập nhật hợp lệ. |
| FR-WH-01 | Quản lý kho và vị trí | Tên kho, mã, cấu trúc vị trí; kiểm tra tham chiếu. | Kho/vị trí được quản lý theo quyền. |
| FR-REC-01 | Nhập kho | Chứng từ, sản phẩm, số lượng, kho/vị trí nhận. | Phiếu nhập hợp lệ và trạng thái được cập nhật. |
| FR-DEL-01 | Xuất kho | Yêu cầu xuất, sản phẩm, số lượng, nguồn. | Kiểm tra tồn và xác nhận xuất hợp lệ. |
| FR-TRF-01 | Điều chuyển | Nguồn, đích, sản phẩm, số lượng. | Dịch chuyển được ghi nhận đúng. |
| FR-INV-01 | Kiểm kê | Phạm vi, số lượng thực tế, lý do chênh lệch. | Chênh lệch được xử lý theo quyền và lưu dấu vết. |
| FR-REP-01 | Báo cáo tồn kho | Bộ lọc kho, sản phẩm, thời gian, trạng thái. | Kết quả đúng dữ liệu và quyền truy cập. |
| FR-CRM-01 | Liên kết đơn bán | Đơn bán và chứng từ kho liên quan nếu module có sẵn. | Trạng thái kho được tra cứu theo quyền. |
| FR-AI-01 | Chatbot tiếp nhận câu hỏi | Nội dung, session, người dùng. | Chatbot phản hồi hoặc hỏi lại khi thiếu dữ liệu. |
| FR-AI-02 | Chatbot tra cứu dữ liệu kho | Ý định và tham số truy vấn; Odoo ORM kiểm tra quyền. | Trả dữ liệu đúng và chỉ trong phạm vi quyền. |
| FR-AI-03 | Chatbot đề xuất thao tác | Tool name và arguments từ AI; server validate. | Không thực thi nếu chưa hợp lệ và chưa xác nhận. |
| FR-AI-04 | Xử lý lỗi AI | Timeout, invalid response, quota, API failure. | Thông báo lỗi rõ; không làm hỏng nghiệp vụ kho. |

### 5.2. Yêu cầu phi chức năng

| ID | Nhóm | Tiêu chí |
| --- | --- | --- |
| NFR-01 | Hiệu năng | Đo thời gian phản hồi trên môi trường demo; mục tiêu truy vấn thông thường đề xuất ≤ 3 giây, cần kiểm chứng trên dữ liệu/hạ tầng thực tế. |
| NFR-02 | Bảo mật | Xác thực người dùng; ACL/record rules; mọi kiểm tra quyền ở server-side. |
| NFR-03 | Toàn vẹn dữ liệu | Không sửa tồn trực tiếp bằng SQL; giao dịch qua workflow/ORM Odoo. |
| NFR-04 | Khả dụng | Có xử lý lỗi, timeout và fallback; demo hoạt động ổn định trong các buổi đánh giá. |
| NFR-05 | Mở rộng | Có thể bổ sung sản phẩm, vị trí và nghiệp vụ mà không sửa Odoo core. |
| NFR-06 | Bảo trì | Addon phân lớp rõ; có hướng dẫn cài đặt và test. |
| NFR-07 | Truy vết | Lưu người thao tác, thời điểm, chứng từ và trạng thái đối với giao dịch quan trọng. |
| NFR-08 | Bảo vệ bí mật | API key và thông tin kết nối không được commit hoặc ghi log. |
| NFR-09 | Tương thích | Chốt và kiểm tra phiên bản Odoo, Python, PostgreSQL trước khi phát triển. |
| NFR-10 | Dễ sử dụng | Form có nhãn, trường bắt buộc và thông báo lỗi dễ hiểu. |

### 5.3. Tiêu chí nghiệm thu MVP

- Custom module cài được trên đúng môi trường Odoo Community 19 của nhóm.
- Các luồng nhập, xuất, điều chuyển và kiểm kê có thể thực hiện và đối chiếu dữ liệu.
- Người dùng chỉ xem và thao tác trong phạm vi quyền.
- Chatbot gọi được AI API thật trong môi trường demo; API key được bảo vệ.
- Chatbot trả lời được bộ câu hỏi kiểm thử về dữ liệu kho, đồng thời không tự bịa dữ liệu khi không tìm thấy.
- Không phát sinh thao tác ghi khi người dùng chưa xác nhận hoặc server validation thất bại.
- Có README, AGENTS.md, hướng dẫn setup, test evidence và demo.

## 6. NGHIÊN CỨU KỸ THUẬT ODOO

### 6.1. Nền tảng dự kiến

| Thành phần | Lựa chọn/ghi chú |
| --- | --- |
| ERP | Odoo Community 19 theo brief chính thức. |
| Backend | Python 3.x; phiên bản minor cụ thể cần chốt theo yêu cầu Odoo 19 và môi trường. |
| Database | PostgreSQL; phiên bản cần chốt và kiểm thử. |
| Custom module | StockFlow addon, không sửa trực tiếp mã nguồn lõi Odoo. |
| AI Provider | OpenAI API hoặc Claude API; chưa chốt nhà cung cấp/model. |
| Source control | GitHub/GitLab hoặc nền tảng nhóm đã chọn; cần ghi repo thực tế. |
| Project tracking | Trello/Jira/board tương đương; cần thống nhất trong nhóm. |

### 6.2. Model Odoo cần nghiên cứu

Các model dưới đây là ứng viên để nhóm kiểm tra trên đúng Odoo Community 19. Không xem tên model hoặc field là đã được xác minh chỉ dựa trên nội dung AI. Cần đối chiếu source code/tài liệu đúng phiên bản và tạo bằng chứng thử nghiệm.

| Nghiệp vụ | Model ứng viên | Mục đích kiểm tra |
| --- | --- | --- |
| Sản phẩm | product.template, product.product | Mẫu sản phẩm, biến thể và trường định danh. |
| Tồn kho | stock.quant | Số lượng theo sản phẩm và vị trí; xác định cách đọc tồn phù hợp. |
| Dịch chuyển | stock.move | Dòng dịch chuyển hàng và trạng thái. |
| Phiếu kho | stock.picking | Chứng từ nhập/xuất/điều chuyển và workflow. |
| Kho/vị trí | stock.warehouse, stock.location | Cấu trúc kho và vị trí. |
| Đối tác | res.partner | Khách hàng/nhà cung cấp. |
| Đơn bán | sale.order | Nguồn tham chiếu cho quy trình xuất nếu Sales được đưa vào phạm vi. |
| Người dùng | res.users | Người dùng hiện tại và phân quyền. |

### 6.3. Các nội dung phải xác minh

- Ứng dụng/module nào có sẵn trong Odoo Community 19 và dependency thực tế.
- Model, field, quan hệ và trạng thái thực tế trên đúng phiên bản.
- Phương thức chuẩn để tạo, kiểm tra và xác nhận chứng từ; không tự cập nhật tồn ngoài workflow.
- ACL, groups và record rules áp dụng với từng vai trò.
- Điểm mở rộng qua inherited model, view, action, controller hoặc service.
- Khả năng cài đặt, nâng cấp và chạy test của custom addon.

### 6.4. Nguyên tắc kỹ thuật

- Không sửa trực tiếp mã nguồn lõi Odoo.
- Không cập nhật số tồn trực tiếp bằng SQL hoặc ghi đè dữ liệu tồn.
- Dùng Odoo ORM và các workflow nghiệp vụ đã xác minh.
- Kiểm tra quyền ở phía server; ẩn nút trên giao diện không được xem là biện pháp bảo mật đủ.
- Kiểm tra lại trạng thái và số lượng ngay trước thao tác xác nhận.

## 7. NGHIÊN CỨU AI CHATBOT

### 7.1. Vai trò của AI

| AI/LLM nên làm | Python/Odoo phải làm |
| --- | --- |
| Hiểu câu hỏi bằng ngôn ngữ tự nhiên. | Xác thực người dùng và phân quyền. |
| Phân loại ý định và xác định thông tin còn thiếu. | Truy vấn dữ liệu chính thức qua ORM. |
| Tóm tắt và diễn đạt kết quả nghiệp vụ. | Tính toán tồn, kiểm tra số lượng và trạng thái. |
| Đề xuất tool/function call với tham số có cấu trúc. | Validate tool, thực thi workflow và ghi dữ liệu. |
| Duy trì ngữ cảnh hội thoại trong giới hạn. | Quản lý session, transaction, audit và lỗi. |

### 7.2. Luồng hội thoại

1. Người dùng gửi câu hỏi từ giao diện chatbot trong Odoo.
2. Chatbot service nhận session, user và nội dung; kiểm tra quyền sử dụng chatbot.
3. Service phân loại: câu hỏi hội thoại thông thường, tra cứu dữ liệu kho hay yêu cầu thao tác.
4. Nếu cần dữ liệu, service truy vấn Odoo bằng ORM theo quyền người dùng.
5. Service gửi prompt, context tối thiểu và tool definitions cần thiết đến AI provider.
6. AI trả lời hoặc đề xuất tool call; server parse và kiểm tra schema/whitelist.
7. Với thao tác ghi, hệ thống hiển thị nội dung và yêu cầu người dùng xác nhận.
8. Sau xác nhận, server kiểm tra lại quyền, trạng thái, số lượng và business rules rồi mới gọi workflow Odoo.
9. Odoo trả kết quả; chatbot diễn đạt kết quả hoặc fallback khi lỗi.

### 7.3. Prompt và context

- System instruction phải nêu rõ vai trò chatbot, phạm vi dữ liệu và giới hạn hành động.
- Chỉ gửi dữ liệu tối thiểu cần thiết cho câu hỏi; không gửi secret hoặc dữ liệu cá nhân không cần thiết.
- Gắn lịch sử với session và user; giới hạn số lượt/độ dài context.
- Nếu không có dữ liệu nguồn, chatbot phải nói rõ chưa tìm thấy thay vì tự suy đoán.
- Tool call phải dùng schema rõ ràng; chỉ cho phép tool nằm trong whitelist.

### 7.4. Giới hạn, chi phí và lỗi

- Nhóm phải chọn provider/model dựa trên chất lượng, giá, tốc độ, tool calling và chính sách dữ liệu.
- Đo token, latency, quota và chi phí trên bộ câu hỏi mẫu.
- Thiết lập timeout, retry có giới hạn và thông báo khi provider không khả dụng.
- Không cho AI truy cập PostgreSQL hoặc chạy SQL/code sinh ra.
- Không để AI tự phê duyệt hoặc tự xác nhận giao dịch kho.

## 8. TECHNICAL FEASIBILITY VÀ POC

POC được dùng để kiểm tra các giả định kỹ thuật quan trọng. Tại thời điểm lập hồ sơ, chưa có log hoặc kết quả chạy thực nghiệm được cung cấp; vì vậy các POC dưới đây đang ở trạng thái Planned/Not Verified.

| POC | Câu hỏi / giả thuyết | Thử nghiệm | Bằng chứng cần lưu | Trạng thái |
| --- | --- | --- | --- | --- |
| POC-01 | Addon có cài được trên Odoo Community 19? | Tạo addon skeleton tối thiểu, khai báo manifest và cài trên DB test. | Log cài đặt, ảnh màn hình, commit. | Chưa thực hiện/Chưa xác minh |
| POC-02 | ORM đọc tồn theo quyền user? | Tạo user có quyền khác nhau, truy vấn cùng một sản phẩm/kho. | Kết quả truy vấn và test quyền. | Chưa thực hiện/Chưa xác minh |
| POC-03 | Odoo gọi được AI API? | Gửi prompt test, đo response time và thử API lỗi. | Request/response đã ẩn secret, latency. | Chưa thực hiện/Chưa xác minh |
| POC-04 | Tool call có được server kiểm soát? | Thử tham số hợp lệ, sai schema, thiếu quyền và chưa xác nhận. | Log validation; chứng minh không ghi trái phép. | Chưa thực hiện/Chưa xác minh |
| POC-05 | Workflow kho cập nhật đúng? | Chạy nhập/xuất/điều chuyển trên dữ liệu test. | Chứng từ và tồn trước/sau. | Chưa thực hiện/Chưa xác minh |

Mẫu ghi nhận mỗi POC: Câu hỏi → Giả thuyết → Môi trường/phiên bản → Các bước thử nghiệm → Kết quả quan sát → Bằng chứng → Kết luận → Quyết định tiếp theo.

## 9. SOLUTION ARCHITECTURE

### 9.1. Kiến trúc logic

```text
Người dùng / trình duyệt
    ↓
Odoo Web Client – giao diện WMS và Chatbot
    ↓
Odoo Community 19 Server
    ↓
StockFlow Custom Addon
    ├── Controller: nhận request, kiểm tra session và input
    ├── Chatbot Service: quản lý context, prompt, gọi provider và fallback
    ├── WMS Service/Models: xử lý quy tắc kho
    └── Security: ACL, groups, record rules
    ↓
Odoo ORM
    ↓
PostgreSQL

Chatbot Service ── HTTPS ── AI Provider API
```

AI Provider chỉ đề xuất câu trả lời/tool call; Odoo server xác thực và thực thi.

### 9.2. Trách nhiệm thành phần

| Thành phần | Trách nhiệm |
| --- | --- |
| Odoo Web Client / Views | Hiển thị màn hình kho và giao diện chat. |
| Controller | Nhận request, xác thực phiên, validate dữ liệu đầu vào và trả response. |
| Chatbot Service | Phân loại intent, quản lý context, tạo prompt, gọi AI và xử lý fallback. |
| WMS Business Service | Kiểm tra nghiệp vụ kho và gọi workflow Odoo. |
| Odoo ORM + Security | Truy cập dữ liệu, enforce ACL/record rules và transaction. |
| PostgreSQL | Lưu trữ dữ liệu Odoo. |
| AI Provider | Hiểu ngôn ngữ, tạo câu trả lời hoặc đề xuất tool call; không phải nguồn dữ liệu chuẩn. |

### 9.3. Ranh giới tin cậy

- Odoo/Python server là vùng tin cậy để kiểm tra quyền, nghiệp vụ và ghi dữ liệu.
- AI Provider là dịch vụ ngoài; đầu ra phải được xem là dữ liệu không đáng tin cậy.
- AI không được bypass Odoo permissions hoặc truy cập trực tiếp database.
- Tool call chỉ được thực hiện qua service được whitelist và validate.

## 10. THIẾT KẾ LUỒNG TÍCH HỢP AI

### 10.1. Luồng sequence chi tiết

1. User → Chat UI: gửi message và session identifier.
2. Chat UI → Odoo Controller: chuyển message đến server.
3. Controller → Chatbot Service: kiểm tra user, session và quyền.
4. Chatbot Service → Odoo ORM: lấy dữ liệu cần thiết nếu câu hỏi cần dữ liệu nghiệp vụ.
5. Chatbot Service → AI Provider: gửi prompt, context tối thiểu và tool definitions.
6. AI Provider → Chatbot Service: trả text hoặc tool call.
7. Chatbot Service: parse, kiểm tra schema, tên tool, tham số và quyền.
8. Nếu là thao tác ghi: UI hiển thị nội dung để user xác nhận hoặc hủy.
9. Nếu user xác nhận: server kiểm tra lại quyền, trạng thái và business rules; thực hiện bằng workflow Odoo.
10. Odoo trả kết quả; chatbot tạo câu trả lời cuối.
11. Nếu timeout/invalid output/API failure: trả thông báo phù hợp, không thực hiện thao tác ngoài ý muốn.

### 10.2. Bảo vệ dữ liệu

- API key lưu trong biến môi trường hoặc secret manager; chỉ có .env.example trong Git.
- Không ghi API key, token hoặc dữ liệu nhạy cảm vào log.
- Chỉ gửi dữ liệu tối thiểu đến provider.
- Giới hạn lịch sử hội thoại và quyền truy cập lịch sử.
- Không sử dụng output AI để bỏ qua quyền, trạng thái hay xác nhận.

## 11. KẾ HOẠCH PHÁT TRIỂN VÀ BACKLOG SESSIONS 5–19

Kế hoạch dưới đây ánh xạ vào 15 buổi phát triển theo D3. Mỗi task cần được đưa lên board với owner, priority, dependency, target session, acceptance criteria và Definition of Done. Tên người phụ trách sẽ do nhóm điền sau khi thống nhất.

| Buổi | Milestone | Đầu ra kiểm chứng |
| --- | --- | --- |
| 5 | Khởi tạo môi trường Odoo 19, PostgreSQL, Git và addon skeleton. | Môi trường chạy; addon cài được; README setup sơ bộ. |
| 6 | Xác minh model, field, workflow, security và hoàn thành POC quan trọng. | Bảng mapping có nguồn; POC evidence. |
| 7 | Danh mục sản phẩm, kho và vị trí. | Tạo/xem dữ liệu theo quyền; test cơ bản. |
| 8 | Quy trình nhập kho. | Phiếu nhập và đối chiếu kết quả. |
| 9 | Quy trình xuất kho. | Phiếu xuất, kiểm tra tồn và trạng thái. |
| 10 | Điều chuyển và kiểm kê. | Workflow, kiểm soát chênh lệch và audit. |
| 11 | Tra cứu tồn và báo cáo cơ bản. | Bộ lọc và số liệu đối chiếu. |
| 12 | Chatbot UI và session/context. | Gửi/nhận hội thoại trong Odoo. |
| 13 | Tích hợp AI API, prompt và fallback. | Gọi API thật; test lỗi provider. |
| 14 | Tool calling và tra cứu dữ liệu qua ORM. | Chatbot trả lời dựa trên dữ liệu và quyền. |
| 15 | Kiểm soát thao tác ghi và xác nhận người dùng. | Test hủy/không xác nhận không phát sinh ghi. |
| 16 | Tích hợp end-to-end và rà soát bảo mật. | Test các vai trò và luồng chính. |
| 17 | Regression, sửa lỗi và tối ưu. | Test report; danh sách lỗi đã xử lý. |
| 18 | UAT, tài liệu setup và rehearsal demo. | Biên bản UAT; hướng dẫn; kịch bản demo. |
| 19 | Demo, báo cáo và bàn giao. | Release candidate, báo cáo, mã nguồn và tài liệu. |

### 11.1. Definition of Ready (DoR)

- Task có mã và mô tả rõ ràng.
- Có tiêu chí chấp nhận có thể kiểm thử.
- Đã xác định tác nhân, dữ liệu vào/ra và phụ thuộc.
- Phạm vi được thống nhất với người phụ trách nghiệp vụ.
- Không còn câu hỏi trọng yếu chưa có người chịu trách nhiệm.

### 11.2. Definition of Done (DoD)

- Code được review và merge theo quy trình Git nhóm.
- Test liên quan đã chạy và kết quả được ghi nhận.
- Không còn lỗi nghiêm trọng chưa được xử lý hoặc chấp nhận có lý do.
- README/architecture/requirements được cập nhật khi có thay đổi.
- Task có bằng chứng và liên kết tới yêu cầu liên quan.

## 12. ENGINEERING CONTEXT: GIT, README, AGENTS.MD

### 12.1. Cấu trúc repository đề xuất

```text
stockflow/
├── README.md
├── AGENTS.md
├── .gitignore
├── .env.example
├── docs/
│   ├── requirements/   # Product Brief, SRS
│   ├── business/       # Business Analysis, Workflow
│   ├── research/       # Odoo, AI, POC
│   ├── design/         # Architecture, AI Integration
│   ├── planning/       # Backlog, Project Plan, Owners
│   └── testing/        # Test Strategy
└── odoo_addons/
    └── stockflow/      # Custom Odoo module
```

### 12.2. README.md phải có

- Giới thiệu dự án và mục tiêu.
- Công nghệ, phiên bản và cấu trúc thư mục.
- Prerequisites và hướng dẫn chuẩn bị môi trường.
- Cách cấu hình, cài module, chạy hệ thống và chạy test.
- Liên kết tài liệu chính và danh sách owner của từng tài liệu.
- Quy tắc bảo vệ secret và lưu ý môi trường.

### 12.3. AGENTS.md – quy tắc cho AI coding agent

- Đọc SRS, Business Analysis và Architecture trước khi sửa code.
- Không sửa Odoo core; phát triển trong custom addon.
- Tuân thủ Python/Odoo conventions; dùng ORM cho nghiệp vụ.
- Không tự cập nhật tồn ngoài workflow chuẩn.
- Kiểm tra ACL/record rules ở server-side.
- Không hardcode API key; không commit .env.
- Xem output AI là untrusted; validate mọi tool call.
- Không tự mở rộng phạm vi hoặc sửa file không liên quan.
- Không tuyên bố test pass nếu chưa thực sự chạy.
- Giải thích file thay đổi, test, rủi ro và tài liệu cần cập nhật.

### 12.4. Quy trình Git nhóm

- Dùng shared repository và phân quyền thành viên.
- Không làm việc trực tiếp trên protected main branch.
- Mỗi task làm trên branch theo quy ước nhóm.
- Commit nhỏ, mô tả rõ task và nội dung thay đổi.
- Pull Request cần review trước khi merge.
- Không commit file secret, database dump hoặc dữ liệu khách hàng thật.

## 13. CHIẾN LƯỢC KIỂM THỬ

| Loại kiểm thử | Nội dung | Bằng chứng |
| --- | --- | --- |
| Unit Test | Validation, service logic, quy tắc nghiệp vụ. | Kết quả test tự động. |
| Odoo Workflow | Nhập, xuất, điều chuyển, kiểm kê. | Chứng từ và tồn trước/sau. |
| Integration Test | Chatbot – AI API – Odoo ORM. | Log đã ẩn secret và kết quả. |
| Security Test | ACL, record rules, quyền chatbot. | Kết quả với user đủ/thiếu quyền. |
| AI Quality Test | Đúng dữ liệu, bám context, không bịa. | Bộ câu hỏi chuẩn và expected answer. |
| Failure Test | Timeout, invalid output, quota, API down. | Fallback và chứng minh không ghi sai. |
| Concurrency Test | Hai user cùng xử lý một chứng từ/tồn. | Kết quả transaction và kiểm tra xung đột. |
| E2E/UAT | Luồng nghiệp vụ đầy đủ từ đầu đến cuối. | Checklist và xác nhận người đánh giá. |

### 13.1. Mẫu test case

| Trường | Nội dung cần ghi |
| --- | --- |
| Test Case ID | Mã duy nhất, ví dụ TC-REC-001. |
| Requirement ID | Yêu cầu được kiểm tra. |
| Precondition | Dữ liệu và quyền cần có trước khi test. |
| Input | Dữ liệu đầu vào. |
| Steps | Các bước thực hiện. |
| Expected Result | Kết quả mong đợi. |
| Actual Result | Kết quả thực tế. |
| Status | Pass / Fail / Blocked / Not Run. |
| Evidence | Ảnh, log hoặc đường dẫn bằng chứng. |

## 14. PHÂN CÔNG TRÁCH NHIỆM TẬP THỂ

D2 đề xuất các nhóm trách nhiệm để nhóm nhỏ phối hợp. Đây là phân công gợi ý, không phải ranh giới độc quyền; mỗi thành viên vẫn có thể cùng phát triển và review. Do chưa có danh sách thành viên, bảng dưới đây để trạng thái chưa phân công thay vì tự điền tên.

| Nhóm trách nhiệm | Công việc chính | Người phụ trách |
| --- | --- | --- |
| Team Leader & Delivery | Điều phối, ưu tiên, tiến độ, blocker, liên hệ mentor. | Chưa phân công |
| Business & Product | Nghiên cứu nghiệp vụ, actor, scope, SRS, acceptance criteria. | Chưa phân công |
| Architecture | Kiến trúc, module boundaries, data flow, quyết định kỹ thuật. | Chưa phân công |
| Quality & Verification | Test strategy, review, test evidence, issue tracking. | Chưa phân công |
| Odoo Module, Deployment & Release | Addon installability, setup, packaging, upgrade, release. | Chưa phân công |

### 14.1. Nguyên tắc ownership

- Mỗi tài liệu lõi phải có một owner chịu trách nhiệm cập nhật.
- README.md phải liệt kê owner tài liệu và cách liên hệ.
- Đóng góp của từng thành viên phải thể hiện qua Git commit history.
- Thành viên không chỉ biết phần mình làm; cần hiểu tổng thể workflow, kiến trúc và giới hạn AI.
- Trước khi nộp, cả nhóm đọc và review chéo tài liệu.

## 15. RỦI RO, CÂU HỎI MỞ VÀ READINESS GATE

### 15.1. Rủi ro chính

| Rủi ro | Ảnh hưởng | Biện pháp |
| --- | --- | --- |
| Model/field Odoo chưa xác minh | Sai thiết kế, lỗi khi code. | Kiểm tra đúng Odoo 19, lưu source/test evidence. |
| Quy trình thực tế chưa được AntKing xác nhận | Scope không đúng nhu cầu. | Gửi câu hỏi nghiệp vụ và chốt workflow. |
| AI trả lời sai hoặc thiếu căn cứ | Người dùng hiểu sai dữ liệu kho. | Trả lời dựa trên ORM; không có dữ liệu thì nói rõ. |
| API key lộ hoặc vượt chi phí | Rủi ro bảo mật và chi phí. | Secret/env, quota, usage monitoring. |
| AI API lỗi/timeout | Chatbot gián đoạn. | Timeout, fallback và không ảnh hưởng giao dịch kho. |
| Cập nhật đồng thời | Sai lệch trạng thái/tồn. | Transaction, kiểm tra lại trạng thái và workflow chuẩn. |
| Scope quá rộng | Không hoàn thành trong 15 buổi. | Giữ MVP, ưu tiên mandatory, hoãn chức năng phụ. |

### 15.2. Câu hỏi cần mentor/AntKing xác nhận

1. Topic StockFlow và phạm vi quản lý kho đã được mentor phê duyệt chính thức chưa?
2. Quy trình thực tế: ai tạo, ai kiểm tra, ai duyệt và ai xác nhận phiếu nhập/xuất?
3. Nhóm quản lý một hay nhiều kho; có cần cấu trúc kệ/bin/location chi tiết không?
4. Có yêu cầu lot/serial, hạn sử dụng hoặc barcode trong MVP không?
5. CRM/Sales là module Odoo hay hệ thống ngoài? Có dữ liệu mẫu/API không?
6. Chatbot chỉ tra cứu hay được phép đề xuất/tạo chứng từ? Những tool nào được phép?
7. Chọn OpenAI hay Claude? Ai cung cấp key và giới hạn ngân sách?
8. Quy định lưu lịch sử hội thoại và dữ liệu nào được phép gửi cho AI provider?
9. Phiên bản Python/PostgreSQL cụ thể và môi trường Odoo 19 dùng để demo?
10. Tiêu chí nghiệm thu cuối khóa và kịch bản demo bắt buộc?

### 15.3. Pre-Development Readiness Gate

| Khu vực | Điều kiện cần đạt | Đánh giá hiện tại |
| --- | --- | --- |
| Product | Topic được duyệt; hiểu yêu cầu chính thức. | Cần xác nhận với mentor |
| Business | Hiểu user, vấn đề và workflow. | Có workflow đề xuất; cần AntKing xác nhận |
| Requirements | SRS, use case và acceptance criteria rõ. | Có SRS dự thảo; cần review đồng bộ |
| Odoo | Module, model, data, permission có nguồn/bằng chứng. | Chưa xác minh thực nghiệm đầy đủ |
| AI | Vai trò chatbot, API approach và giới hạn rõ. | Có phương án; provider/model chưa chốt |
| Design | Architecture, data flow và integration documented. | Đã có thiết kế đề xuất |
| Scope | MVP và out-of-scope thống nhất. | Đề xuất; cần nhóm/mentor duyệt |
| Engineering | Git, AGENTS.md, README và môi trường sẵn sàng. | Cần xác nhận repo và setup thật |
| Planning & Test | Backlog, owners, milestones và verification defined. | Có kế hoạch; chưa phân công tên |

Quyết định cuối cùng thuộc Mentor: Ready / Ready with conditions / Not ready. Việc có đủ tài liệu không đồng nghĩa tự động được bắt đầu phát triển.

## 16. KẾ HOẠCH NỘP VÀ NGUỒN THAM CHIẾU

### 16.1. Kế hoạch nộp

1. Nhóm review toàn bộ tài liệu và xác nhận nội dung thống nhất.
2. Điền tên nhóm, nhóm trưởng, thành viên và owner tài liệu.
3. Xác minh thông tin Odoo, Python, PostgreSQL và AI provider; đánh dấu rõ nội dung chưa kiểm chứng.
4. Commit và push tài liệu lõi lên shared Git repository.
5. Đăng lên Zalo lớp: link repository, danh sách tài liệu đã nộp và các câu hỏi còn mở.
6. Chờ mentor review readiness gate; sửa theo feedback trước khi bắt đầu phát triển.

Theo slide D3, hạn nộp là trước cuối tuần, Chủ nhật 13/12/2026. Development dự kiến bắt đầu từ Session 5 sau khi mentor xác nhận nhóm sẵn sàng.

### 16.2. Nguồn tham chiếu

- PowerPoint D1 – Chuyên đề Python, ITC × AntKing: định hướng học phần, chuẩn bị Python/Odoo/AI API và mục tiêu sản phẩm.
- PowerPoint D2 – Team Formation & Project Discovery: tổ chức nhóm, khám phá nghiệp vụ Odoo, lựa chọn topic, workspace, AGENTS.md và timeline.
- PowerPoint D3 – Pre-Development Documentation Guide: yêu cầu hồ sơ tiền phát triển, SRS, Odoo/AI research, POC, architecture, MVP, backlog, README, test strategy và readiness gate.
- SRS_StockFlow_Quan_Ly_Kho_Logistics.docx: nguồn tham khảo yêu cầu nghiệp vụ và use case của đề tài StockFlow.
- Odoo documentation/source code đúng phiên bản 19: nhóm cần bổ sung liên kết và bằng chứng đã kiểm tra trước khi chốt model/field/method.

### 16.3. Tuyên bố trách nhiệm của nhóm

Nhóm chịu trách nhiệm đọc, hiểu, kiểm chứng và cập nhật toàn bộ nội dung trước khi nộp. AI chỉ hỗ trợ tổng hợp và soạn thảo; không thay thế việc xác minh nghiệp vụ, kỹ thuật hoặc quyết định của mentor. Mọi kết quả POC, test và khả năng tương thích chỉ được ghi nhận là đã đạt khi có bằng chứng thực tế.
