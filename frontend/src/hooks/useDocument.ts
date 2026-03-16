import { useCallback, useState } from "react";
import { uploadDocument } from "../api/client";
import type { DocumentOpenResponse } from "../types/api";

export function useDocument() {
  const [document, setDocument] = useState<DocumentOpenResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const upload = useCallback(async (file: File) => {
    setLoading(true);
    setError(null);
    try {
      const doc = await uploadDocument(file);
      setDocument(doc);
      return doc;
    } catch (err) {
      const message =
        err instanceof Error ? err.message : "파일 업로드에 실패했습니다.";
      setError(message);
      return null;
    } finally {
      setLoading(false);
    }
  }, []);

  const reset = useCallback(() => {
    setDocument(null);
    setError(null);
  }, []);

  return { document, loading, error, upload, reset };
}
