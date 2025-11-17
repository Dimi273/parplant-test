"""Quick test script for policy document feature - no external dependencies."""

import sys
import os
from pathlib import Path

# Fix Windows encoding
if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "services" / "crm-service" / "src"))
sys.path.insert(0, str(Path(__file__).parent / "packages" / "parlant-platform-common" / "src"))

def test_text_chunker():
    """Test TextChunker without external dependencies."""
    print("\n=== Testing TextChunker ===")

    try:
        from crm_service.utils.text_chunker import TextChunker

        chunker = TextChunker(chunk_size=100, chunk_overlap=20)
        print(f"[OK] TextChunker initialized: chunk_size={chunker.chunk_size}, overlap={chunker.chunk_overlap}")

        # Test with sample Vietnamese text
        sample_text = """
        Chính sách đổi trả hàng: Khách hàng có thể đổi trả hàng trong vòng 30 ngày kể từ ngày mua.
        Điều kiện đổi trả: Sản phẩm phải còn nguyên vẹn, chưa qua sử dụng, còn đầy đủ tem mác và hóa đơn.
        Quy trình đổi trả: Liên hệ tổng đài 1900-xxxx để được hỗ trợ hoặc mang sản phẩm đến cửa hàng gần nhất.
        Chi phí vận chuyển: Miễn phí đổi trả nếu sản phẩm lỗi do nhà sản xuất.
        """

        chunks = chunker.chunk_text(sample_text.strip())
        print(f"✓ Created {len(chunks)} chunks from text of {len(sample_text)} characters")

        for i, chunk in enumerate(chunks[:3]):  # Show first 3 chunks
            print(f"\n  Chunk {i}:")
            print(f"    Text: {chunk['chunk_text'][:60]}...")
            print(f"    Length: {len(chunk['chunk_text'])} chars")
            print(f"    Range: {chunk['char_start']}-{chunk['char_end']}")

        # Test statistics
        stats = chunker.get_chunk_statistics(chunks)
        print(f"\n✓ Statistics:")
        print(f"    Total chunks: {stats['total_chunks']}")
        print(f"    Avg chunk size: {stats['avg_chunk_size']:.1f}")
        print(f"    Min/Max: {stats['min_chunk_size']}/{stats['max_chunk_size']}")

        return True

    except Exception as e:
        print(f"✗ TextChunker test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_config():
    """Test configuration constants."""
    print("\n=== Testing Configuration ===")

    try:
        from crm_service.config import (
            CHUNK_SIZE,
            CHUNK_OVERLAP,
            PDF_UPLOAD_DIR,
            MAX_PDF_FILE_SIZE_MB,
            POLICY_EMBEDDING_MODEL_NAME,
            POLICY_DOCUMENT_TYPES,
        )

        print(f"✓ CHUNK_SIZE: {CHUNK_SIZE}")
        print(f"✓ CHUNK_OVERLAP: {CHUNK_OVERLAP}")
        print(f"✓ PDF_UPLOAD_DIR: {PDF_UPLOAD_DIR}")
        print(f"✓ MAX_PDF_FILE_SIZE_MB: {MAX_PDF_FILE_SIZE_MB}")
        print(f"✓ POLICY_EMBEDDING_MODEL_NAME: {POLICY_EMBEDDING_MODEL_NAME}")
        print(f"✓ POLICY_DOCUMENT_TYPES: {', '.join(POLICY_DOCUMENT_TYPES)}")

        return True

    except Exception as e:
        print(f"✗ Config test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_schemas():
    """Test Pydantic schemas."""
    print("\n=== Testing Pydantic Schemas ===")

    try:
        from crm_service.schemas import (
            PolicyDocumentSearchRequest,
            PolicyDocumentSearchResult,
            PolicyDocumentSearchResponse,
        )
        from uuid import uuid4

        # Test search request
        request = PolicyDocumentSearchRequest(
            query="chính sách đổi trả hàng",
            k=5,
            document_type="RETURN_POLICY"
        )
        print(f"✓ PolicyDocumentSearchRequest created:")
        print(f"    Query: {request.query}")
        print(f"    K: {request.k}")
        print(f"    Type: {request.document_type}")

        # Test search result
        result = PolicyDocumentSearchResult(
            document_id=uuid4(),
            filename="test.pdf",
            document_type="RETURN_POLICY",
            chunk_text="Khách hàng có thể đổi trả trong 30 ngày...",
            chunk_index=0,
            similarity_score=0.95,
            metadata={"page_number": 1}
        )
        print(f"✓ PolicyDocumentSearchResult created:")
        print(f"    Filename: {result.filename}")
        print(f"    Similarity: {result.similarity_score}")

        # Test search response
        response = PolicyDocumentSearchResponse(
            results=[result],
            query=request.query,
            total_results=1
        )
        print(f"✓ PolicyDocumentSearchResponse created:")
        print(f"    Total results: {response.total_results}")

        return True

    except Exception as e:
        print(f"✗ Schema test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_models_structure():
    """Test database models can be imported."""
    print("\n=== Testing Database Models ===")

    try:
        from parlant_platform_common.database.models.policy_document import (
            PolicyDocument,
            PolicyDocumentChunk,
        )

        print(f"✓ PolicyDocument model imported")
        print(f"    Table name: {PolicyDocument.__tablename__}")

        print(f"✓ PolicyDocumentChunk model imported")
        print(f"    Table name: {PolicyDocumentChunk.__tablename__}")

        # Check fields
        pd_fields = [col.name for col in PolicyDocument.__table__.columns]
        print(f"✓ PolicyDocument fields: {', '.join(pd_fields[:8])}...")

        pdc_fields = [col.name for col in PolicyDocumentChunk.__table__.columns]
        print(f"✓ PolicyDocumentChunk fields: {', '.join(pdc_fields[:8])}...")

        return True

    except Exception as e:
        print(f"✗ Models test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run all tests."""
    print("=" * 70)
    print("POLICY DOCUMENT FEATURE - QUICK TEST")
    print("=" * 70)

    results = {
        "Configuration": test_config(),
        "Pydantic Schemas": test_schemas(),
        "Database Models": test_models_structure(),
        "TextChunker": test_text_chunker(),
    }

    print("\n" + "=" * 70)
    print("TEST SUMMARY")
    print("=" * 70)

    for name, passed in results.items():
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"{status} - {name}")

    total = len(results)
    passed = sum(results.values())

    print(f"\nResult: {passed}/{total} tests passed")

    if passed == total:
        print("\n🎉 All basic tests passed! Ready to install dependencies and test full integration.")
    else:
        print("\n⚠️  Some tests failed. Please fix errors before proceeding.")

    return passed == total


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
