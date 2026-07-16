"""
Gradio UI – Oracle AI Vector Search
3 Demo Modules:
  Tab 1 – Semantic Search (Tổng quát)
  Tab 2 – Banking Policy & Regulatory Assistant
  Tab 3 – Customer Intelligence & Sales Agent
  Tab 4 – Customer Service Assistant
"""

import requests
import gradio as gr

API_URL = "http://localhost:8000/api/v1/semantic-search/complaints"


# ── Helper ────────────────────────────────────────────────────────
def call_api(content: str, product: str, category: str, top_k: int) -> dict:
    payload = {
        "content": content,
        "product_filter": product.strip() if product and product.strip() else None,
        "category_filter": category.strip() if category and category.strip() else None,
        "top_k": int(top_k),
    }
    resp = requests.post(API_URL, json=payload, timeout=30)
    resp.raise_for_status()
    return resp.json()


def fmt_score(score: float) -> str:
    bar = int(score * 20)
    return f"{'█' * bar}{'░' * (20 - bar)}  {score:.2%}"


def build_result_text(data: dict) -> str:
    results = data.get("results", [])
    if not results:
        return "❌ Không tìm thấy khiếu nại nào phù hợp."
    lines = []
    for i, r in enumerate(results, 1):
        lines.append(f"{'─'*60}")
        lines.append(f"🔹 #{i}  ID: {r['complaint_id']}  |  {r['product_name']}  |  {r['category_name']}")
        lines.append(f"   Tương đồng : {fmt_score(r['similarity_score'])}")
        lines.append(f"   Distance   : {r['vector_distance']:.6f}")
        lines.append(f"   Ngày KN    : {r.get('complaint_date', 'N/A')}   |  Trạng thái: {r['status']}")
        lines.append(f"   Kênh       : {r.get('channel', 'N/A')}")
        lines.append(f"   Nội dung KH:\n      {r['complaint_content']}")
        if r.get("resolution_content"):
            lines.append(f"   Cách xử lý:\n      {r['resolution_content']}")
            lines.append(f"   Kết quả    : {r.get('resolution_result', 'N/A')}")
            if r.get("handled_by"):
                lines.append(f"   Nhân viên  : {r['handled_by']}")
    lines.append(f"{'─'*60}")
    return "\n".join(lines)


def build_metrics_text(data: dict) -> str:
    m = data.get("metrics", {})
    s = data.get("suggestion", {})
    lines = [
        "### ⚡ Metrics",
        f"| Chỉ số | Giá trị |",
        f"|---|---|",
        f"| 🕐 Total query time | **{m.get('query_time_ms', 0):.1f} ms** |",
        f"| 🧠 Embedding time   | {m.get('embedding_time_ms', 0):.1f} ms |",
        f"| 🔍 DB query time    | {m.get('db_query_time_ms', 0):.1f} ms |",
        f"| 📦 Model            | {m.get('model_name', 'N/A')} |",
        f"| 📐 Vector dimension | {m.get('vector_dimension', 0)} |",
        f"| 🎯 Results found    | {m.get('total_found', 0)} |",
        "",
        "### 💡 Gợi ý xử lý",
    ]
    if s.get("suggested_action"):
        lines.append(f"**Độ tin cậy:** {s['confidence']:.2%}  (dựa trên ID #{s.get('based_on_complaint_id', 'N/A')})")
        lines.append(f"\n> {s['suggested_action']}")
    else:
        lines.append("_Chưa có gợi ý (chưa có case tương tự đã xử lý thành công)_")
    return "\n".join(lines)


# ── Search function chung ─────────────────────────────────────────
def do_search(content, product, category, top_k):
    if not content or not content.strip():
        return "⚠️ Vui lòng nhập nội dung khiếu nại.", ""
    try:
        data = call_api(content, product, category, top_k)
        return build_result_text(data), build_metrics_text(data)
    except requests.ConnectionError:
        return "❌ Không kết nối được API. Đảm bảo FastAPI đang chạy tại http://localhost:8000", ""
    except Exception as e:
        return f"❌ Lỗi: {str(e)}", ""


# ─────────────────────────────────────────────────────────────────
# THEME & CSS
# ─────────────────────────────────────────────────────────────────
custom_css = """
.gradio-container { font-family: 'Segoe UI', sans-serif; }
.metric-box { background: #1e293b; border-radius: 12px; padding: 16px; }
.result-box { background: #0f172a; border-radius: 12px; }
footer { display: none !important; }
"""

theme = gr.themes.Soft(
    primary_hue="blue",
    secondary_hue="indigo",
    neutral_hue="slate",
)


# ─────────────────────────────────────────────────────────────────
# UI BUILD
# ─────────────────────────────────────────────────────────────────
def build_ui():
    with gr.Blocks(title="Oracle AI Vector Search") as demo:

        gr.Markdown("""
# 🔮 Oracle AI Vector Search
**Hệ thống tìm kiếm ngữ nghĩa khiếu nại khách hàng** sử dụng Oracle Database 26ai + ONNX `multilingual-e5-small`
""")

        # ═══════════════════════════════════════════════════
        # TAB 1 – Semantic Search tổng quát
        # ═══════════════════════════════════════════════════
        with gr.Tab("🔍 Semantic Search"):
            gr.Markdown("### Tìm kiếm khiếu nại tương tự theo nội dung ngữ nghĩa")
            with gr.Row():
                with gr.Column(scale=2):
                    inp_content = gr.Textbox(
                        label="Nội dung khiếu nại mới",
                        placeholder="Nhập nội dung khiếu nại cần tìm kiếm...",
                        lines=4,
                        elem_id="inp_content",
                    )
                    with gr.Row():
                        inp_product = gr.Textbox(label="Lọc sản phẩm (tuỳ chọn)", placeholder="VD: App Mobile")
                        inp_category = gr.Textbox(label="Lọc loại khiếu nại (tuỳ chọn)", placeholder="VD: Ứng dụng")
                    inp_topk = gr.Slider(1, 20, value=5, step=1, label="Số kết quả (Top K)")
                    btn_search = gr.Button("🔍 Tìm kiếm", variant="primary", size="lg")

                with gr.Column(scale=3):
                    out_results = gr.Textbox(
                        label="Kết quả tìm kiếm",
                        lines=20,
                        interactive=False,
                    )

            out_metrics = gr.Markdown(label="Metrics & Gợi ý")

            btn_search.click(
                fn=do_search,
                inputs=[inp_content, inp_product, inp_category, inp_topk],
                outputs=[out_results, out_metrics],
            )

            gr.Examples(
                examples=[
                    ["Ứng dụng không mở được sau khi cập nhật, màn hình trắng", "", "", 5],
                    ["Tài khoản bị trừ tiền 2 lần cho cùng 1 giao dịch", "Mobile Banking App", "", 5],
                    ["Không nhận được OTP qua SMS để xác thực giao dịch", "", "Bảo mật", 3],
                ],
                inputs=[inp_content, inp_product, inp_category, inp_topk],
                label="Ví dụ nhanh",
            )

        # ═══════════════════════════════════════════════════
        # TAB 2 – Banking Policy & Regulatory Assistant
        # ═══════════════════════════════════════════════════
        with gr.Tab("🏦 Banking Policy & Regulatory"):
            gr.Markdown("""
### Banking Policy & Regulatory Assistant
Hỗ trợ **nhân viên tuân thủ & pháp lý** tìm kiếm các khiếu nại liên quan đến vi phạm chính sách, tranh chấp pháp lý, gian lận tài chính.
> Kết quả ưu tiên hiển thị cách xử lý và kết quả xử lý của từng case để tham khảo hướng tuân thủ.
""")
            with gr.Row():
                with gr.Column(scale=2):
                    reg_content = gr.Textbox(
                        label="Mô tả vấn đề / Câu hỏi chính sách",
                        placeholder="VD: Khách hàng tố cáo nhân viên tư vấn sai sản phẩm tiết kiệm, gây thiệt hại...",
                        lines=4,
                    )
                    reg_category = gr.Dropdown(
                        choices=["Bảo mật và gian lận", "Tranh chấp tài khoản", "Phí và lãi suất", "Thẻ tín dụng"],
                        label="Loại vi phạm / Lĩnh vực",
                        allow_custom_value=True,
                    )
                    reg_topk = gr.Slider(1, 10, value=5, step=1, label="Số case tham khảo")
                    reg_btn = gr.Button("🏛️ Tra cứu chính sách", variant="primary")

                with gr.Column(scale=3):
                    reg_results = gr.Textbox(label="Case tương tự & Cách xử lý", lines=20, interactive=False)

            reg_metrics = gr.Markdown()

            reg_btn.click(
                fn=do_search,
                inputs=[reg_content, gr.State(None), reg_category, reg_topk],
                outputs=[reg_results, reg_metrics],
            )

            gr.Examples(
                examples=[
                    ["Khách hàng phát hiện giao dịch trái phép từ tài khoản dù không thực hiện", "Bảo mật và gian lận", 5],
                    ["Ngân hàng thu phí dịch vụ không đúng với hợp đồng đã ký", "Phí và lãi suất", 5],
                    ["Nhân viên tư vấn cung cấp thông tin lãi suất sai lệch cho khách hàng", "Tranh chấp tài khoản", 5],
                ],
                inputs=[reg_content, reg_category, reg_topk],
                label="Ví dụ chính sách",
            )

        # ═══════════════════════════════════════════════════
        # TAB 3 – Customer Intelligence & Sales Agent
        # ═══════════════════════════════════════════════════
        with gr.Tab("📊 Customer Intelligence & Sales"):
            gr.Markdown("""
### Customer Intelligence & Sales Agent
Hỗ trợ **nhân viên kinh doanh & phân tích** hiểu xu hướng khiếu nại theo sản phẩm, phát hiện điểm yếu của từng dòng sản phẩm, cải thiện chất lượng dịch vụ.
""")
            with gr.Row():
                with gr.Column(scale=2):
                    sales_content = gr.Textbox(
                        label="Vấn đề khách hàng / Phản hồi sản phẩm",
                        placeholder="VD: Ứng dụng vay online có UX khó hiểu, khách hàng không biết cách nộp hồ sơ...",
                        lines=4,
                    )
                    sales_product = gr.Dropdown(
                        choices=[
                            "Mobile Banking App",
                            "Thẻ tín dụng Visa",
                            "Tiết kiệm online",
                            "Vay cá nhân",
                            "Bảo hiểm nhân thọ",
                        ],
                        label="Sản phẩm cần phân tích",
                        allow_custom_value=True,
                    )
                    sales_topk = gr.Slider(1, 15, value=8, step=1, label="Số case phân tích")
                    sales_btn = gr.Button("📈 Phân tích khiếu nại theo sản phẩm", variant="primary")

                with gr.Column(scale=3):
                    sales_results = gr.Textbox(label="Xu hướng khiếu nại & Phân tích", lines=20, interactive=False)

            sales_metrics = gr.Markdown()

            sales_btn.click(
                fn=do_search,
                inputs=[sales_content, sales_product, gr.State(None), sales_topk],
                outputs=[sales_results, sales_metrics],
            )

            gr.Examples(
                examples=[
                    ["Tính năng chuyển khoản nhanh 24/7 hay gặp lỗi kết nối", "Mobile Banking App", 8],
                    ["Điểm thưởng thẻ tín dụng bị trừ sai hoặc không được cộng", "Thẻ tín dụng Visa", 8],
                    ["Thủ tục mở tài khoản tiết kiệm online quá phức tạp", "Tiết kiệm online", 5],
                ],
                inputs=[sales_content, sales_product, sales_topk],
                label="Ví dụ phân tích sản phẩm",
            )

        # ═══════════════════════════════════════════════════
        # TAB 4 – Customer Service Assistant
        # ═══════════════════════════════════════════════════
        with gr.Tab("🎧 Customer Service Assistant"):
            gr.Markdown("""
### Customer Service Assistant
Hỗ trợ **nhân viên CSKH** tìm nhanh các case tương tự và nhận **gợi ý hướng xử lý tức thì** ngay khi nhận khiếu nại từ khách hàng.
> 💬 Nhân viên chỉ cần nhập nội dung cuộc trò chuyện, hệ thống tự động đề xuất cách xử lý.
""")
            with gr.Row():
                with gr.Column(scale=2):
                    cs_content = gr.Textbox(
                        label="Nội dung cuộc trò chuyện với khách hàng",
                        placeholder="VD: Khách hàng gọi điện cho biết không rút được tiền từ ATM, màn hình báo lỗi...",
                        lines=5,
                    )
                    with gr.Row():
                        cs_product = gr.Textbox(label="Sản phẩm liên quan", placeholder="VD: ATM / Thẻ ghi nợ")
                        cs_topk = gr.Slider(1, 10, value=3, step=1, label="Case tham khảo")
                    cs_btn = gr.Button("⚡ Gợi ý xử lý ngay", variant="primary", size="lg")

                with gr.Column(scale=3):
                    with gr.Group():
                        gr.Markdown("#### 💡 Gợi ý xử lý (AI Suggestion)")
                        cs_suggestion = gr.Markdown("_Nhấn nút để nhận gợi ý..._")

                    cs_results = gr.Textbox(label="Case tương tự để tham khảo thêm", lines=12, interactive=False)

            cs_metrics = gr.Markdown()

            def cs_search(content, product, top_k):
                result_text, metrics_text = do_search(content, product, "", top_k)
                # Parse suggestion from the API directly
                suggestion_text = "_Không có gợi ý phù hợp_"
                try:
                    data = call_api(content, product, "", top_k)
                    s = data.get("suggestion", {})
                    if s.get("suggested_action"):
                        suggestion_text = (
                            f"**Độ tin cậy: {s['confidence']:.1%}**  _(Dựa trên case #{s.get('based_on_complaint_id', '?')})_\n\n"
                            f"---\n\n{s['suggested_action']}"
                        )
                except Exception:
                    pass
                return suggestion_text, result_text, metrics_text

            cs_btn.click(
                fn=cs_search,
                inputs=[cs_content, cs_product, cs_topk],
                outputs=[cs_suggestion, cs_results, cs_metrics],
            )

            gr.Examples(
                examples=[
                    ["Khách hàng phàn nàn chờ đợi xử lý khiếu nại quá lâu, đã gọi 3 lần chưa có kết quả", "", 3],
                    ["Khách không đăng nhập được app sau khi đổi điện thoại mới", "Mobile Banking App", 3],
                    ["Khách bị trừ phí thường niên thẻ tín dụng dù đã yêu cầu miễn phí", "Thẻ tín dụng Visa", 3],
                ],
                inputs=[cs_content, cs_product, cs_topk],
                label="Ví dụ tình huống CSKH",
            )

        # Footer
        gr.Markdown("""
---
<div style='text-align:center; color:#64748b; font-size:12px'>
Oracle AI Database 26ai  ·  ONNX multilingual-e5-small (384 dims)  ·  Vector Distance: COSINE
</div>
""")

    return demo


if __name__ == "__main__":
    demo = build_ui()
    demo.launch(
        server_port=7860,
        share=False,
        show_error=True,
    )
