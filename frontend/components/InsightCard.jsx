function SparkleIcon() {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      className="h-5 w-5 text-accent"
      aria-hidden="true"
    >
      <path
        d="M11 2.5c.2 2.9 1 4.9 2.4 6.3 1.4 1.4 3.4 2.2 6.3 2.4-2.9.2-4.9 1-6.3 2.4-1.4 1.4-2.2 3.4-2.4 6.3-.2-2.9-1-4.9-2.4-6.3-1.4-1.4-3.4-2.2-6.3-2.4 2.9-.2 4.9-1 6.3-2.4 1.4-1.4 2.2-3.4 2.4-6.3Z"
        fill="currentColor"
      />
      <path
        d="M19 2.5c.08 1 .38 1.72.87 2.21.49.49 1.21.79 2.21.87-1 .08-1.72.38-2.21.87-.49.49-.79 1.21-.87 2.21-.08-1-.38-1.72-.87-2.21-.49-.49-1.21-.79-2.21-.87 1-.08 1.72-.38 2.21-.87.49-.49.79-1.21.87-2.21Z"
        fill="currentColor"
      />
    </svg>
  );
}

export default function InsightCard({ title, detail, metric }) {
  return (
    <div className="flex gap-4 rounded-xl border border-border bg-surface p-6 shadow-lg shadow-black/20 transition-all duration-[180ms] hover:border-accent/40 hover:shadow-black/30">
      <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full border border-accent/30 bg-accent/10">
        <SparkleIcon />
      </div>
      <div className="flex flex-col gap-2">
        <h3 className="font-serif text-lg font-medium text-text">{title}</h3>
        <p className="text-sm leading-relaxed text-muted">{detail}</p>
        {metric ? (
          <span className="mt-1 inline-flex w-fit items-center rounded-full border border-accent/30 bg-accent/10 px-3 py-1 text-xs font-medium text-accent">
            {metric}
          </span>
        ) : null}
      </div>
    </div>
  );
}
