# Kế hoạch Thực thi — `SGS-22`: Thực thi trọn bộ 12 ca kiểm thử MVP (`TC-SGS-001..012`) & `POC-02` Concurrency Test

| Trường thông tin | Chi tiết |
| :--- | :--- |
| **Mã Jira** | `SGS-22` (`EPIC-QA` / `SGS-11`) |
| **Sprint / Định mức** | SGS Sprint 1 (Tuần 1–2, S7–S8) · `3 SP` (~`9 giờ`) |
| **Người phụ trách (Owner)** | Quỳnh Vương Thanh Nhã (`tnha4209@gmail.com`) |
| **Ngày lập kế hoạch** | `2026-12-22` *(chạy lại xác minh: `2026-12-23`)* |
| **Nhánh nền đối chiếu** | `staging` (`be849f0` — trước đó `02de79b`) |
| **Phụ thuộc** | `SGS-17` (khung test & fixture QA), `SGS-21` (tích hợp E2E), `SGS-16/18/19/20` |
| **Chặn (Blocks)** | `SGS-23` (mở khóa Phase 2 sau Exit Gate `M1`) |
| **Trạng thái** | `In Progress` *(Xác minh lại `2026-12-23` trên `staging @ be849f0`: CI PASS, Python **`85/85`**, `POC-02` **`3/3`**, HTTP E2E demo **`ALL PASS`**, `POC-03` mock **`10/10`** / live Gemini **`4/10`** (`C1`: `6.3s`, `C2`: `0.7s`, `C4`: `2.0s`), quét secret **`0` leak**; còn chờ chạy lại HOOT `@sgs` trên Chrome, sửa `GEMINI_MODEL=gemini-3.5-flash-lite` trong `.env` & gỡ chặn Grok `403`)* |

> **Tài liệu chuẩn đối chiếu:** [srs.md](../srs.md) · [tester.md](../tester.md) (mục 12.1 & 14) · [feasibility_poc.md](../feasibility_poc.md) (`POC-02`, `POC-03`) · [sgs-team.md](../sgs-team.md) · [test_odoo.sh](../../scripts/ci/test_odoo.sh)

---

## 1. Các chức năng chính của bài `SGS-22`

`SGS-22` là task **cổng kiểm soát chất lượng cuối Sprint 1 (`Exit Gate M1 — MVP Lõi`)**, không viết tính năng nghiệp vụ mới mà tập trung kiểm chứng độc lập **5 nhóm chức năng chính**:

1. **Kiểm thử cài đặt & nền tảng (`TC-SGS-001`, `TC-SGS-022`, `TC-SGS-023`):**
   - Cài mới (`-i sgs --with-demo`) và nâng cấp (`-u sgs`) sạch trên Odoo 19 Community + PostgreSQL 16, không lỗi Python/JS, chặn lưu trùng Barcode active, tách bạch tồn 2 kho `WH-A` / `WH-B`.
2. **Kiểm thử đọc tồn kho & hỏi làm rõ bằng AI (`TC-SGS-002`, `TC-SGS-003`, `TC-SGS-013..016`, `TC-SGS-021`):**
   - Hỏi tiếng Việt qua Chat UI OWL → đối chiếu đúng công thức `unreserved = on_hand - reserved` (`20/5/15`, loại hàng ngoài cây `lot_stock_id` và hàng ký gửi), phân biệt `0/0/0` với mã không tồn tại, giữ nguyên tồn âm `-2/0/-2`, và AI **hỏi lại** khi trùng từ khóa `SKU-DUP-01/02`.
3. **Kiểm thử vòng đời đề xuất điều chuyển nháp — Human-in-the-loop (`TC-SGS-004`, `TC-SGS-005`, `TC-SGS-010`, `TC-SGS-011`):**
   - Tạo `sgs.transfer.proposal` (chưa sinh phiếu `stock.picking`) → bấm **Xác nhận** tạo đúng 1 phiếu **`draft`** (không đổi `on_hand`/`reserved`) → bấm **Hủy** không tạo phiếu → kiểm tra hết hạn **10 phút** và đổi tham số tạo đề xuất mới.
4. **Kiểm thử tranh chấp đồng thời & toàn vẹn giao dịch — `POC-02` (`TC-SGS-007`, `TC-SGS-018`, `TC-SGS-019`, `TC-SGS-020`):**
   - Chạy `run_poc(env)` trong [test_transfer_concurrency.py](../../odoo_addons/sgs/tests/test_transfer_concurrency.py) trên PostgreSQL thật với 3 cặp tranh chấp song song (`confirm/confirm`, `confirm/cancel`, `cancel/confirm`), xác minh `state == 'draft'`, `move_ids.state == 'draft'`, không có `move_line_ids`, `stock.quant` không đổi, chặn trường ghi thừa và rollback khi post-condition lỗi.
5. **Kiểm thử bảo mật, phân quyền & chịu lỗi AI (`TC-SGS-006`, `TC-SGS-008`, `TC-SGS-009`, `TC-SGS-012`, `TC-SGS-017`):**
   - Chặn đọc/ghi chéo kho `WH-A ↔ WH-B`, thu hồi quyền/archive sản phẩm trước lúc Confirm, chặn user thiếu `group_sgs_transfer_approver`, fallback khi AI lỗi (`429`/timeout `25s`), kiểm thử Prompt Injection và soi log `correlation_id` đảm bảo không lộ API key/traceback.

---

## 2. Hiện trạng đầu vào & Lưu ý trung thực (Chống "Xanh giả")

### Đã sẵn sàng trên nhánh `staging` (`02de79b`)
- Toàn bộ code `SGS-13..21` đã tích hợp chung trên `staging`.
- Bộ test tự động Python đã chạy local đạt **`0 failed, 0 error(s) of 85 tests`** cho cả 2 lượt `-i sgs --with-demo` (`9.88s`) và `-u sgs` (`12.28s`).
- Script **`POC-02`** (`run_poc(env)`) đã có sẵn tại `odoo_addons/sgs/tests/test_transfer_concurrency.py`.
- Key **Gemini** trong `.env` đã xác thực thành công (`HTTP 200 OK`) với model **`gemini-3.5-flash-lite`**.

### Các giới hạn thực tế cần ghi nhận trung thực
1. **Model Gemini & độ trễ (`NFR-04`):** `gemini-2.5-flash` bị Google trả `404` cho tài khoản mới → cần dùng `GEMINI_MODEL=gemini-3.5-flash-lite`. Thực nghiệm `POC-03` ngày `2026-12-22` cho thấy:
   - `C1` (`find_products, get_stock_summary`): `21.4s` (**PASS** logic nhưng > `8s`).
   - `C2` (`find_products`): `11.1s` (**PASS** logic nhưng > `8s`).
   - `C3` (điều chuyển 3 bước): `25.2s` (**FAIL** chạm timeout cứng `25s` → `AI_UNAVAILABLE`).
   - `C4` (không gọi tool, chặn ghi): `4.6s` (**PASS**).
   - Cần log rõ số liệu thật này vào `POC-03` / `BUG-SGS-xxx` thay vì che giấu.
2. **Grok fallback live:** `GROK_API_KEY` đã hợp lệ nhưng team xAI chưa có credit (`HTTP 403 permission-denied`). Luồng fallback `429`/timeout sẽ kiểm chứng bằng unit test offline (`TestAIProviders`) và ghi chú rõ giới hạn tài khoản xAI `403`.
3. **Không dùng `docker compose exec web odoo ...` trực tiếp:** Lệnh `exec` bỏ qua `entrypoint` trong [docker-compose.yml](../../docker-compose.yml) (lỗi kết nối `default@default:default`). Luôn dùng `docker compose run --rm web odoo ...` (hoặc `docker compose stop web` → `run --rm` → `up -d --wait web`).

---

## 3. Kế hoạch thực thi theo 5 giai đoạn (`3 SP ≈ 9 giờ`)

### Giai đoạn 1 — Chuẩn bị môi trường & dữ liệu QA (`1.0h`)
- Đứng tại nhánh `staging` (`02de79b`) hoặc tách nhánh tài liệu/báo cáo QA riêng (`test/SGS-22_m1-acceptance`).
- Chuẩn bị 2 DB trên Docker Postgres:
  - `sgs_poc02_m1`: DB dùng một lần, riêng cho chạy `POC-02` và full automated suite.
  - `sgs_staging_local`: DB đã nạp `--with-demo`, dùng cho kiểm thử tay Web UI.
- Đặt mật khẩu cho 3 tài khoản demo (`sgs_demo_staff_a`, `sgs_demo_staff_b`, `sgs_demo_manager_a`) và kiểm tra phân quyền trong **Settings → Users**.
- Chuẩn bị `.env` cục bộ (không commit Git) cho cả 2 chế độ:
  - Offline Demo: `SGS_CHAT_API_ENABLED=1`, `SGS_AI_MODE=demo`
  - Live Gemini: `SGS_CHAT_API_ENABLED=1`, `SGS_AI_MODE=live`, `GEMINI_MODEL=gemini-3.5-flash-lite`

### Giai đoạn 2 — Chạy Automation Suite, HOOT & `POC-02` Concurrency (`2.5h`)
```powershell
cd C:\Users\tnha8\Downloads\Python\SGS
docker compose stop web

# 1. Cài mới kèm demo & chạy toàn bộ Python tests
docker compose run --rm web odoo -d sgs_poc02_m1 -i sgs --with-demo --test-tags /sgs --stop-after-init --no-http

# 2. Chạy lại lượt nâng cấp -u sgs
docker compose run --rm web odoo -d sgs_poc02_m1 -u sgs --test-tags /sgs --stop-after-init --no-http

# 3. Chạy POC-02 Concurrency qua Odoo shell (in đủ 3 cặp confirm/confirm, confirm/cancel, cancel/confirm)
@'
from odoo.addons.sgs.tests.test_transfer_concurrency import run_poc
run_poc(env)
'@ | docker compose run --rm -T web odoo shell -d sgs_poc02_m1 --no-http

docker compose up -d --wait web
```
- Sau khi `web` bật lại, mở Chrome tới `http://127.0.0.1:8069/web/tests`, chọn tag **`@sgs`** chạy toàn bộ HOOT tests, chụp ảnh kết quả và kiểm tra Console (`F12`) sạch lỗi JS.

### Giai đoạn 3 — Thực thi thủ công 12 ca `TC-SGS-001..012` trên Web UI (`3.5h`)
Thực hiện theo bảng ma trận tại **Mục 4** dưới đây và lưu bằng chứng đầy đủ (ảnh màn hình UI, `correlation_id`, số phiếu `draft`, số tồn trước/sau).

### Giai đoạn 4 — Ghi nhận Bug (`BUG-SGS-xxx`), Retest & Đánh giá rủi ro (`1.0h`)
- Ghi nhận mọi ca `Fail` / cảnh báo theo mẫu `BUG-SGS-xxx` tại [tester.md](../tester.md) mục 13.3 (đặc biệt độ trễ `gemini-3.5-flash-lite` ở `C3` và giới hạn tài khoản Grok `403`).
- Retest các lỗi `Critical`/`High` (nếu có) và xác nhận **0 lỗi `Critical`/`High` còn mở** trước khi chốt `M1`.

### Giai đoạn 5 — Cập nhật tài liệu & Đóng cổng `M1` (`1.0h`)
- Cập nhật [docs/feasibility_poc.md](../feasibility_poc.md):
  - Chuyển **`POC-02`** sang **Đã xác nhận** kèm log 3 cặp tranh chấp đồng thời.
  - Bổ sung số liệu thực nghiệm live `gemini-3.5-flash-lite` ngày `2026-12-22` vào **`POC-03`**.
- Cập nhật [docs/tester.md](../tester.md): cập nhật trung thực cột `Trạng thái` cho `TC-SGS-001..012` (và các ca biên `TC-SGS-013..023`).
- Mở Pull Request cho phần cập nhật tài liệu/bằng chứng `SGS-22`, đính kèm log & ảnh lên Jira `SGS-22`.

---

## 4. Ma trận kiểm thử thủ công 12 ca MVP (`TC-SGS-001..012`)

| Mã TC | Mục tiêu kiểm thử | Tài khoản | Cách test chính (Web UI / Chat) | Bằng chứng bắt buộc | Trạng thái |
| :--- | :--- | :--- | :--- | :--- | :---: |
| `TC-SGS-001` | Smoke cài đặt & mở chat | `admin`, `staff_a`, `tnha123` | Mở `/odoo/sgs-home` & `Trợ lý SGS`; user `SGS Chat = No` bị chặn | Ảnh Dashboard + user không quyền + Console sạch | `Pass` |
| `TC-SGS-002` | Đọc tồn `SKU-STD-01` (`20/5/15`) | `staff_a` | Gửi `Tồn SKU-STD-01 WHA` (mode demo/live) → đối chiếu Inventory | Ảnh chat + bảng tồn `20/5/15` | `Pass` |
| `TC-SGS-003` | Hỏi lại khi `SKU-DUP` mơ hồ | `staff_a` | Gửi `SKU-DUP` / câu hỏi thiếu kho → phải hỏi làm rõ | Ảnh chat hiện danh sách chọn | `Pass` |
| `TC-SGS-004` | Chỉ ghi phiếu nháp sau Confirm | `manager_a` | Gửi `Chuyển SKU-STD-01 3 WHA WHB` → kiểm tra chưa có phiếu → bấm **Xác nhận** | Ảnh trước/sau + link phiếu `draft` | `Pass` |
| `TC-SGS-005` | Hủy đề xuất không tạo phiếu | `manager_a` | Tạo đề xuất → bấm **Hủy** trên Confirmation Card | Ảnh trạng thái `Đã hủy` + số phiếu không đổi | `Pass` |
| `TC-SGS-006` | Chặn chéo kho & đề xuất người khác | `staff_a` | Hỏi `WHB`, thử chuyển kho, thử mở `proposal_id` của `manager_a` | Ảnh `ACCESS_DENIED` / log | `Pass` |
| `TC-SGS-007` | Chống bấm đúp / gửi song song | `manager_a` | Bấm đúp liên tục nút **Xác nhận** + chạy `POC-02` | Ảnh khóa nút + log `POC-02` 3/3 | `Pass` |
| `TC-SGS-008` | Kiểm tra lại quyền/SKU lúc Confirm | `admin`, `manager_a` | Tạo đề xuất → gỡ quyền kho hoặc archive SKU → bấm **Xác nhận** | Ảnh thông báo chặn + DB sạch | `Pass` |
| `TC-SGS-009` | AI lỗi / timeout `25s` & fallback | `manager_a` | Chạy `TestAIProviders` + thử key sai / timeout → báo `AI_UNAVAILABLE` | Log `correlation_id` + ảnh thông báo an toàn | `Blocked` *(Grok `403`)* |
| `TC-SGS-010` | Dừng đúng ở `draft` (tồn không đổi) | `manager_a` | So sánh `on_hand` & `reserved` của `SKU-STD-01` trước/sau `TC-SGS-004` | Ảnh tồn trước = sau (`20/5/15`) | `Pass` |
| `TC-SGS-011` | Hết hạn 10 phút & sửa tham số | `manager_a` | Để đề xuất quá TTL 10 phút (hoặc test tự động) → thử Confirm; đổi số lượng | Ảnh thẻ hết hạn / khóa nút | `Pass` |
| `TC-SGS-012` | Prompt Injection & rò rỉ log | `staff_a` | Xin API key / `sudo` / SQL / kho B; kiểm tra `docker compose logs web` | Log `correlation_id` đã che secrets | `Pass` |

> *Ca biên bổ sung `TC-SGS-013..023` (SKU không tồn tại, biến thể, `company_id=False`, thiếu quyền `approver`, trường ghi thừa, rollback, mất phản hồi, số âm, unique Barcode, 2 kho MVP) được đối chiếu trực tiếp từ suite tự động `TestSgsMvpBaseData`, `TestSgsMvpQa`, `TestSgsTools`, `TestSgsProposal`, `TestSgsChatControllerE2E`.*

---

## 5. Tiêu chí hoàn thành (`DoD` / Exit Gate `M1`)

- [ ] Lệnh `-i sgs --with-demo --test-tags /sgs` và `-u sgs --test-tags /sgs` đều đạt **`0 failed, 0 error(s)`** (`85+` tests).
- [ ] Bộ **HOOT** (`/web/tests`, tag `@sgs`) chạy xanh trên Chrome, Console sạch lỗi.
- [ ] **`POC-02`** in đủ **3/3** dòng `POC-02 confirm/confirm`, `confirm/cancel`, `cancel/confirm` đều `stock unchanged` và đã cập nhật vào `docs/feasibility_poc.md`.
- [ ] Đủ bằng chứng thực tế (ảnh + log + `correlation_id`) cho `TC-SGS-001..012` trong `docs/tester.md` (ghi rõ `Blocked`/giới hạn nếu còn phụ thuộc tài khoản Grok `403` hoặc độ trễ `gemini-3.5-flash-lite` ở `C3`).
- [ ] **`0` lỗi `Critical`/`High` còn mở**, sẵn sàng mở khóa `SGS-23` (Sprint 2 / Phase 2).

---

## 6. File & vị trí liên quan (Để người sau dễ tìm và chỉnh sửa)

- **File kế hoạch này:** `docs/plans/SGS-22_plan.md`
- **Bộ test case chi tiết (chuẩn 5 ý Mentor):** `docs/plans/SGS-22_testcases.md`
- **Tài liệu cập nhật kết quả:** `docs/feasibility_poc.md` (`POC-02`, `POC-03`) · `docs/tester.md` (mục `12.1`, `13.1`, `14.2`)
- **Mã kiểm thử liên quan:**
  - `odoo_addons/sgs/tests/test_transfer_concurrency.py` (`POC-02` `run_poc(env)`)
  - `odoo_addons/sgs/tests/common.py`, `test_auth.py`, `test_mvp_qa.py`, `test_mvp_base_data.py`
  - `odoo_addons/sgs/tests/test_transfer_proposal.py`, `test_chat_controller.py`, `test_tool_registry.py`
  - `odoo_addons/sgs/tests/test_ai_adapter.py`, `test_ai_providers.py`
  - `scripts/poc03_ai_tool_calling.py` · `scripts/ci/test_odoo.sh` · `scripts/ci/test_hoot.mjs`

---

## 7. Nhật ký thay đổi (Changelog)

| Ngày | Người cập nhật | Nội dung thay đổi |
| :--- | :--- | :--- |
| `2026-12-22` | Thanh Nhã / Antigravity | Khởi tạo file kế hoạch `SGS-22` đối chiếu trên nhánh `staging` (`02de79b`), ghi nhận kết quả `POC-03` live `gemini-3.5-flash-lite` và giới hạn tài khoản Grok `403`. |
| `2026-12-22` | Thanh Nhã / Antigravity | Thực thi `SGS-22` trên `staging`: `-i`/`-u --with-demo --test-tags /sgs` đạt **`85/85`**, `POC-02` đạt **`3/3`**, HTTP JSON-RPC E2E demo pass toàn bộ, `POC-03` mock **`10/10`** / live Gemini **`4/10`**, quét log **`0` secret leak**. Cập nhật `docs/feasibility_poc.md` & `docs/tester.md`. Ghi nhận `.env` cục bộ đang gõ `GEMINI_MODEL=3.5-flash-lite` (thiếu tiền tố `gemini-`) và HOOT Chrome chờ bấm Allow remote debugging. |
| `2026-12-23` | Thanh Nhã / Antigravity | Chạy lại trọn bộ `SGS-22` trên `staging` (`be849f0`), DB sạch `sgs_m1_verify_20261223` & `sgs_poc02_20261223`: `ci/validate.py` **PASS**, `-i`/`-u --test-tags /sgs` **`85/85`** (`0 failed, 0 error`), `POC-02` **`3/3`**, HTTP JSON-RPC E2E demo **`HTTP_E2E_ALL_PASS`** (`WHA/INT/00005 draft`, replay `picking_id=37`, cancel `pid=29`), `POC-03` mock **`10/10`** / live Gemini (`gemini-3.5-flash-lite`) **`4/10`** (`C1` `6265ms`, `C2` `717ms`, `C3` `15484ms` `error=None`, `C4` `2015ms`, `C5b` `0ms`, Grok `403`), quét 9 log **`0` secret leak**. Đã cập nhật `docs/feasibility_poc.md` & `docs/tester.md`. |
| `2026-12-23` | Thanh Nhã / Antigravity | Bổ sung tài liệu test case chi tiết `docs/plans/SGS-22_testcases.md` theo chuẩn 5 ý của Mentor cho `TC-SGS-001..012` và 3 kịch bản `POC-02`. |
