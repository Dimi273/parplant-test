"""Test real PDF upload to API endpoint."""

import requests
import json
from pathlib import Path

# Configuration
API_BASE_URL = "http://localhost:8003"
PDF_FILE_PATH = Path(__file__).parent / "Phân Tích Toàn Diện Các Hàm Loss trong Survival An.pdf"

# Mock JWT token (for testing - in production use real auth)
TENANT_ID = "test-tenant-001"
JWT_TOKEN = "Bearer mock-jwt-token-here"  # Replace with real token

print("=" * 70)
print("POLICY DOCUMENT - REAL API TEST")
print("=" * 70)

# Check if PDF exists
if not PDF_FILE_PATH.exists():
    print(f"\n[ERROR] PDF file not found: {PDF_FILE_PATH}")
    print("Please make sure the PDF file exists in the project directory.")
    exit(1)

file_size_mb = PDF_FILE_PATH.stat().st_size / (1024 * 1024)
print(f"\n[INFO] PDF file found: {PDF_FILE_PATH.name}")
print(f"[INFO] File size: {file_size_mb:.2f} MB")

# Check if API is running
print(f"\n[1] Checking if CRM service is running at {API_BASE_URL}...")
try:
    response = requests.get(f"{API_BASE_URL}/health", timeout=5)
    if response.status_code == 200:
        print(f"[OK] CRM service is running: {response.json()}")
    else:
        print(f"[WARN] Service returned status {response.status_code}")
except requests.exceptions.RequestException as e:
    print(f"[ERROR] Cannot connect to CRM service: {e}")
    print("\nPlease start the service:")
    print("  docker-compose up crm-service")
    exit(1)

# Test upload
print(f"\n[2] Uploading PDF to API...")
print(f"    Endpoint: POST {API_BASE_URL}/policy-documents/upload")
print(f"    Document type: RETURN_POLICY")

try:
    with open(PDF_FILE_PATH, "rb") as pdf_file:
        files = {
            "file": (PDF_FILE_PATH.name, pdf_file, "application/pdf")
        }
        data = {
            "document_type": "RETURN_POLICY"
        }
        headers = {
            "Authorization": JWT_TOKEN,
            "X-Tenant-ID": TENANT_ID
        }

        response = requests.post(
            f"{API_BASE_URL}/policy-documents/upload",
            files=files,
            data=data,
            headers=headers,
            timeout=120  # OCR may take time
        )

        if response.status_code == 201:
            result = response.json()
            print("\n[SUCCESS] PDF uploaded successfully!")
            print(f"\nResponse:")
            print(json.dumps(result, indent=2, ensure_ascii=False))

            document_id = result["document_id"]
            total_chunks = result["total_chunks"]

            # Test search
            print(f"\n[3] Testing search with uploaded document...")
            search_data = {
                "query": "chính sách đổi trả trong bao lâu?",
                "k": 3,
                "document_type": "RETURN_POLICY"
            }

            search_response = requests.post(
                f"{API_BASE_URL}/policy-documents/search",
                json=search_data,
                headers=headers,
                timeout=30
            )

            if search_response.status_code == 200:
                search_results = search_response.json()
                print("\n[SUCCESS] Search completed!")
                print(f"\nQuery: {search_results['query']}")
                print(f"Total results: {search_results['total_results']}")

                if search_results["results"]:
                    print("\nTop results:")
                    for i, res in enumerate(search_results["results"][:3], 1):
                        print(f"\n  [{i}] Similarity: {res['similarity_score']:.3f}")
                        print(f"      Chunk {res['chunk_index']}: {res['chunk_text'][:100]}...")
                else:
                    print("\n[INFO] No results found. The document may not match the query.")

            else:
                print(f"[WARN] Search returned status {search_response.status_code}")
                print(f"Response: {search_response.text}")

            # Test list
            print(f"\n[4] Listing all documents...")
            list_response = requests.get(
                f"{API_BASE_URL}/policy-documents/",
                headers=headers,
                timeout=10
            )

            if list_response.status_code == 200:
                list_data = list_response.json()
                print(f"\n[SUCCESS] Found {list_data['total']} document(s)")
                for doc in list_data["documents"]:
                    print(f"  - {doc['filename']}: {doc['total_chunks']} chunks")

        elif response.status_code == 401:
            print("\n[ERROR] Authentication failed")
            print("Please update JWT_TOKEN in the script with a valid token")
            print("\nTo generate a token, use:")
            print("  python scripts/generate_test_jwt.py")

        else:
            print(f"\n[ERROR] Upload failed with status {response.status_code}")
            print(f"Response: {response.text}")

except requests.exceptions.Timeout:
    print("\n[ERROR] Request timed out")
    print("OCR processing may take longer for large PDFs.")
    print("Try with a smaller PDF file first.")

except Exception as e:
    print(f"\n[ERROR] Unexpected error: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 70)
print("TEST COMPLETED")
print("=" * 70)
