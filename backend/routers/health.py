"""
헬스체크 라우터.

서버 상태 확인용 경량 엔드포인트를 제공한다.
"""

from __future__ import annotations

from fastapi import APIRouter

router = APIRouter()


@router.get("/")
async def root():
    """루트 경로 — 서버 가동 상태 메시지를 반환한다."""
    return {"message": "Web Translate backend is running."}


@router.get("/api/health")
async def health() -> dict[str, str]:
    """헬스체크 엔드포인트 — 모니터링 도구에서 사용한다."""
    return {"status": "ok"}
