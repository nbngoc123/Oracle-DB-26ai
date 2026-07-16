"""
Gradio UI – Oracle AI Hybrid Document Retrieval
4 Tab Demo:
  Tab 1 – So sánh 3 phương pháp (Keyword / Vector / Hybrid) với 8 câu hỏi kiểm thử
  Tab 2 – Banking Policy & Regulatory Assistant
  Tab 3 – Customer Intelligence & Sales Agent
  Tab 4 – Compliance Assistant + Regulatory Reporting Assistant
"""

import requests
import gradio as gr

API_URL = "http://localhost:8001/api/v1/hybrid-search/documents"

# 8 câu hỏi kiểm thử mẫu
SAMPLE_QUESTIONS = [
    "Thông tư 15 quy định gì về báo cáo?",
    "Quy định về thời hạn gửi báo cáo giao dịch",
    "Văn bản nào điều chỉnh quy trình báo cáo NHNN?",
    "Thông tư 15 báo cáo giao dịch",
    "Quy định xử lý khi báo cáo bị trả lại",
    "Mẫu biểu nào được sử dụng cho báo cáo định kỳ?",
    "Văn bản nào thay thế quy định cũ?",
    "Quy định về điều chỉnh số liệu sau khi gửi báo cáo",
]


# ── API Helper ────────────────────────────────────────────────────
def call_api(query: str, method: str, doc_type: str, authority: str, status: str, top_k: int) -> dict:
    payload = {
        "query": query,
        "search_method": method,
        "doc_type_filter": doc_type.strip() or None,
        "authority_filter": authority.strip() or None,
        "status_filter": status.strip() or None,
        "top_k": int(top_k),
    }
    resp = requests.post(API_URL, json=payload, timeout=30)
    resp.raise_for_status()
    return resp.json()


def status_badge(status: str) -> str:
    if not status:
        return ""
    if "còn" in status.lower() or "hiệu lực" in status.lower() and "hết" not in status.lower():
        return f"🟢 {status}"
    elif "hết" in status.lower():
        return f"🔴 {status}"
    return f"🟡 {status}"


def fmt_bar(score: float, width: int = 15) -> str:
    filled = int(score * width)
    return "█" * filled + "░" * (width - filled)


def build_result_text(data: dict, method: str) -> str:
    results = data.get("results", [])
    if not results:
        return "❌ Không tìm thấy tài liệu phù hợp."
    lines = []
    for i, r in enumerate(results, 1):
        lines.append(f"{'─'*65}")
        lines.append(f"📄 #{i}  [{r['document_code']}]  {r['document_name'][:60]}")
        lines.append(f"   Loại văn bản : {r['document_type']}  |  {r['issuing_authority']}")
        lines.append(f"   Hiệu lực     : {status_badge(r['effect_status'])}  (từ {r.get('effective_date','?')})")
        lines.append(f"   Phiên bản    : v{r['document_version']}")
        lines.append(f"   Chủ đề       : {r['topic']}")
        lines.append(f"   Đoạn nội dung: {r['content_snippet'][:200]}...")
        lines.append(f"")
        lines.append(f"   ┌─ Điểm số ─────────────────────────────────────────")
        if method in ("keyword", "hybrid"):
            lines.append(f"   │  🔤 Keyword : {fmt_bar(r['keyword_score'])} {r['keyword_score']:.4f}")
        if method in ("vector", "hybrid"):
            lines.append(f"   │  🧠 Vector  : {fmt_bar(r['vector_score'])} {r['vector_score']:.4f}")
        if method == "hybrid":
            lines.append(f"   │  ⚡ RRF     : {fmt_bar(min(r['combined_score']*100,1))} {r['combined_score']:.6f}")
        lines.append(f"   └───────────────────────────────────────────────────")
    lines.append(f"{'─'*65}")
    return "\n".join(lines)


def build_metrics_md(data: dict) -> str:
    m = data.get("metrics", {})
    return f"""### ⚡ Metrics

| Chỉ số | Giá trị |
|---|---|
| 🕐 Tổng thời gian | **{m.get('query_time_ms', 0):.1f} ms** |
| 🧠 Embedding time | {m.get('embedding_time_ms', 0):.1f} ms |
| 🔍 DB query time  | {m.get('db_query_time_ms', 0):.1f} ms |
| 📦 Phương thức    | `{m.get('search_method', '?')}` |
| 🎯 Kết quả tìm   | {m.get('total_found', 0)} tài liệu |
"""


def do_search(query, method, doc_type, authority, status, top_k):
    if not query or not query.strip():
        return "⚠️ Vui lòng nhập câu hỏi.", ""
    try:
        data = call_api(query, method, doc_type, authority, status, top_k)
        return build_result_text(data, method), build_metrics_md(data)
    except requests.ConnectionError:
        return "❌ Không kết nối được API (http://localhost:8001). Hãy chạy `python run.py` trước.", ""
    except Exception as e:
        return f"❌ Lỗi: {str(e)}", ""


# ── So sánh 3 phương pháp ─────────────────────────────────────────
def compare_all(query, doc_type, authority, status, top_k):
    if not query or not query.strip():
        return "⚠️ Nhập câu hỏi trước.", "", "", "", ""
    try:
        kw_data  = call_api(query, "keyword", doc_type, authority, status, top_k)
        vec_data = call_api(query, "vector",  doc_type, authority, status, top_k)
        hyb_data = call_api(query, "hybrid",  doc_type, authority, status, top_k)
        return (
            build_result_text(kw_data,  "keyword"),
            build_result_text(vec_data, "vector"),
            build_result_text(hyb_data, "hybrid"),
            build_comparison_table(kw_data, vec_data, hyb_data),
            build_metrics_md(hyb_data),
        )
    except Exception as e:
        return f"❌ {e}", "", "", "", ""


def build_comparison_table(kw_data: dict, vec_data: dict, hyb_data: dict) -> str:
    kw_ids  = {r["document_id"] for r in kw_data.get("results", [])}
    vec_ids = {r["document_id"] for r in vec_data.get("results", [])}
    hyb_ids = {r["document_id"] for r in hyb_data.get("results", [])}

    kw_t  = kw_data.get("metrics", {}).get("query_time_ms", 0)
    vec_t = vec_data.get("metrics", {}).get("query_time_ms", 0)
    hyb_t = hyb_data.get("metrics", {}).get("query_time_ms", 0)

    overlap_kw_vec  = len(kw_ids & vec_ids)
    overlap_all     = len(kw_ids & vec_ids & hyb_ids)

    return f"""### 📊 So sánh 3 phương pháp

| Tiêu chí | 🔤 Keyword | 🧠 Vector | ⚡ Hybrid |
|---|---|---|---|
| Số tài liệu tìm được | {len(kw_data.get('results',[]))} | {len(vec_data.get('results',[]))} | {len(hyb_data.get('results',[]))} |
| Thời gian phản hồi | {kw_t:.0f} ms | {vec_t:.0f} ms | {hyb_t:.0f} ms |
| Tìm đúng số hiệu văn bản | ✅ Cao | ⚠️ Phụ thuộc | ✅ Cao |
| Hiểu câu hỏi không có từ khóa gốc | ❌ Thấp | ✅ Cao | ✅ Cao |
| Xử lý từ đồng nghĩa | ❌ Không | ✅ Có | ✅ Có |
| Kết quả chung (Keyword ∩ Vector) | {overlap_kw_vec} | — | — |
| Kết quả chung (cả 3) | — | — | {overlap_all} |

> **Gợi ý:** Dùng **Hybrid** cho hầu hết trường hợp, dùng **Keyword** khi cần tra số hiệu văn bản chính xác, dùng **Vector** khi hỏi bằng ngôn ngữ tự nhiên.
"""


# ── Theme ─────────────────────────────────────────────────────────
theme = gr.themes.Soft(
    primary_hue="indigo",
    secondary_hue="blue",
    neutral_hue="slate",
)

custom_css = """
footer { display: none !important; }
.result-panel { font-family: 'Consolas', monospace; font-size: 13px; }
"""


# ── UI ────────────────────────────────────────────────────────────
def build_ui():
    with gr.Blocks(title="Oracle AI Hybrid Document Retrieval") as demo:

        gr.Markdown("""
# 📚 Oracle AI – Hybrid Document Retrieval
**Tìm kiếm văn bản pháp lý** bằng 3 phương pháp: Keyword · Vector · Hybrid (RRF)  
*Oracle Database 26ai · ONNX multilingual-e5-small · 384 dims · Cosine Distance*
""")

        # ═══════════════════════════════════════════════════════════
        # TAB 1 – SO SÁNH 3 PHƯƠNG PHÁP
        # ═══════════════════════════════════════════════════════════
        with gr.Tab("📊 So sánh 3 phương pháp"):
            gr.Markdown("""
### So sánh Keyword Search · Vector Search · Hybrid Search
Chọn một câu hỏi mẫu hoặc nhập câu hỏi của bạn. Hệ thống sẽ chạy cả 3 phương pháp cùng lúc và hiển thị kết quả song song để so sánh.
""")
            with gr.Row():
                with gr.Column(scale=2):
                    cmp_q = gr.Textbox(
                        label="Câu hỏi",
                        placeholder="VD: Thông tư 15 quy định gì về báo cáo?",
                        lines=2,
                    )
                    gr.Examples(
                        examples=[[q] for q in SAMPLE_QUESTIONS],
                        inputs=[cmp_q],
                        label="📋 Bộ câu hỏi kiểm thử mẫu (click để chọn)",
                    )
                    with gr.Row():
                        cmp_dtype = gr.Textbox(label="Loại văn bản", placeholder="Thông tư")
                        cmp_auth  = gr.Textbox(label="Cơ quan ban hành", placeholder="NHNN")
                    with gr.Row():
                        cmp_status = gr.Textbox(label="Trạng thái hiệu lực", placeholder="Còn hiệu lực")
                        cmp_topk   = gr.Slider(1, 10, value=5, step=1, label="Top K")
                    cmp_btn = gr.Button("🚀 Chạy so sánh 3 phương pháp", variant="primary", size="lg")

            with gr.Row():
                with gr.Column():
                    gr.Markdown("#### 🔤 Keyword Search")
                    cmp_kw = gr.Textbox(lines=18, interactive=False, elem_classes=["result-panel"])
                with gr.Column():
                    gr.Markdown("#### 🧠 Vector Search")
                    cmp_vec = gr.Textbox(lines=18, interactive=False, elem_classes=["result-panel"])
                with gr.Column():
                    gr.Markdown("#### ⚡ Hybrid Search (RRF)")
                    cmp_hyb = gr.Textbox(lines=18, interactive=False, elem_classes=["result-panel"])

            cmp_table   = gr.Markdown()
            cmp_metrics = gr.Markdown()

            cmp_btn.click(
                fn=compare_all,
                inputs=[cmp_q, cmp_dtype, cmp_auth, cmp_status, cmp_topk],
                outputs=[cmp_kw, cmp_vec, cmp_hyb, cmp_table, cmp_metrics],
            )

        # ═══════════════════════════════════════════════════════════
        # TAB 2 – BANKING POLICY & REGULATORY ASSISTANT
        # ═══════════════════════════════════════════════════════════
        with gr.Tab("🏦 Banking Policy & Regulatory"):
            gr.Markdown("""
### Banking Policy & Regulatory Assistant
Tra cứu **văn bản quy phạm pháp luật ngân hàng** — Thông tư, Nghị định, Quyết định của NHNN, Bộ Tài chính.
Tối ưu cho Hybrid Search: kết hợp tra số hiệu văn bản chính xác + hiểu ngữ nghĩa câu hỏi pháp lý.
""")
            with gr.Row():
                with gr.Column(scale=2):
                    bp_query   = gr.Textbox(label="Câu hỏi pháp lý / Tra cứu văn bản", lines=3,
                                            placeholder="VD: Thông tư 15 quy định gì về báo cáo giao dịch?")
                    bp_method  = gr.Radio(["keyword","vector","hybrid"], value="hybrid", label="Phương thức tìm kiếm")
                    with gr.Row():
                        bp_dtype  = gr.Dropdown(
                            ["Thông tư", "Nghị định", "Quyết định", "Thông báo", "Công văn"],
                            label="Loại văn bản", allow_custom_value=True,
                        )
                        bp_auth   = gr.Textbox(label="Cơ quan ban hành", placeholder="NHNN")
                    with gr.Row():
                        bp_status = gr.Dropdown(
                            ["Còn hiệu lực", "Hết hiệu lực", "Chưa có hiệu lực"],
                            label="Trạng thái hiệu lực", allow_custom_value=True,
                        )
                        bp_topk   = gr.Slider(1, 10, value=5, step=1, label="Top K")
                    bp_btn = gr.Button("🏛️ Tra cứu văn bản pháp lý", variant="primary")

                with gr.Column(scale=3):
                    bp_results  = gr.Textbox(label="Kết quả tìm kiếm", lines=20, interactive=False)

            bp_metrics = gr.Markdown()

            bp_btn.click(
                fn=do_search,
                inputs=[bp_query, bp_method, bp_dtype, bp_auth, bp_status, bp_topk],
                outputs=[bp_results, bp_metrics],
            )
            gr.Examples(
                examples=[
                    ["Thông tư 15 quy định gì về báo cáo?", "hybrid", "Thông tư", "NHNN", "Còn hiệu lực", 5],
                    ["Quy định về thời hạn gửi báo cáo giao dịch", "hybrid", "", "NHNN", "", 5],
                    ["Văn bản nào thay thế quy định cũ về báo cáo NHNN?", "hybrid", "", "", "", 5],
                ],
                inputs=[bp_query, bp_method, bp_dtype, bp_auth, bp_status, bp_topk],
                label="Ví dụ nhanh",
            )

        # ═══════════════════════════════════════════════════════════
        # TAB 3 – CUSTOMER INTELLIGENCE & SALES
        # ═══════════════════════════════════════════════════════════
        with gr.Tab("📈 Customer Intelligence & Sales"):
            gr.Markdown("""
### Customer Intelligence & Sales Agent
Hỗ trợ **nhân viên kinh doanh** hiểu bối cảnh pháp lý liên quan đến sản phẩm, dịch vụ ngân hàng.
Phù hợp: tìm kiếm quy định ảnh hưởng đến sản phẩm, phân tích rủi ro tuân thủ.
""")
            with gr.Row():
                with gr.Column(scale=2):
                    ci_query  = gr.Textbox(label="Câu hỏi về quy định / sản phẩm", lines=3,
                                           placeholder="VD: Quy định giới hạn tín dụng cho vay cá nhân?")
                    ci_method = gr.Radio(["keyword","vector","hybrid"], value="hybrid", label="Phương thức")
                    with gr.Row():
                        ci_dtype  = gr.Dropdown(
                            ["Thông tư", "Nghị định", "Quyết định"],
                            label="Loại văn bản", allow_custom_value=True,
                        )
                        ci_topk   = gr.Slider(1, 10, value=5, step=1, label="Top K")
                    ci_btn = gr.Button("📊 Tìm kiếm quy định", variant="primary")

                with gr.Column(scale=3):
                    ci_results = gr.Textbox(label="Quy định liên quan", lines=20, interactive=False)

            ci_metrics = gr.Markdown()

            ci_btn.click(
                fn=do_search,
                inputs=[ci_query, ci_method, ci_dtype, gr.State(""), gr.State("Còn hiệu lực"), ci_topk],
                outputs=[ci_results, ci_metrics],
            )
            gr.Examples(
                examples=[
                    ["Quy định về lãi suất cho vay tiêu dùng", "vector", "Thông tư", 5],
                    ["Điều kiện cấp tín dụng cho doanh nghiệp nhỏ", "hybrid", "", 5],
                    ["Quy định phân loại nợ và trích lập dự phòng", "hybrid", "Thông tư", 5],
                ],
                inputs=[ci_query, ci_method, ci_dtype, ci_topk],
                label="Ví dụ kinh doanh",
            )

        # ═══════════════════════════════════════════════════════════
        # TAB 4 – COMPLIANCE + REGULATORY REPORTING
        # ═══════════════════════════════════════════════════════════
        with gr.Tab("✅ Compliance & Regulatory Reporting"):
            gr.Markdown("""
### Compliance Assistant · Regulatory Reporting Assistant
Hỗ trợ **nhân viên tuân thủ & báo cáo** tra cứu:
- Quy định về nộp báo cáo định kỳ cho NHNN
- Xử lý sự cố khi báo cáo bị trả lại
- Điều chỉnh số liệu sau khi gửi báo cáo
- Mẫu biểu báo cáo yêu cầu
""")
            with gr.Row():
                with gr.Column(scale=2):
                    cr_query  = gr.Textbox(label="Câu hỏi tuân thủ / báo cáo", lines=3,
                                           placeholder="VD: Mẫu biểu nào được sử dụng cho báo cáo định kỳ?")
                    cr_method = gr.Radio(["keyword","vector","hybrid"], value="hybrid", label="Phương thức")
                    with gr.Row():
                        cr_auth   = gr.Textbox(label="Cơ quan ban hành", placeholder="NHNN")
                        cr_status = gr.Dropdown(
                            ["Còn hiệu lực", "Hết hiệu lực"],
                            value="Còn hiệu lực", label="Trạng thái",
                        )
                    cr_topk   = gr.Slider(1, 10, value=5, step=1, label="Top K")
                    cr_btn    = gr.Button("✅ Tra cứu quy định tuân thủ", variant="primary")

                with gr.Column(scale=3):
                    cr_results  = gr.Textbox(label="Kết quả tra cứu", lines=20, interactive=False)

            cr_metrics = gr.Markdown()

            cr_btn.click(
                fn=do_search,
                inputs=[cr_query, cr_method, gr.State(""), cr_auth, cr_status, cr_topk],
                outputs=[cr_results, cr_metrics],
            )
            gr.Examples(
                examples=[
                    ["Quy định xử lý khi báo cáo bị trả lại", "hybrid", "NHNN", "Còn hiệu lực", 5],
                    ["Mẫu biểu nào được sử dụng cho báo cáo định kỳ?", "hybrid", "NHNN", "Còn hiệu lực", 5],
                    ["Quy định về điều chỉnh số liệu sau khi gửi báo cáo", "hybrid", "", "Còn hiệu lực", 5],
                    ["Thời hạn nộp báo cáo tài chính định kỳ", "vector", "NHNN", "Còn hiệu lực", 5],
                ],
                inputs=[cr_query, cr_method, cr_auth, cr_status, cr_topk],
                label="Ví dụ tuân thủ & báo cáo",
            )

        gr.Markdown("""
---
<div style='text-align:center;color:#64748b;font-size:12px'>
Oracle AI Database 26ai · ONNX multilingual-e5-small (384 dims) · Hybrid: RRF (k=60)
</div>
""")

    return demo


if __name__ == "__main__":
    demo = build_ui()
    demo.launch(server_port=7861, share=False, show_error=True)
