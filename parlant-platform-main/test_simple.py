"""Simple test for policy document feature."""

import sys
import os
from pathlib import Path

# Add paths
sys.path.insert(0, str(Path(__file__).parent / "services" / "crm-service" / "src"))
sys.path.insert(0, str(Path(__file__).parent / "packages" / "parlant-platform-common" / "src"))

print("=" * 70)
print("POLICY DOCUMENT FEATURE - SIMPLE TEST")
print("=" * 70)

# Test 1: Config
print("\n[1] Testing Configuration...")
try:
    from crm_service.config import CHUNK_SIZE, CHUNK_OVERLAP, POLICY_DOCUMENT_TYPES
    print(f"  CHUNK_SIZE: {CHUNK_SIZE}")
    print(f"  CHUNK_OVERLAP: {CHUNK_OVERLAP}")
    print(f"  POLICY_TYPES: {POLICY_DOCUMENT_TYPES}")
    print("  [PASS] Config loaded successfully")
except Exception as e:
    print(f"  [FAIL] Config error: {e}")

# Test 2: Schemas
print("\n[2] Testing Pydantic Schemas...")
try:
    from crm_service.schemas import PolicyDocumentSearchRequest
    request = PolicyDocumentSearchRequest(
        query="test query",
        k=5
    )
    print(f"  Created request: query='{request.query}', k={request.k}")
    print("  [PASS] Schemas work correctly")
except Exception as e:
    print(f"  [FAIL] Schema error: {e}")

# Test 3: Database Models
print("\n[3] Testing Database Models...")
try:
    from parlant_platform_common.database.models.policy_document import PolicyDocument, PolicyDocumentChunk
    print(f"  PolicyDocument table: {PolicyDocument.__tablename__}")
    print(f"  PolicyDocumentChunk table: {PolicyDocumentChunk.__tablename__}")
    print("  [PASS] Models imported successfully")
except Exception as e:
    print(f"  [FAIL] Models error: {e}")

# Test 4: TextChunker
print("\n[4] Testing TextChunker...")
try:
    from crm_service.utils.text_chunker import TextChunker

    chunker = TextChunker(chunk_size=100, chunk_overlap=20)

    sample_text = """Chinh sach doi tra hang: Khach hang co the doi tra hang trong vong 30 ngay.
    Dieu kien doi tra: San pham phai con nguyen ven. Quy trinh: Lien he tong dai 1900."""

    chunks = chunker.chunk_text(sample_text.strip())

    print(f"  Input text length: {len(sample_text)} chars")
    print(f"  Created {len(chunks)} chunks")
    print(f"  First chunk: {chunks[0]['chunk_text'][:50]}...")

    stats = chunker.get_chunk_statistics(chunks)
    print(f"  Avg chunk size: {stats['avg_chunk_size']:.1f} chars")
    print("  [PASS] TextChunker works correctly")
except Exception as e:
    print(f"  [FAIL] TextChunker error: {e}")
    import traceback
    traceback.print_exc()

# Test 5: Check PDF file
print("\n[5] Checking PDF File...")
pdf_path = Path(__file__).parent / "Phân Tích Toàn Diện Các Hàm Loss trong Survival An.pdf"
if pdf_path.exists():
    size_mb = pdf_path.stat().st_size / (1024 * 1024)
    print(f"  PDF found: {pdf_path.name}")
    print(f"  File size: {size_mb:.2f} MB")
    print("  [PASS] PDF file exists")
else:
    print(f"  [WARN] PDF file not found at: {pdf_path}")

print("\n" + "=" * 70)
print("BASIC TESTS COMPLETED")
print("=" * 70)
print("\nNext steps:")
print("1. Install dependencies: cd d:/Downloads/parlant-platform-main/parlant-platform-main && pip install paddleocr paddlepaddle pdf2image sentence-transformers pgvector")
print("2. Create migration: alembic revision --autogenerate -m 'add_policy_document_tables'")
print("3. Run migration: alembic upgrade head")
print("4. Start services: docker-compose up")
