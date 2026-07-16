import requests

body = {
    "content": "Ung dung khong dang nhap duoc sau khi cap nhat phien ban moi",
    "top_k": 3
}

r = requests.post(
    "http://localhost:8000/api/v1/semantic-search/complaints",
    json=body,
    timeout=30
)
data = r.json()
print("STATUS:", r.status_code)
print()

for i, res in enumerate(data["results"], 1):
    cid = res["complaint_id"]
    score = res["similarity_score"]
    prod = res["product_name"]
    content = res["complaint_content"][:80]
    resolution = (res.get("resolution_content") or "N/A")[:60]
    print(f"#{i} ID:{cid} | Score:{score:.4f} | {prod}")
    print(f"   Content   : {content}...")
    print(f"   Resolution: {resolution}")
    print()

m = data["metrics"]
print(f"Total time : {m['query_time_ms']} ms")
print(f"Embed time : {m['embedding_time_ms']} ms")
print(f"DB time    : {m['db_query_time_ms']} ms")
print(f"Model      : {m['model_name']}")
print(f"Vector dim : {m['vector_dimension']}")

s = data["suggestion"]
print()
print(f"Suggestion confidence: {s['confidence']}")
print(f"Suggested action     : {(s.get('suggested_action') or 'N/A')[:100]}")
