import s from "./PageNavigator.module.css";

interface PageNavigatorProps {
  current: number;
  total: number;
  onChange: (index: number) => void;
}

export default function PageNavigator({
  current,
  total,
  onChange,
}: PageNavigatorProps) {
  if (total <= 1) return null;

  return (
    <div className={s.nav}>
      <button
        className="btn btn-secondary btn-icon"
        disabled={current === 0}
        onClick={() => onChange(current - 1)}
      >
        &#9664;
      </button>
      <span className={s.info}>
        {current + 1} / {total}
      </span>
      <button
        className="btn btn-secondary btn-icon"
        disabled={current === total - 1}
        onClick={() => onChange(current + 1)}
      >
        &#9654;
      </button>
    </div>
  );
}
