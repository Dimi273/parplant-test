import requests
from pathlib import Path
import json

# Configuration
API_BASE_URL = "http://localhost:8003"
JWT_TOKEN = "Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJ0ZXN0LXRlbmFudCIsInR5cGUiOiJ0ZW5hbnQiLCJleHAiOjk5OTk5OTk5OTl9.1234567890"
TENANT_ID = "test-tenant"

# Find the PDF file
pdf_file = Path(__file__).parent / "Phân Tích Toàn Diện Các Hàm Loss trong Survival An.pdf"

print("=" * 70)
print("POLICY DOCUMENT API TEST")
print("=" * 70)

# Test 1: Upload PDF
print("\n[TEST 1] Uploading PDF document...")
try:
    with open(pdf_file, "rb") as f:
        files = {"file": (pdf_file.name, f, "application/pdf")}
        data = {"document_type": "RETURN_POLICY"}
        headers = {"Authorization": JWT_TOKEN, "X-Tenant-ID": TENANT_ID}

        response = requests.post(
            f"{API_BASE_URL}/policy-documents/upload",
            files=files,
            data=data,
            headers=headers,
            timeout=120
        )

        print(f"Status: {response.status_code}")
        if response.status_code == 201:
            result = response.json()
            print("[OK] Upload successful!")
            print(f"Document ID: {result['document_id']}")
            print(f"Filename: {result['filename']}")
            print(f"Total chunks: {result['total_chunks']}")
            print(f"Processing time: {result['processing_time_seconds']:.2f}s")
            document_id = result['document_id']
        else:
            print(f"[FAIL] {response.text}")
            exit(1)
except Exception as e:
    print(f"[ERROR] {e}")
    exit(1)

# Test 2: Search documents
print("\n[TEST 2] Searching policy documents...")
try:
    search_data = {
        "query": "chinh sach doi tra trong bao lau",
        "k": 3,
        "document_type": "RETURN_POLICY"
    }
    headers = {"Authorization": JWT_TOKEN, "X-Tenant-ID": TENANT_ID}

    response = requests.post(
        f"{API_BASE_URL}/policy-documents/search",
        json=search_data,
        headers=headers,
        timeout=60
    )

    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        result = response.json()
        print(f"[OK] Search successful!")
        print(f"Found {result['total_results']} results")
        print(f"Search time: {result['search_time_seconds']:.3f}s")

        for i, r in enumerate(result['results'], 1):
            print(f"\nResult {i}:")
            print(f"  Similarity: {r['similarity_score']:.4f}")
            print(f"  Document: {r['filename']}")
            print(f"  Type: {r['document_type']}")
            print(f"  Chunk {r['chunk_index']}: {r['chunk_text'][:100]}...")
    else:
        print(f"[FAIL] {response.text}")
except Exception as e:
    print(f"[ERROR] {e}")

print("\n" + "=" * 70)
print("Test completed successfully!")
print("=" * 70)
