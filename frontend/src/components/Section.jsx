// One block of the sheet: heading in the left margin, content to the right of the margin rule.
export default function Section({ id, title, note, children }) {
  return (
    <section
      aria-labelledby={title ? id : undefined}
      className="grid gap-x-10 gap-y-4 border-t border-rule px-5 py-9 sm:px-8 md:grid-cols-[9rem_minmax(0,1fr)] md:px-10"
    >
      <div className="md:pt-1 md:text-right">
        {title && (
          <h2 id={id} className="text-lg font-semibold leading-snug">
            {title}
          </h2>
        )}
        {note && <p className="mt-1 text-sm leading-snug text-ink-soft">{note}</p>}
      </div>
      <div className="min-w-0">{children}</div>
    </section>
  );
}
