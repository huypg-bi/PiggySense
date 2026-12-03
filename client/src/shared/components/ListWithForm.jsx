/** Existing records on the left, the add form on the right; stacked on narrow screens. */
export function ListWithForm({ formTitle, list, form }) {
  return (
    <div className="grid items-start gap-6 lg:grid-cols-[minmax(0,1.4fr)_minmax(0,1fr)]">
      <div className="min-w-0">{list}</div>
      <section className="min-w-0 rounded-lg border p-4">
        <h3 className="mb-3 text-sm font-semibold">{formTitle}</h3>
        {form}
      </section>
    </div>
  )
}
