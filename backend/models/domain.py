"""
내부 도메인 모델.

API 스키마와 분리된 순수 데이터 클래스로,
서비스 계층 간 데이터를 주고받을 때 사용한다.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass
class StoredPage:
    """문서 내 단일 페이지 정보."""

    index: int
    name: str
    path: Path
    width: int
    height: int


@dataclass
class StoredDocument:
    """저장된 문서 전체 정보 (메타데이터 + 페이지 목록)."""

    document_id: str
    file_name: str
    media_type: str
    directory: Path
    pages: list[StoredPage]


@dataclass
class OcrRegion:
    """OCR 엔진이 감지한 하나의 텍스트 영역."""

    text: str
    confidence: float
    x: float
    y: float
    width: float
    height: float


@dataclass
class TranslationResult:
    """번역 엔진의 단일 번역 결과."""

    translated_text: str
    detected_language: str
