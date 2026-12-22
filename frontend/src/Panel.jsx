export default function Panel({ title, children }) {
  return (
    <section className="rounded-2xl border border-sage-200 bg-paper p-5 sm:p-6">
      <h2 className="font-display text-2xl font-semibold text-forest">{title}</h2>
      {children}
    </section>
  )
}
