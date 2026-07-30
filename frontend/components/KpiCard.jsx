export default function KpiCard({ label, value }) {
  return (
    <div className="rounded-xl border border-border bg-surface p-6 shadow-lg shadow-black/20 transition-all duration-[180ms] hover:border-accent/40 hover:shadow-black/30">
      <p className="text-sm font-medium text-muted">{label}</p>
      <p className="mt-2 font-serif text-3xl font-medium text-text">{value ?? "—"}</p>
    </div>
  );
}
