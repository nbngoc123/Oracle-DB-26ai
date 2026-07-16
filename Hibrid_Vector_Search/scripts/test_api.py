import requests

questions = [
    "Thong tu 15 quy dinh gi ve bao cao?",
    "Quy dinh ve thoi han gui bao cao giao dich",
    "Van ban nao dieu chinh quy trinh bao cao NHNN?",
    "Thong tu 15 bao cao giao dich",
    "Xu ly khi bao cao bi tra lai",
]

for q in questions:
    for method in ["keyword", "vector", "hybrid"]:
        body = {"query": q, "search_method": method, "top_k": 3}
        r = requests.post(
            "http://localhost:8001/api/v1/hybrid-search/documents",
            json=body,
            timeout=30,
        )
        data = r.json()
        if r.status_code != 200:
            print(f"[{method}] ERROR: {data.get('detail', '')[:100]}")
            continue
        m = data["metrics"]
        print(f"[{method:7}] Q={q[:40]:40} | found={m['total_found']} | time={m['query_time_ms']:.0f}ms")
        for res in data["results"]:
            code = res["document_code"]
            kw   = res["keyword_score"]
            vec  = res["vector_score"]
            comb = res["combined_score"]
            st   = res["effect_status"]
            print(f"  {code:25} kw={kw:.3f} vec={vec:.3f} rrf={comb:.6f} [{st}]")
    print()
