@echo off
echo ============================================
echo Installing Policy Document Dependencies
echo ============================================
echo.

cd /d "d:\Downloads\parlant-platform-main\parlant-platform-main"

echo [1/6] Installing email-validator...
python -m pip install email-validator

echo.
echo [2/6] Installing pgvector...
python -m pip install pgvector

echo.
echo [3/6] Installing pdf2image...
python -m pip install pdf2image

echo.
echo [4/6] Installing sentence-transformers...
python -m pip install sentence-transformers

echo.
echo [5/6] Installing PaddleOCR...
python -m pip install paddleocr

echo.
echo [6/6] Installing PaddlePaddle (CPU version)...
python -m pip install paddlepaddle

echo.
echo ============================================
echo Installation Complete!
echo ============================================
echo.
echo Next steps:
echo 1. Create migration: alembic revision --autogenerate -m "add_policy_document_tables"
echo 2. Apply migration: alembic upgrade head
echo 3. Test: python test_pdf_upload.py
echo.
pause
