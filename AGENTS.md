# AGENTS.md — Quy tắc Dự án SGS cho AI Coding Agents & Thành viên Nhóm

File này quy định tiêu chuẩn kỹ thuật, ranh giới kiến trúc và quy tắc bảo mật bắt buộc cho dự án **SGS** (Chuyên đề Python ITC × AntKing 2026).

> **BẮT BUỘC với cả dev và AI:** PR thêm tính năng hoặc đổi hành vi phải có issue `[QA Test]`
> và ghi số issue đó trong PR **trước khi merge** (mục 5.3).
> Chỉ cần **tạo** issue, không chờ tester test xong. Tester test sau khi merge vào `staging`.
> AI phải tự nhắc và soạn issue này, không chờ dev yêu cầu.

---

## 1. Ngữ cảnh & Tech Stack Bắt buộc
* **Dự án:** **SGS** — Hệ thống Quản lý Chuỗi cung ứng (SCM) và Kho vận Thông minh trên nền tảng **Odoo 19 Community** tích hợp **AI Chatbot** (mô hình Tổng kho Phân phối cho Siêu thị, Chuỗi bán lẻ & Kênh TMĐT).
* **Stack:** Python 3.x · Odoo 19 Community (custom addon `odoo_addons/sgs`, không phụ thuộc module Enterprise như `stock_barcode`) · PostgreSQL · OWL / XML / QWeb · Google Gemini API (chính, Free Tier) & xAI Grok API (dự phòng).
* **Tài liệu phải đọc.** Không đọc tràn lan cả thư mục `docs/`.

| Khi nào | File cần đọc |
|---|---|
| Mọi công việc | `AGENTS.md`, task Jira được giao, `docs/sgs-team.md` |
| Làm hoặc sửa tính năng | `docs/srs.md` (đúng mã `FR-*`), `docs/sgs-integration.md` |
| Sửa model, service, quyền, tool AI | `docs/architecture.md` mục 17, 19, 20 |
| Quy tắc nghiệp vụ kho | `docs/business_analysis.md` mục 3 |
| Dùng model/field Odoo mới | `docs/odoo_research.md`, `docs/feasibility_poc.md` |
| Sửa Gemini, Grok, prompt | `docs/ai_research.md` |
| Viết hoặc chạy test | `docs/tester.md` mục 11, 12, 13 |
| Cài đặt, nâng cấp | `README.md` mục 5, `docs/sgs-team.md` |
| Phạm vi, tiến độ | `docs/project_brief.md`, `docs/project_plan_backlog.md` |

* Không tra mã Jira từ `docs/jira_backlog_sgs.csv` vì mã trong file lệch với Jira.
* Tài liệu khác với code: ghi rõ điểm lệch trong issue, không tự đoán bên nào đúng.

---

## 2. Ranh giới Kỹ thuật & An toàn Bắt buộc (Đồng bộ `architecture.md`)
1. **Không sửa mã nguồn lõi Odoo:** Mọi tùy biến nằm trong `odoo_addons/sgs/` dưới dạng custom addon độc lập. Không tạo thư mục/file rỗng khi chưa triển khai.
2. **Ràng buộc dữ liệu Odoo 19 đã kiểm chứng (Mục 19 `architecture.md`):**
   * Hàng hóa theo dõi tồn trong Odoo 19 dùng `type = 'consu'` + `is_storable = True` (không dùng `type = 'product'` của phiên bản cũ).
   * **Không** gọi `stock.quant._get_available_quantity()` trực tiếp cho AI vì hàm này dùng `self.sudo()`. Tổng hợp tồn kho phải chạy ORM trong ngữ cảnh `env.user`.
   * **Không** ghi trực tiếp vào `stock.quant` hoặc giá vốn. Mọi thay đổi tồn kho đi qua quy trình chuẩn (`stock.picking`, `stock.move`, `button_validate()`).
   * Khi tạo phiếu nháp từ `stock.picking.create()`, không truyền `quantity` thực hiện, `move_line_ids` hoặc `additional=True`, và **phải kiểm tra lại `state == 'draft'`** trước khi commit transaction (tránh `_autoconfirm_picking()`).
3. **Ranh giới Trusted vs Untrusted với AI:**
   * LLM (Gemini / Grok) và nội dung prompt là **untrusted**. Cấm sinh SQL/Python/ORM tùy ý.
   * Chatbot chỉ gọi các Tool được đăng ký trước (`find_products`, `get_stock_summary`, `prepare_transfer_draft` ở MVP và các tool mở rộng đã duyệt ở Phase 2).
   * Mọi công cụ chạy bằng `request.env.user` và kiểm tra quyền sở hữu/kho phía server; không dùng `sudo()` lách quyền.
   * Thao tác ghi qua Chatbot **chỉ tạo phiếu ở trạng thái Nháp (`Draft`/`RFQ`)** sau khi người dùng bấm nút **Xác nhận** trên đề xuất còn hiệu lực (và chống double-submit).
4. **Không bịa model/field chưa kiểm chứng:** Các model thuộc Phase 2 (`stock_account` FIFO/AVCO, `stock.warehouse.orderpoint`, `stock.move.line` Barcode) phải được kiểm chứng trên source Odoo 19 ở `docs/odoo_research.md` trước khi viết code.
5. **Nghiệp vụ:** Tuân theo `BR-01` đến `BR-06` trong `docs/business_analysis.md` mục 3.
   Yêu cầu trái quy tắc thì dừng và hỏi nhóm.

### 2.1. Quy định backend
* Phiên bản: Odoo 19 Community, Python 3.12 (có sẵn trong image), PostgreSQL 16.
* Controller chỉ nhận yêu cầu rồi gọi `services/`. Nghiệp vụ không viết trong controller.
* API dùng `type="jsonrpc"`, `auth="user"`, `POST`. Từ chối tham số lạ.
* Phản hồi đủ `status`, `data`, `error_code`, `message`, `correlation_id`.
  Lỗi phải ghi log kèm đúng `correlation_id` đã trả về.
* Không dùng `sudo()`. Ngoại lệ hiện có: kiểm tra trùng mã vạch trong `product_product.py`.
  Thêm ngoại lệ mới phải nêu lý do trong PR.
* Model mới phải có quyền trong `ir.model.access.csv` và record rule nếu dữ liệu theo người dùng hoặc kho.

### 2.2. Quy định giao diện
* Dùng OWL, QWeb và SCSS của Odoo. Không thêm React, Tailwind, Bootstrap khác hoặc thư viện icon mới.
* Tìm thành phần có sẵn trước khi viết mới: `WarehousePicker`, `ProductSearch`, `ViewState`
  trong `static/src/components/`.
* Gọi máy chủ qua `sgs.call(key, payload)`, không gọi RPC trực tiếp từ màn hình.
* Class của SGS nằm trong `.sgs-workspace`, `.sgs-dashboard`, `.sgs-chat` hoặc `.sgs-rail`.
  Màu chung của Odoo và trang đăng nhập chỉ sửa trong `static/src/shell/`, không ghi đè ở nơi khác.
* Màu dùng biến có sẵn, không tự thêm màu gần giống:

| Mục đích | Màu |
|---|---|
| Chính, nút chính | `#087770`, khi rê chuột `#075e59` |
| Chữ chính, chữ phụ | `#1d3045`, `#596b80` |
| Nền trang, đường kẻ | `#f3f6fa`, `#e2e7ee` |
| Thanh bên | `#10283c` |
| Lỗi, viền focus | `#9e372e`, `#3384b9` |

* Chữ theo font của Odoo, cỡ gốc 14px. Nút và ô nhập cao tối thiểu 40px. Icon dùng Font Awesome có sẵn.
* Kiểm tra ở các mốc 1190px, 960px và 720px.
* Có đủ trạng thái đang tải, trống và lỗi. Dùng được bằng bàn phím, nút chỉ có icon phải có `aria-label`.
* Chữ hiển thị bằng tiếng Việt. Không hiện mã lỗi hoặc traceback cho người dùng.
* PR đổi giao diện phải kèm ảnh trước và sau.

---

## 3. Bảo mật & Quản lý Bí mật
* Tuyệt đối **không** commit `GEMINI_API_KEY`, `GROK_API_KEY`, mật khẩu PostgreSQL, `ODOO_ADMIN_PASSWD` hay session token vào code, tài liệu hoặc Git.
* Đọc secrets từ `.env` (chỉ đẩy `.env.example` lên Git); không ghi API Key hoặc dữ liệu nhạy cảm vào log hay trả traceback ra giao diện/LLM.

---

## 4. Cấu hình môi trường phải giữ nguyên

Không tự nâng cấp, đổi hoặc xóa:
* Image `odoo:19.0`, `postgres:16`.
* `docker-compose.yml`, `docker-compose.team.yml`: cổng, volume, entrypoint, healthcheck.
* Tên biến và giá trị mặc định trong `.env.example`, gồm `SGS_AI_MODE`.
* `depends` và `version` trong `odoo_addons/sgs/__manifest__.py`.
* `.github/workflows/`, `scripts/ci/` và quy tắc bảo vệ nhánh.

Nếu thật sự cần đổi:
1. Tạo issue `[Config] ...` ghi: giá trị hiện tại, giá trị mới, lý do, ảnh hưởng tới
   máy thành viên, CI và dữ liệu, cách nâng cấp, cách quay lại.
2. Báo cả nhóm và chờ thống nhất ngay trong issue.
3. Sau đó mới tạo nhánh và PR. Không gộp vào PR tính năng.

AI gặp lỗi môi trường phải báo nguyên nhân, không tự đổi cấu hình để chạy được.

## 5. Quy trình công việc

Task Jira → Dev tạo issue → Nhánh → PR (`Closes #số`) → Tạo issue QA test, ghi số vào PR
→ `sgs-ci` đạt → Merge ngay vào `staging` → Tester test trên `staging`
→ Đạt hết: kéo Jira sang Done, báo Quang · Có lỗi: dev sửa, tester test lại

### 5.1. Dev nhận task Jira và tạo issue
Lúc mới nhận task thì chưa có issue. Dev bắt buộc tạo issue trước khi code:
1. Đọc task Jira: mục tiêu, tiêu chí hoàn thành, phần phụ thuộc.
2. Đọc tài liệu ở mục 1 và code hiện tại. Chưa rõ thì hỏi người giao task.
3. Tìm trong GitHub Issues để tránh tạo trùng.
4. Tạo issue `[SGS-<số>] <việc cần làm>`. Task lớn thì tách nhiều issue,
   mỗi issue làm và kiểm tra được riêng.

Issue phải có:
* Link task Jira, mã `FR-*`, `TC-SGS-*` liên quan.
* Vấn đề hoặc mục tiêu, phạm vi làm và không làm.
* Tiêu chí nghiệm thu dạng `- [ ]`, mỗi dòng kiểm tra được.
* Assignee là người làm. Với lỗi: thêm các bước tái hiện.

Lỗi do tester báo đã có sub-issue thì dùng luôn sub-issue đó, không tạo thêm.

### 5.2. Dev tạo nhánh và PR
* Tách nhánh từ `origin/staging`, đặt tên `issue-<số>-<tên-ngắn>`. Không sửa trên nhánh chung.
* PR vào `staging`, ghi `Closes #<số>`, thay đổi chính, cách thử và kết quả kiểm tra.
* Merge vào `staging` ngay khi `sgs-ci` đạt **và** PR có dòng `QA test:` hợp lệ theo mục 5.3.
  Không chờ kết quả QA test. Việc đưa lên `main` theo mục 5.7.
* Không ghi đè tài liệu của vai trò khác khi chưa thống nhất. Giữ nhất quán mã
  `MVP-*`, `FR-*`, `TC-SGS-*` giữa `srs.md`, `architecture.md`, `tester.md`.

### 5.3. Dev tạo issue QA test trước khi merge, tester test sau khi merge (bắt buộc)
* Áp dụng cho mọi PR thêm tính năng, sửa lỗi hoặc đổi hành vi, giao diện, quyền, dữ liệu.
* Được gom nhiều tính năng vào một issue QA test đang mở. Mỗi PR phải có mục kiểm tra riêng trong đó.
* Trong PR ghi đúng một dòng:
  - `QA test: #<số>`. Không dùng `Closes` với issue này, vì GitHub sẽ tự đóng nó khi merge.
  - `QA test: không cần - <lý do>`, chỉ khi PR chỉ đổi tài liệu, test hoặc CI.
* Điều kiện merge vào `staging` là **đã có** issue QA test, không chờ test xong.
* Merge xong, dev ghi vào issue QA test: commit `staging` và nơi test (máy local đã cập nhật,
  hoặc trang staging sau khi deploy), rồi báo tester.
* Sửa lỗi từ sub-issue của tester thì dùng lại issue QA test cũ.
* **Chỉ kéo task Jira sang Done khi QA test đạt hết:** mọi mục của task đó đã `[x]` và mọi
  sub-issue lỗi liên quan đã đóng. Đây là yêu cầu tối thiểu. Chưa đạt thì để In Review.

Tiêu đề phải đúng mẫu để tìm kiếm được:
* Một task: `[QA Test] [SGS-<số>] <tên tính năng>`.
* Gom nhiều task: `[QA Test] [SGS-<số>] [SGS-<số>] <tên đợt>`. Thêm task thì cập nhật tiêu đề.
* Không có task Jira: `[QA Test] [NO-JIRA] <tên thay đổi>`.

Assignee: tester. Nội dung bắt buộc:
* Link issue, link PR. Commit trên `staging` được bổ sung sau khi merge.
* Tính năng dùng để làm gì, ai dùng, thay đổi gì so với trước.
* Cách mở: màn hình, tài khoản và quyền, kho, dữ liệu mẫu.
* Danh sách mục kiểm tra. Mỗi mục có điều kiện ban đầu, từng bước và kết quả
  mong đợi. Có mã `TC-SGS-*` liên quan thì ghi kèm.
* Đủ các nhóm: chạy đúng, nhập sai, sai quyền, trường hợp biên, chức năng cũ
  bị ảnh hưởng. Nhóm nào không áp dụng thì ghi lý do.

Mẫu một mục kiểm tra:
- [ ] **QA-01 · Tra tồn đúng kho**
  - Điều kiện: đăng nhập `sgs_demo_staff_a`, dữ liệu mẫu mới.
  - Bước: 1. Mở SGS → Tổng quan. 2. Chọn WHA. 3. Tìm `SKU-STD-01`.
  - Mong đợi: thực tế 20, đã giữ 5, chưa giữ 15.
  - Thực tế / bằng chứng: (tester điền)

### 5.4. Tester thực hiện QA test
* Tự chạy lại từng mục trên đúng commit, kể cả mục không có lỗi. Không đánh giá
  bằng cách đọc code hoặc tin lời dev.
* Mỗi mục ghi kết quả thực tế và bằng chứng: ảnh, video, log hoặc mã phiếu.
* Chỉ đánh dấu `[x]` khi mục đó Pass. Mục `Fail` hoặc `Blocked` để trống và ghi lý do.
* Thiếu thông tin để kiểm tra: hỏi dev trong issue, không tự đoán.

### 5.5. Khi tester phát hiện lỗi
Trong issue QA test, chọn **Create sub-issue**. Mỗi lỗi một sub-issue, assignee là
người làm tính năng. Nội dung bắt buộc:
* Tiêu đề: `[Bug] <màn hình> - <hành vi sai> khi <điều kiện>`.
* Mức độ: Critical, High, Medium hoặc Low.
* Môi trường: commit, trình duyệt, tài khoản, kho, chế độ AI.
* Điều kiện ban đầu và các bước tái hiện đánh số.
* Kết quả mong đợi, kết quả thực tế và số lần gặp, ví dụ 3/3.
* Bằng chứng và `correlation_id` nếu có.

Không nhận báo cáo kiểu "không chạy được" mà thiếu bước tái hiện. Lỗi chỉ gặp
thỉnh thoảng phải ghi rõ tỷ lệ và điều kiện từng lần.

### 5.6. Sửa lỗi và test lại
1. Dev tái hiện lỗi trước khi sửa. Không tái hiện được thì hỏi lại trong sub-issue.
2. Dev sửa trên nhánh mới, PR ghi `Closes #<số sub-issue>`.
3. Tester chạy lại mục bị lỗi và mục liên quan trên commit mới, ngay trong issue QA test cũ.
4. Còn lỗi thì mở lại sub-issue. Đạt thì đánh dấu `[x]`.
5. Chỉ đóng issue QA test khi mọi mục đã `[x]` và mọi sub-issue đã đóng.

### 5.7. Đưa `staging` lên `main`
`main` là bản ổn định. Thành viên và AI không tự mở PR, không tự merge và không đẩy thẳng lên `main`.

Khi QA test đã đạt, báo Quang (`domanhquang2006-ops`) kèm link issue QA test và commit `staging`.
Quang kiểm tra lại, quyết định và thực hiện việc đưa lên `main`. Lỗi khẩn cấp cũng báo Quang trước.

## 6. Kiểm tra trước khi mở PR
* Chạy từ thư mục gốc: `python scripts/ci/validate.py`.
* Đổi Python, XML, JS hoặc quyền: chạy test liên quan, thêm test cho hành vi mới.
* Bộ đầy đủ: `bash scripts/ci/test_odoo.sh <thư mục bản nền>` (cần Docker, Node, Chrome).
* Ghi kết quả thật vào PR. Phần chưa chạy phải ghi "Chưa kiểm tra" kèm lý do.

## 7. Hướng dẫn dùng AI
Người dùng AI chịu trách nhiệm về kết quả. Khi giao việc cần đưa: nội dung task Jira
nếu chưa có issue, hoặc số issue nếu đã tạo, kèm mục tiêu và phạm vi.

AI phải:
1. Chưa có issue: đọc nội dung Jira, tài liệu và code rồi soạn issue theo mục 5.1.
   Dev kiểm tra và tạo issue xong mới bắt đầu code. Đã có issue: đọc issue,
   tài liệu và code mới nhất trước khi đề xuất hoặc sửa.
2. Chỉ làm trong phạm vi issue. Phát hiện vấn đề khác thì đề xuất issue mới.
3. Chạy kiểm tra và báo kết quả thật. Phân biệt "đã xác minh" với "giả thuyết".
4. Không ghi Pass cho mục chưa có người hoặc công cụ chạy thật.
5. Không đưa khóa, mật khẩu, dữ liệu riêng vào prompt, issue, PR. Repo là công khai.
6. Trước khi mở hoặc merge PR: kiểm tra dòng `QA test:`. Nếu thiếu, soạn issue QA test theo
   mục 5.3, đưa dev duyệt rồi mới tiếp tục. Không merge và không báo "xong" khi còn thiếu.
7. Báo cáo cuối phải ghi số issue QA test, hoặc lý do không cần.

Câu lệnh mẫu:
* Tạo issue: "Đọc AGENTS.md. Đây là task Jira SGS-<số>: <dán nội dung>.
  Đọc code liên quan và soạn issue đúng mục 5.1, chưa sửa code."
* Bắt đầu code: "Đọc AGENTS.md và issue #<số> vừa tạo. Làm đúng phạm vi issue,
  chạy kiểm tra ở mục 6 rồi báo kết quả."
* Tạo issue QA test: "Đọc issue #<số> và PR #<số>. Soạn issue QA test đúng mục 5.3."
* Tester: "Đọc issue QA test #<số>. Hướng dẫn chạy từng mục. Nếu có lỗi, soạn
  sub-issue đúng mục 5.5 từ kết quả đã ghi nhận."
