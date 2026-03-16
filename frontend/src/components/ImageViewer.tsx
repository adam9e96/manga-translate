import { useRef, useState, useEffect, useCallback } from "react";
import { getPageImageUrl } from "../api/client";
import type { TranslationRegion, PageSummary } from "../types/api";
import s from "./ImageViewer.module.css";

type ViewMode = "original" | "translated" | "overlay";

interface ImageViewerProps {
  documentId: string;
  page: PageSummary;
  regions: TranslationRegion[];
  showOverlays: boolean;
  translatedImageUrl: string | null;
  viewMode: ViewMode;
}

export default function ImageViewer({
  documentId,
  page,
  regions,
  showOverlays,
  translatedImageUrl,
  viewMode,
}: ImageViewerProps) {
  const imgRef = useRef<HTMLImageElement>(null);
  const [scale, setScale] = useState(1);

  const computeScale = useCallback(() => {
    const img = imgRef.current;
    if (!img || !page.width) return;
    const rendered = img.getBoundingClientRect().width;
    setScale(rendered / page.width);
  }, [page.width]);

  useEffect(() => {
    computeScale();
    window.addEventListener("resize", computeScale);
    return () => window.removeEventListener("resize", computeScale);
  }, [computeScale]);

  const originalUrl = getPageImageUrl(documentId, page.index);

  if (viewMode === "translated" && translatedImageUrl) {
    return (
      <div className={s.container}>
        <img
          ref={imgRef}
          src={translatedImageUrl}
          alt={`${page.name} (translated)`}
          onLoad={computeScale}
          draggable={false}
        />
      </div>
    );
  }

  return (
    <div className={s.container}>
      <img
        ref={imgRef}
        src={originalUrl}
        alt={page.name}
        onLoad={computeScale}
        draggable={false}
      />
      {viewMode === "overlay" &&
        showOverlays &&
        regions.map((r, i) => (
          <div
            key={i}
            className={s.overlay}
            title={`${r.text}\n→ ${r.translated_text}`}
            style={{
              left: r.box.x * scale,
              top: r.box.y * scale,
              width: r.box.width * scale,
              height: r.box.height * scale,
              fontSize: Math.max(10, Math.min(16, r.box.height * scale * 0.4)),
            }}
          >
            {r.translated_text}
          </div>
        ))}
    </div>
  );
}
