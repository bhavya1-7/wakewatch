// macOS-style notification banners (top right).
export default function Toasts({ toasts }) {
  return (
    <div className="toasts" aria-live="polite">
      {toasts.map((t) => (
        <div key={t.id} className={`toast glass ${t.kind}`}>
          <i />
          <span>{t.message}</span>
        </div>
      ))}
    </div>
  );
}
