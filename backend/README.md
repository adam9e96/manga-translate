# Backend

FastAPI 기반 만화/웹툰 번역 백엔드. 이미지 또는 CBZ 파일을 받아 **OCR → 번역 → 인페인팅 → 식자** 파이프라인을 수행합니다.

## 기술 스택

| 패키지 | 버전 | 역할 |
|--------|------|------|
| Python | 3.13 | 런타임 |
| FastAPI | ≥0.135 | REST API 프레임워크 |
| Uvicorn | ≥0.41 | ASGI 서버 |
| manga-ocr | ≥0.1.14 | 만화 특화 OCR (ViT+BERT seq2seq) |
| opencv-python-headless | ≥4.10 | 텍스트 영역 감지 + TELEA 인페인팅 |
| deep-translator | ≥1.11 | Google Translate 기반 번역 |
| Pillow | ≥11.1 | 식자(타이프세팅) |
| scipy | ≥1.14 | 이미지 처리 보조 |

## 실행

```bash
cd backend
uv sync
uv run uvicorn main:app --reload --port 8000
```

서버: `http://localhost:8000`

## 환경 변수

| 변수 | 타입 | 기본값 | 설명 |
|------|------|--------|------|
| `OCR_MANGA_OCR_MODEL` | string | `kha-white/manga-ocr-base` | Hugging Face 모델 경로 |
| `OCR_MANGA_OCR_FORCE_CPU` | bool | `false` | GPU 비활성화, CPU 전용 모드 |
| `OCR_BUBBLE_THRESH` | int | `200` | 말풍선 감지 밝기 임계값 (0–255) |
| `OCR_TEXT_THRESH` | int | `100` | 텍스트 픽셀 감지 밝기 임계값 (0–255) |
| `OCR_MIN_AREA` | int | `400` | 텍스트 영역 최소 면적 (px²) |
| `OCR_MAX_AREA_RATIO` | float | `0.10` | 텍스트 영역 최대 비율 (영역/전체 이미지) |

## API 엔드포인트

| Method | Endpoint | 설명 |
|--------|----------|------|
| `GET` | `/` | 서버 상태 확인 |
| `GET` | `/api/health` | 헬스 체크 |
| `POST` | `/api/documents` | 파일 업로드 (`multipart/form-data`, `file` 필드) |
| `GET` | `/api/documents/{document_id}/pages/{page_index}/image` | 원본 페이지 이미지 조회 |
| `POST` | `/api/documents/{document_id}/pages/{page_index}/translate?source_language=auto&target_language=ko` | 페이지 번역 실행 |
| `GET` | `/api/documents/{document_id}/pages/{page_index}/translated-image?target_language=ko` | 번역된 이미지 조회 |

## 프로젝트 구조

```
backend/
├── main.py                    # FastAPI 앱, CORS, 라우터 등록
├── config.py                  # 설정 상수
├── pyproject.toml             # Python 의존성
├── models/
│   ├── domain.py              # 도메인 모델 (Document, Page, OcrRegion 등)
│   └── schemas.py             # Pydantic API 스키마
├── routers/
│   ├── health.py              # 헬스 체크 라우터
│   └── documents.py           # 문서 업로드/번역 라우터
└── services/
    ├── document_store.py      # 문서 저장/관리, CBZ 추출
    ├── ocr_service.py         # OpenCV 텍스트 감지 + manga-ocr 인식
    ├── translation_service.py # deep-translator Google Translate 번역
    ├── inpainting_service.py  # OpenCV TELEA 인페인팅
    └── typesetting_service.py # Pillow 텍스트 렌더링
```

## 사용 흐름

1. 파일 업로드 → `document_id`와 페이지 목록 수신
2. 원본 페이지 이미지 조회
3. 번역 API 호출 → OCR 결과 + 번역 텍스트 + 번역 이미지 URL 수신
4. 번역된 이미지 조회
