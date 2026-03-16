"""
web-translate 백엔드 진입점.

FastAPI 앱을 생성하고, 미들웨어를 등록하며,
각 라우터와 서비스를 조립하는 역할만 담당한다.
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import APP_NAME, DOCUMENTS_DIR, FRONTEND_ORIGINS
from routers import documents as documents_router
from routers import health as health_router
from services.document_store import DocumentStore
from services.inpainting_service import InpaintingService
from services.ocr_service import OCRService
from services.translation_service import TranslationService
from services.typesetting_service import TypesettingService

# ---------------------------------------------------------------------------
# 앱 생성 및 CORS 설정
# ---------------------------------------------------------------------------
app = FastAPI(title=APP_NAME)

app.add_middleware(
    CORSMiddleware,
    allow_origins=FRONTEND_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# 서비스 인스턴스 생성 및 라우터 주입
# ---------------------------------------------------------------------------
document_store = DocumentStore(DOCUMENTS_DIR)
ocr_service = OCRService()
translation_service = TranslationService()
inpainting_service = InpaintingService()
typesetting_service = TypesettingService()

documents_router.init_services(
    document_store,
    ocr_service,
    translation_service,
    inpainting_service,
    typesetting_service,
)

# ---------------------------------------------------------------------------
# 라우터 등록
# ---------------------------------------------------------------------------
app.include_router(health_router.router)
app.include_router(documents_router.router)
