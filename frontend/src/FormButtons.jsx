export default function FormButtons({ saving, error, label, onClose, children }) {
  return (
    <>
      {error && (
        <p role="alert" className="mt-4 rounded-lg bg-clay-soft px-3 py-2 text-clay">
          {error}
        </p>
      )}
      <div className="mt-6 flex flex-wrap justify-end gap-3">
        {children}
        <button type="button" className="button-quiet" onClick={onClose}>
          Cancel
        </button>
        <button type="submit" className="button-main" disabled={saving}>
          {saving ? 'Saving…' : label}
        </button>
      </div>
    </>
  )
}
