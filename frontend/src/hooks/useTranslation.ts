import { useCallback, useState } from "react";
import { translatePage } from "../api/client";
import type { TranslationResponse } from "../types/api";

export function useTranslation() {
  const [translations, setTranslations] = useState<
    Record<number, TranslationResponse>
  >({});
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const translate = useCallback(
    async (
      documentId: string,
      pageIndex: number,
      sourceLanguage = "auto",
      targetLanguage = "ko",
    ) => {
      setLoading(true);
      setError(null);
      try {
        const result = await translatePage(
          documentId,
          pageIndex,
          sourceLanguage,
          targetLanguage,
        );
        setTranslations((prev) => ({ ...prev, [pageIndex]: result }));
        return result;
      } catch (err) {
        const message =
          err instanceof Error ? err.message : "번역에 실패했습니다.";
        setError(message);
        return null;
      } finally {
        setLoading(false);
      }
    },
    [],
  );

  const clearTranslations = useCallback(() => {
    setTranslations({});
    setError(null);
  }, []);

  return { translations, loading, error, translate, clearTranslations };
}
