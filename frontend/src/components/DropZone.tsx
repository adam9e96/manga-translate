import { useRef } from "react";
import { useDragDrop } from "../hooks/useDragDrop";
import s from "./DropZone.module.css";

const ACCEPT = ".png,.jpg,.jpeg,.webp,.cbz";

interface DropZoneProps {
  onFile: (file: File) => void;
  loading: boolean;
}

export default function DropZone({ onFile, loading }: DropZoneProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const { isDragging, dragProps } = useDragDrop(onFile);

  const handleClick = () => inputRef.current?.click();

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) onFile(file);
  };

  return (
    <div className={s.root} {...dragProps} onClick={handleClick}>
      <input
        ref={inputRef}
        type="file"
        accept={ACCEPT}
        onChange={handleChange}
        hidden
      />
      <div className={`${s.area} ${isDragging ? s.dragging : ""}`}>
        {loading ? (
          <>
            <div className="spinner" style={{ width: 36, height: 36 }} />
            <p className={s.title} style={{ marginTop: 16 }}>
              업로드 중...
            </p>
          </>
        ) : (
          <>
            <div className={s.icon}>&#128444;</div>
            <p className={s.title}>
              파일을 드래그하거나 클릭하여 업로드
            </p>
            <p className={s.desc}>
              이미지 또는 CBZ 파일을 업로드하면 텍스트를 감지하고 번역합니다.
            </p>
            <div className={s.formats}>
              <span>PNG</span>
              <span>JPG</span>
              <span>WebP</span>
              <span>CBZ</span>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
