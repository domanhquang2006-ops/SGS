# SGS — Nghiên cứu AI & Chatbot (AI & Chatbot Research)

> **Owner:** Role 3 — Technical Research *(xem [README.md](../README.md))*  
> **Chuẩn tham chiếu:** Slide 13 · Đồng bộ ranh giới thiết kế tại Mục 5–12 & 18 của [architecture.md](./architecture.md).

---

## 1. Lựa chọn Nhà cung cấp AI (Google Gemini API & xAI Grok API)
Để phù hợp ngân sách sinh viên nhưng vẫn đáp ứng đầy đủ khả năng Tool/Function Calling và tiếng Việt chuẩn xác:

| Vai trò | Provider & Model | Kết nối Python | Lý do lựa chọn |
| :--- | :--- | :--- | :--- |
| **Chính (Primary)** | **Google Gemini API** (`gemini-2.5-flash`) | `google-genai` SDK hoặc REST API | Hỗ trợ **Free Tier** miễn phí theo giới hạn RPM/RPD, độ trễ thấp (`1–3s`), hỗ trợ tốt Tool Calling và ngôn ngữ tiếng Việt. |
| **Dự phòng (Fallback)** | **xAI Grok API** (`grok-3-mini`) | `openai` SDK (`base_url="https://api.x.ai/v1"`) | Giao diện chuẩn OpenAI-compatible Function Calling, dễ xoay vòng qua lớp AI Adapter nếu Gemini gặp `429 Rate Limit`. |

> **Xác nhận với Mentor (Slide 7):** Nhóm sẽ nêu rõ trong báo cáo D3 về việc dùng Gemini (Free Tier) + Grok thay cho OpenAI/Claude API để tối ưu chi phí, đồng thời giữ nguyên 100% kiến trúc bảo mật và xác nhận con người.

---

## 2. Phân tách Nhiệm vụ: LLM vs Logic Xác định Python/Odoo
* **LLM đảm nhiệm:** Hiểu câu hỏi tiếng Việt, trích xuất ý định và tham số (`find_products`, `get_stock_summary`, `prepare_transfer_draft`), hỏi lại khi từ khóa trùng nhiều sản phẩm hoặc thiếu tên kho, diễn giải câu trả lời thân thiện từ kết quả công cụ.
* **Python / Odoo ORM đảm nhiệm:** Xác thực phiên đăng nhập, kiểm tra quyền kho, tính `on_hand_qty` / `reserved_qty` / `unreserved_qty` trên `stock.quant`, kiểm tra trạng thái chứng từ, quản lý `sgs.transfer.proposal` (hiệu lực 10 phút, chống double-click) và tạo `stock.picking` nháp. **LLM không bao giờ được tự sinh SQL, Python hay tự bịa số liệu tồn.**

---

## 3. Quản lý Prompt, Ngữ cảnh & Giới hạn (Failure Modes)
1. **Prompt & Context tối thiểu:** Chỉ gửi System Prompt quy tắc an toàn + cửa sổ `6–10` lượt chat gần nhất + định nghĩa Tool được phép cho vai trò đó. Tuyệt đối không gửi API Key, mật khẩu, dữ liệu khách hàng hay giá vốn ngoài phạm vi.
2. **Xử lý khi AI lỗi / Timeout / Rate Limit:**
   * Đặt timeout chuẩn (`25s`), chặn bấm gửi trùng liên tiếp trên UI.
   * Khi Gemini lỗi hoặc chạm hạn mức Free Tier → tự chuyển fallback sang Grok (nếu đã cấu hình) hoặc trả thông báo lỗi an toàn kèm mã tương quan, không làm thay đổi dữ liệu Odoo.
   * Nếu AI lỗi sau khi máy chủ đã tạo phiếu thành công ở bước Confirm, giao diện vẫn hiển thị mã phiếu và link mở phiếu mà máy chủ đã ghi.

