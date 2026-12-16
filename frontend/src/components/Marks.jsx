// Examiner's pen marks: a green tick, a red cross, or a grey dash for "not marked yet".
export function Mark({ ok, className = "h-5 w-5" }) {
  if (ok === null || ok === undefined) {
    return (
      <span className={`inline-flex items-center justify-center text-ink-faint ${className}`}>
        <span aria-hidden="true">–</span>
        <span className="sr-only">not marked yet</span>
      </span>
    );
  }
  return (
    <svg viewBox="0 0 24 24" className={`shrink-0 ${className}`} role="img" aria-label={ok ? "correct" : "wrong"}>
      {ok ? (
        <path d="M3.5 13.2l5.3 5.4L20.8 4.6" fill="none" stroke="var(--color-tick)" strokeWidth="2.8"
          strokeLinecap="round" strokeLinejoin="round" />
      ) : (
        <path d="M5 5.5l13.6 13M18.8 5.2L5.4 18.9" fill="none" stroke="var(--color-pen)" strokeWidth="2.8"
          strokeLinecap="round" />
      )}
    </svg>
  );
}

// A grade with a hand-drawn red ring round it, drawn once when the page loads.
export function Circled({ children, delay = 0 }) {
  return (
    <span className="relative inline-block px-2.5 py-1 sm:px-4">
      {children}
      <svg
        className="pen-circle pointer-events-none absolute"
        style={{ left: "-4%", top: "-10%", width: "108%", height: "120%" }}
        viewBox="0 0 180 80"
        preserveAspectRatio="none"
        aria-hidden="true"
      >
        <path
          pathLength="1"
          style={{ animationDelay: `${delay}ms` }}
          d="M128 9C92 2 37 6 15 25 0 39 6 62 37 71c32 9 94 8 122-6 22-11 22-34 4-47C148 7 118 3 92 6"
        />
      </svg>
    </span>
  );
}
