"""
API 요청·응답 스키마.

FastAPI 엔드포인트의 입출력 직렬화에 사용되는 Pydantic 모델을 정의한다.
프론트엔드와의 계약(contract)에 해당하므로 필드 변경 시 주의가 필요하다.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class BoundingBox(BaseModel):
    """이미지 위의 사각형 영역 좌표."""

    x: float
    y: float
    width: float
    height: float


class PageSummary(BaseModel):
    """페이지 요약 정보 (문서 업로드 응답에 포함)."""

    index: int
    name: str
    width: int
    height: int
    image_url: str


class DocumentOpenResponse(BaseModel):
    """문서 업로드 성공 시 반환되는 응답."""

    document_id: str
    file_name: str
    media_type: str
    pages: list[PageSummary]


class TranslationRegion(BaseModel):
    """OCR + 번역이 완료된 하나의 텍스트 영역."""

    text: str
    translated_text: str
    source_language: str
    confidence: float = Field(ge=0.0, le=1.0)
    box: BoundingBox


class TranslationResponse(BaseModel):
    """페이지 번역 API의 전체 응답."""

    document_id: str
    page_index: int
    target_language: str
    regions: list[TranslationRegion]
    translated_image_url: str | None = None
