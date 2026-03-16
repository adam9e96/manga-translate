# Manga Translate

로컬 만화/웹툰 번역 웹 애플리케이션.
이미지 또는 CBZ 파일을 업로드하면 **OCR → 번역 → 인페인팅 → 식자**를 자동으로 수행하여 번역된 이미지를 생성합니다.

---

## 기술 스택

### Backend

| 패키지 | 버전 | 역할 |
|--------|------|------|
| Python | 3.13 | 런타임 |
| FastAPI | ≥0.135 | REST API 프레임워크 |
| Uvicorn | ≥0.41 | ASGI 서버 |
| manga-ocr | ≥0.1.14 | 만화 특화 OCR (kha-white/manga-ocr-base, ViT+BERT seq2seq) |
| opencv-python-headless | ≥4.10 | 텍스트 영역 감지 + 인페인팅 |
| deep-translator | ≥1.11 | Google Translate 무료 번역 |
| Pillow | ≥11.1 | 식자(타이프세팅) |
| scipy | ≥1.14 | 이미지 처리 보조 |

### Frontend

| 패키지 | 버전 | 역할 |
|--------|------|------|
| React | 19 | UI 프레임워크 |
| TypeScript | ~5.9 | 타입 시스템 |
| Vite | 8 | 빌드 도구 / 개발 서버 |
| Axios | ^1.13 | HTTP 클라이언트 |
| React Router | ^7.13 | 클라이언트 라우팅 |
| CSS Modules | — | 컴포넌트 스코프 스타일링 |

---

## 처리 파이프라인

```
Upload ──▶ Text Detection ──▶ OCR ──▶ Translation ──▶ Inpainting ──▶ Typesetting
 (1)          (2)             (3)        (4)             (5)            (6)
```

### 1. Upload

이미지(`.jpg`, `.jpeg`, `.png`, `.webp`) 또는 `.cbz` 파일을 업로드합니다.
CBZ의 경우 내부 이미지를 추출하여 페이지 목록을 생성합니다.

### 2. Text Detection (OpenCV 형태학 연산)

1. 그레이스케일 변환 후 **밝기 임계값**(`OCR_BUBBLE_THRESH`, 기본 200)으로 말풍선 마스크 생성
2. Morphology Close로 마스크 내부 구멍 제거
3. 말풍선 내 **어두운 픽셀**(`OCR_TEXT_THRESH`, 기본 100) 추출 → Morphology Opening으로 노이즈 제거
4. 가로/세로 커널 분리 팽창으로 인접 문자 연결
5. Contour 추출 → **면적**(`OCR_MIN_AREA`), **면적 비율**(`OCR_MAX_AREA_RATIO`), 종횡비 필터
6. 인접 박스 병합 → 최종 텍스트 영역 목록 출력

### 3. OCR (manga-ocr)

- ViT 인코더 + BERT 디코더 기반 seq2seq 모델
- 각 텍스트 영역을 크롭하여 개별 인식
- 후처리: CJK 문자 검증, 반복 패턴 필터, 노이즈 정규식 필터

### 4. Translation (Google Translate)

- `deep-translator`의 `GoogleTranslator` 사용
- 배치 번역: 여러 텍스트를 `\n\n` 구분자로 결합하여 한 번에 요청
- `source_language` / `target_language` 수동 지정 가능 (기본: auto → ko)

### 5. Inpainting (OpenCV TELEA)

1. 텍스트 영역 내 어두운 픽셀만 선택하여 마스크 생성
2. 마스크 팽창으로 경계 포함
3. `cv2.inpaint`(TELEA 알고리즘)로 텍스트 제거 및 배경 복원

### 6. Typesetting (Pillow ImageDraw)

1. **폰트 탐색**: OS별 CJK 폰트 자동 탐색 (Windows: Malgun Gothic, macOS: AppleSDGothicNeo, Linux: NotoSansCJK)
2. **폰트 크기 최적화**: 이진 탐색으로 텍스트 영역에 맞는 최대 폰트 크기 계산
3. **렌더링**: 자동 줄바꿈 + 중앙 정렬로 번역 텍스트 배치

---

## 환경 변수

`ocr_service.py`에서 텍스트 감지 파라미터를 환경 변수로 튜닝할 수 있습니다.

| 변수 | 타입 | 기본값 | 설명 |
|------|------|--------|------|
| `OCR_MANGA_OCR_MODEL` | string | `kha-white/manga-ocr-base` | Hugging Face 모델 경로 |
| `OCR_MANGA_OCR_FORCE_CPU` | bool | `false` | GPU 비활성화, CPU 전용 모드 |
| `OCR_BUBBLE_THRESH` | int | `200` | 말풍선 감지 밝기 임계값 (0–255) |
| `OCR_TEXT_THRESH` | int | `100` | 텍스트 픽셀 감지 밝기 임계값 (0–255) |
| `OCR_MIN_AREA` | int | `400` | 텍스트 영역 최소 면적 (px²) |
| `OCR_MAX_AREA_RATIO` | float | `0.10` | 텍스트 영역 최대 비율 (영역/전체 이미지) |

---

## 실행 방법

### Backend

```bash
cd backend
uv sync
uv run uvicorn main:app --reload --port 8000
```

서버: `http://localhost:8000`

### Frontend

```bash
cd frontend
npm install
npm run dev
```

브라우저: `http://localhost:5173`

---

## API 엔드포인트

| Method | Endpoint | 설명 |
|--------|----------|------|
| `GET` | `/` | 서버 상태 확인 |
| `GET` | `/api/health` | 헬스 체크 |
| `POST` | `/api/documents` | 파일 업로드 (이미지 또는 CBZ). `multipart/form-data`로 `file` 필드 전송 |
| `GET` | `/api/documents/{document_id}/pages/{page_index}/image` | 원본 페이지 이미지 조회 |
| `POST` | `/api/documents/{document_id}/pages/{page_index}/translate?source_language=auto&target_language=ko` | 페이지 번역 실행 (OCR → 번역 → 인페인팅 → 식자) |
| `GET` | `/api/documents/{document_id}/pages/{page_index}/translated-image?target_language=ko` | 번역된 이미지 조회 |

---

## 프로젝트 구조

```
web-translate/
├── backend/
│   ├── main.py                  # FastAPI 앱 생성, CORS, 라우터 등록
│   ├── config.py                # 설정 상수 (앱 이름, 디렉토리, CORS 오리진)
│   ├── pyproject.toml           # Python 의존성
│   ├── models/
│   │   ├── domain.py            # 도메인 모델 (Document, Page, TextRegion 등)
│   │   └── schemas.py           # API 요청/응답 스키마
│   ├── routers/
│   │   ├── health.py            # 헬스 체크 라우터
│   │   └── documents.py         # 문서 업로드/번역 라우터
│   └── services/
│       ├── document_store.py    # 문서 저장/관리
│       ├── ocr_service.py       # 텍스트 감지 + OCR
│       ├── translation_service.py  # 번역
│       ├── inpainting_service.py   # 텍스트 제거 (인페인팅)
│       └── typesetting_service.py  # 번역 텍스트 렌더링 (식자)
└── frontend/
    ├── package.json
    ├── vite.config.ts
    └── src/
        ├── main.tsx             # React 엔트리포인트
        ├── App.tsx              # 라우팅 설정
        ├── api/client.ts        # Axios API 클라이언트
        ├── types/api.ts         # API 타입 정의
        ├── pages/
        │   └── TranslatePage.tsx # 메인 번역 페이지
        ├── components/
        │   ├── DropZone.tsx      # 파일 드래그앤드롭 업로드
        │   ├── ImageViewer.tsx   # 이미지 뷰어
        │   ├── PageNavigator.tsx # 페이지 탐색
        │   └── TranslationSidebar.tsx  # 번역 결과 사이드바
        └── hooks/
            ├── useDocument.ts   # 문서 상태 관리
            ├── useDragDrop.ts   # 드래그앤드롭 로직
            └── useTranslation.ts # 번역 상태 관리
```

---

## 한계점 & 알려진 이슈

### OCR 정확도
- `manga-ocr`는 **일본어 만화에 특화**되어 있어, 영어/한국어 만화의 인식률이 낮습니다.

### 텍스트 감지
- 밝기 기반 말풍선 감지 방식이므로 **어두운 배경의 말풍선**, 효과음(SFX), 프레임 밖 텍스트는 감지하지 못합니다.

### 번역 품질
- LLM을 사용하지 않으므로 **문맥 기반 번역이 불가능**합니다. 의역이나 자연스러운 표현에 한계가 있습니다.
- Google Translate 무료 API 기반이므로 만화 특유의 구어체/슬랭 번역이 부정확할 수 있습니다.
- 대량 요청 시 Google Translate에서 **요청이 차단**될 수 있습니다.

### 인페인팅
- OpenCV TELEA는 단순 보간 알고리즘이므로, 복잡한 배경 위 텍스트 제거 시 **아티팩트가 발생**할 수 있습니다.

### 식자
- **세로쓰기 미지원** — 가로쓰기만 렌더링합니다.
- 폰트 스타일이 단일(고딕체)이며, 굵기/기울기 변화가 없습니다.

---

## 의의

이 프로젝트는 만화 번역의 전체 파이프라인(텍스트 감지 → OCR → 번역 → 인페인팅 → 식자)을 **로컬 환경에서 end-to-end로 자동화**해보는데 의의가 있습니다.

- **파이프라인 설계 학습**: 이미지 처리, OCR, 기계번역, 텍스트 렌더링 등 서로 다른 도메인의 기술을 하나의 흐름으로 연결하는 과정을 경험
- **무료·오프라인 구성**: 외부 유료 API 없이 manga-ocr(로컬 모델) + Google Translate(무료) + OpenCV로 동작하는 경량 파이프라인 구현
- **웹 기반 인터페이스**: FastAPI + React SPA 구조로 업로드부터 결과 확인까지 브라우저에서 완결

### 현실적 한계

솔직히 말해, **현재 구조로 복잡한 만화를 제대로 번역하기는 어렵습니다.**

- 밝기 기반 텍스트 감지는 단순한 흰 말풍선에서만 동작하며, 효과음·배경 텍스트·어두운 말풍선은 놓칩니다.
- Google Translate는 만화 특유의 구어체·슬랭·문맥 의존적 표현을 제대로 처리하지 못합니다.
- OpenCV TELEA 인페인팅은 복잡한 배경 위 텍스트를 깔끔하게 지우지 못합니다.
- 단일 고딕체 가로쓰기만 지원하므로 원작의 타이포그래피를 재현할 수 없습니다.

결과적으로 **품질 면에서 숙련된 손번역에 비할 수 없으며**, 이 프로젝트는 "완성된 번역 도구"보다는 **파이프라인 프로토타입**에 가깝습니다.

---

## 향후 확장 방향

### LLM 기반 번역 (Gemini / ChatGPT API / Claude)

현재 Google Translate의 가장 큰 한계는 **문맥을 고려하지 못한다**는 점입니다. LLM API를 도입하면:

- **문맥 기반 번역**: 앞뒤 대사, 캐릭터 관계, 장면 분위기를 고려한 자연스러운 번역
- **구어체·슬랭 처리**: 만화 특유의 비격식 표현을 타겟 언어에 맞게 의역
- **번역 일관성**: 캐릭터 이름·고유명사·말투를 시스템 프롬프트로 통일
- **멀티모달 활용**: 이미지 자체를 LLM에 전달하여 OCR + 번역을 한 번에 수행 (별도 OCR 모델 불필요)

```
기존:  텍스트 감지 → manga-ocr → Google Translate → 인페인팅 → 식자
확장:  이미지 → Gemini/GPT Vision (OCR + 번역 동시) → 인페인팅 → 식자
```

### 기타 확장 가능성

- **AI 인페인팅**: OpenCV TELEA 대신 LaMa 등 딥러닝 기반 인페인팅 모델 적용
- **세로쓰기 지원**: 일본어 만화의 세로쓰기 렌더링
- **폰트 다양화**: 장면·캐릭터에 따른 폰트 스타일 변경
- **배치 처리**: 전체 CBZ를 한 번에 번역하여 번역된 CBZ로 내보내기
- **번역 메모리**: 반복 등장하는 표현의 번역을 캐싱하여 일관성 확보
