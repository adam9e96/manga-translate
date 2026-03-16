import { useState, useCallback } from "react";
import DropZone from "../components/DropZone";
import ImageViewer from "../components/ImageViewer";
import PageNavigator from "../components/PageNavigator";
import TranslationSidebar from "../components/TranslationSidebar";
import { useDocument } from "../hooks/useDocument";
import { useTranslation } from "../hooks/useTranslation";
import s from "./TranslatePage.module.css";

const SOURCE_LANGUAGES = [
  { code: "auto", label: "자동 감지" },
  { code: "ja", label: "日本語" },
  { code: "en", label: "English" },
  { code: "ko", label: "한국어" },
  { code: "zh-CN", label: "中文" },
];

const TARGET_LANGUAGES = [
  { code: "ko", label: "한국어" },
  { code: "en", label: "English" },
  { code: "ja", label: "日本語" },
  { code: "zh-CN", label: "中文" },
];

type ViewMode = "original" | "translated" | "overlay";

const VIEW_MODE_LABELS: Record<ViewMode, string> = {
  original: "원본",
  translated: "번역본",
  overlay: "오버레이",
};

export default function TranslatePage() {
  const { document, loading: uploading, error: uploadError, upload, reset } = useDocument();
  const { translations, loading: translating, error: translateError, translate, clearTranslations } = useTranslation();
  const [pageIndex, setPageIndex] = useState(0);
  const [sourceLang, setSourceLang] = useState("auto");
  const [targetLang, setTargetLang] = useState("ko");
  const [viewMode, setViewMode] = useState<ViewMode>("overlay");

  const handleFile = useCallback(
    async (file: File) => {
      clearTranslations();
      setPageIndex(0);
      await upload(file);
    },
    [upload, clearTranslations],
  );

  const handleTranslate = () => {
    if (!document) return;
    void translate(document.document_id, pageIndex, sourceLang, targetLang);
  };

  const handleNewFile = () => {
    reset();
    clearTranslations();
    setPageIndex(0);
  };

  const currentPage = document?.pages[pageIndex];
  const currentTranslation = translations[pageIndex];
  const regions = currentTranslation?.regions ?? [];
  const translatedImageUrl = currentTranslation?.translated_image_url ?? null;

  // Upload screen
  if (!document) {
    return (
      <div className={s.layout}>
        <header className={s.header}>
          <h1>Web Translate</h1>
        </header>
        <main className={s.main}>
          {uploadError && <div className="error-banner">{uploadError}</div>}
          <DropZone onFile={handleFile} loading={uploading} />
        </main>
      </div>
    );
  }

  // Viewer screen
  return (
    <div className={s.layout}>
      <header className={s.header}>
        <h1>Web Translate</h1>
        <div className={s.headerActions}>
          <span className={s.fileInfo}>{document.file_name}</span>
          <PageNavigator
            current={pageIndex}
            total={document.pages.length}
            onChange={setPageIndex}
          />
          <select
            className="select"
            value={sourceLang}
            onChange={(e) => setSourceLang(e.target.value)}
            title="원본 언어"
          >
            {SOURCE_LANGUAGES.map((l) => (
              <option key={l.code} value={l.code}>
                {l.label}
              </option>
            ))}
          </select>
          <span className={s.langArrow}>&rarr;</span>
          <select
            className="select"
            value={targetLang}
            onChange={(e) => setTargetLang(e.target.value)}
            title="번역 언어"
          >
            {TARGET_LANGUAGES.map((l) => (
              <option key={l.code} value={l.code}>
                {l.label}
              </option>
            ))}
          </select>
          <button
            className="btn btn-primary"
            onClick={handleTranslate}
            disabled={translating}
          >
            {translating ? (
              <>
                <span className="spinner" /> 번역 중
              </>
            ) : (
              "번역"
            )}
          </button>
          <div className={s.viewModeToggle}>
            {(Object.keys(VIEW_MODE_LABELS) as ViewMode[]).map((mode) => (
              <button
                key={mode}
                className={`${s.btnToggle} ${viewMode === mode ? s.btnToggleActive : ""}`}
                onClick={() => setViewMode(mode)}
                disabled={mode === "translated" && !translatedImageUrl}
              >
                {VIEW_MODE_LABELS[mode]}
              </button>
            ))}
          </div>
          <button className="btn btn-secondary" onClick={handleNewFile}>
            새 파일
          </button>
        </div>
      </header>
      <main className={s.main}>
        <div className={s.viewer}>
          <div className={s.viewerCanvas}>
            {currentPage && (
              <ImageViewer
                documentId={document.document_id}
                page={currentPage}
                regions={regions}
                showOverlays={viewMode === "overlay"}
                translatedImageUrl={translatedImageUrl}
                viewMode={viewMode}
              />
            )}
            {translating && (
              <div className={s.loadingOverlay}>
                <div className={s.loadingContent}>
                  <div className="spinner" style={{ width: 32, height: 32 }} />
                  <span>OCR 및 번역 처리 중...</span>
                </div>
              </div>
            )}
          </div>
          <TranslationSidebar
            regions={regions}
            loading={translating}
            error={translateError}
          />
        </div>
      </main>
    </div>
  );
}
