"""
문서 라우터.

문서 업로드, 페이지 이미지 조회, 페이지 번역 등
문서 관련 API 엔드포인트를 제공한다.
"""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from PIL import Image

from models.schemas import (
    BoundingBox,
    DocumentOpenResponse,
    PageSummary,
    TranslationRegion,
    TranslationResponse,
)
from services.document_store import DocumentStore
from services.inpainting_service import InpaintingService
from services.ocr_service import OCRService
from services.translation_service import TranslationService
from services.typesetting_service import TypesettingService

router = APIRouter(prefix="/api/documents")

# ---------------------------------------------------------------------------
# 서비스 인스턴스 (앱 수명 동안 유지)
# ---------------------------------------------------------------------------
_document_store: DocumentStore | None = None
_ocr_service: OCRService | None = None
_translation_service: TranslationService | None = None
_inpainting_service: InpaintingService | None = None
_typesetting_service: TypesettingService | None = None


def init_services(
    document_store: DocumentStore,
    ocr_service: OCRService,
    translation_service: TranslationService,
    inpainting_service: InpaintingService,
    typesetting_service: TypesettingService,
) -> None:
    """main.py 에서 서비스 인스턴스를 주입받는다."""
    global _document_store, _ocr_service, _translation_service
    global _inpainting_service, _typesetting_service
    _document_store = document_store
    _ocr_service = ocr_service
    _translation_service = translation_service
    _inpainting_service = inpainting_service
    _typesetting_service = typesetting_service


# ---------------------------------------------------------------------------
# 엔드포인트
# ---------------------------------------------------------------------------


@router.post("", response_model=DocumentOpenResponse)
async def open_document(file: UploadFile = File(...)) -> DocumentOpenResponse:
    """파일(이미지 또는 CBZ)을 업로드하여 문서를 생성한다."""
    assert _document_store is not None

    try:
        document = await _document_store.save_upload(file)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return DocumentOpenResponse(
        document_id=document.document_id,
        file_name=document.file_name,
        media_type=document.media_type,
        pages=[
            PageSummary(
                index=page.index,
                name=page.name,
                width=page.width,
                height=page.height,
                image_url=f"/api/documents/{document.document_id}/pages/{page.index}/image",
            )
            for page in document.pages
        ],
    )


@router.get("/{document_id}/pages/{page_index}/image")
async def get_document_page_image(document_id: str, page_index: int) -> FileResponse:
    """특정 페이지의 이미지 파일을 반환한다."""
    assert _document_store is not None

    try:
        document = _document_store.get_document(document_id)
        page = document.pages[page_index]
    except (FileNotFoundError, IndexError) as exc:
        raise HTTPException(status_code=404, detail="Page not found.") from exc

    return FileResponse(page.path)


@router.post(
    "/{document_id}/pages/{page_index}/translate",
    response_model=TranslationResponse,
)
async def translate_page(
    document_id: str,
    page_index: int,
    source_language: str = Query(default="auto"),
    target_language: str = Query(default="ko"),
) -> TranslationResponse:
    """페이지 이미지에 OCR을 실행한 뒤 각 영역을 번역하고, 번역 이미지를 생성한다.

    처리 흐름:
        1. document_id / page_index 로 페이지 이미지를 조회
        2. OCR 서비스로 텍스트 영역 추출
        3. 각 영역을 번역 서비스로 번역
        4. 인페인팅으로 원본 텍스트 제거
        5. 식자(타이프세팅)로 번역 텍스트 렌더링
        6. 결과 이미지 저장 및 URL 포함하여 반환
    """
    assert _document_store is not None
    assert _ocr_service is not None
    assert _translation_service is not None
    assert _inpainting_service is not None
    assert _typesetting_service is not None

    try:
        document = _document_store.get_document(document_id)
        page = document.pages[page_index]
    except (FileNotFoundError, IndexError) as exc:
        raise HTTPException(status_code=404, detail="Page not found.") from exc

    try:
        regions = _ocr_service.extract_regions(page.path)

        # 모든 텍스트를 한 번에 배치 번역
        translations = _translation_service.translate_batch(
            [r.text for r in regions],
            target_language,
            source_language=source_language if source_language != "auto" else None,
        )

        # 번역 이미지 생성 (인페인팅 + 식자)
        translated_image_url: str | None = None
        if regions:
            pil_img = Image.open(page.path).convert("RGB")

            # 인페인팅: 원본 텍스트 제거
            inpainted = _inpainting_service.inpaint(pil_img, regions)

            # 식자: 번역 텍스트 렌더링
            typeset = _typesetting_service.typeset(inpainted, regions, translations)

            # 번역 이미지 저장
            translated_path = _get_translated_image_path(
                document.directory, page_index, target_language
            )
            translated_path.parent.mkdir(parents=True, exist_ok=True)
            typeset.save(str(translated_path), quality=95)

            translated_image_url = (
                f"/api/documents/{document_id}/pages/{page_index}"
                f"/translated-image?target_language={target_language}"
            )

        translated_regions = [
            TranslationRegion(
                text=region.text,
                translated_text=translation.translated_text,
                source_language=translation.detected_language,
                confidence=region.confidence,
                box=BoundingBox(
                    x=region.x,
                    y=region.y,
                    width=region.width,
                    height=region.height,
                ),
            )
            for region, translation in zip(regions, translations)
        ]
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return TranslationResponse(
        document_id=document.document_id,
        page_index=page_index,
        target_language=target_language,
        regions=translated_regions,
        translated_image_url=translated_image_url,
    )


@router.get("/{document_id}/pages/{page_index}/translated-image")
async def get_translated_image(
    document_id: str,
    page_index: int,
    target_language: str = Query(default="ko"),
) -> FileResponse:
    """번역이 완료된 이미지 파일을 반환한다."""
    assert _document_store is not None

    try:
        document = _document_store.get_document(document_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Document not found.") from exc

    translated_path = _get_translated_image_path(
        document.directory, page_index, target_language
    )

    if not translated_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Translated image not found. Run translation first.",
        )

    return FileResponse(translated_path)


# ---------------------------------------------------------------------------
# 유틸리티
# ---------------------------------------------------------------------------


def _get_translated_image_path(
    doc_dir: Path, page_index: int, target_language: str
) -> Path:
    """번역 이미지 저장 경로를 반환한다."""
    return doc_dir / "translated" / f"page_{page_index}_{target_language}.png"
