# Frontend

React + TypeScript 기반 만화/웹툰 번역 웹 클라이언트.

## 기술 스택

| 패키지 | 버전 | 역할 |
|--------|------|------|
| React | 19 | UI 프레임워크 |
| TypeScript | ~5.9 | 타입 시스템 |
| Vite | 8 | 빌드 도구 / 개발 서버 |
| Axios | ^1.13 | HTTP 클라이언트 |
| React Router | ^7.13 | 클라이언트 라우팅 |
| CSS Modules | — | 컴포넌트 스코프 스타일링 |

## 실행

```bash
cd frontend
npm install
npm run dev
```

브라우저: `http://localhost:5173`

개발 서버에서 `/api` 요청은 `http://127.0.0.1:8000`으로 프록시됩니다.

## 주요 기능

- **파일 업로드**: 드래그 앤 드롭 또는 클릭으로 이미지(PNG/JPG/JPEG/WebP) 및 CBZ 파일 업로드
- **페이지 탐색**: 멀티 페이지 문서(CBZ) 탐색
- **번역 실행**: 소스/타겟 언어 선택 후 원클릭 번역
- **뷰 모드**: 원본 / 번역본 / 오버레이(원본 위 번역 텍스트 표시) 전환
- **번역 사이드바**: 감지된 텍스트 영역별 원문·번역문·언어·신뢰도 표시

## 프로젝트 구조

```
frontend/src/
├── main.tsx                   # React 엔트리포인트
├── App.tsx                    # 루트 컴포넌트
├── api/
│   └── client.ts              # Axios API 클라이언트
├── types/
│   └── api.ts                 # API 타입 정의
├── pages/
│   ├── TranslatePage.tsx      # 메인 번역 페이지
│   └── TranslatePage.module.css
├── components/
│   ├── DropZone.tsx           # 파일 드래그앤드롭 업로드
│   ├── ImageViewer.tsx        # 이미지 뷰어 + 오버레이
│   ├── PageNavigator.tsx      # 페이지 탐색 컨트롤
│   └── TranslationSidebar.tsx # 번역 결과 사이드바
├── hooks/
│   ├── useDocument.ts         # 문서 상태 관리
│   ├── useDragDrop.ts         # 드래그앤드롭 로직
│   └── useTranslation.ts     # 번역 상태 관리
└── styles/
    └── global.css             # 전역 스타일
```

## 스크립트

| 명령어 | 설명 |
|--------|------|
| `npm run dev` | 개발 서버 실행 (HMR) |
| `npm run build` | TypeScript 빌드 + Vite 프로덕션 빌드 |
| `npm run lint` | ESLint 실행 |
| `npm run preview` | 프로덕션 빌드 미리보기 |
