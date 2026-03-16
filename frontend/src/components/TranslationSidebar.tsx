import type { TranslationRegion } from "../types/api";
import s from "./TranslationSidebar.module.css";

interface TranslationSidebarProps {
  regions: TranslationRegion[];
  loading: boolean;
  error: string | null;
}

export default function TranslationSidebar({
  regions,
  loading,
  error,
}: TranslationSidebarProps) {
  return (
    <aside className={s.sidebar}>
      <div className={s.header}>
        <h2>번역 결과</h2>
        {regions.length > 0 && (
          <span className={s.count}>{regions.length}개 영역</span>
        )}
      </div>
      <div className={s.body}>
        {error && <div className="error-banner">{error}</div>}
        {loading && (
          <div className={s.empty}>
            <div className="spinner" />
            <p>번역 중...</p>
          </div>
        )}
        {!loading && regions.length === 0 && !error && (
          <div className={s.empty}>
            <p>번역 버튼을 클릭하면<br />결과가 여기에 표시됩니다.</p>
          </div>
        )}
        {regions.map((r, i) => (
          <div key={i} className={s.card}>
            <div className={s.cardOriginal}>{r.text}</div>
            <div className={s.cardTranslated}>{r.translated_text}</div>
            <div className={s.cardMeta}>
              <span>{r.source_language.toUpperCase()}</span>
              <span>신뢰도 {Math.round(r.confidence * 100)}%</span>
            </div>
          </div>
        ))}
      </div>
    </aside>
  );
}
