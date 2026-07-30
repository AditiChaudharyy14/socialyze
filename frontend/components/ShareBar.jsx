export default function ShareBar({ label, percent }) {
  return (
    <div className="flex flex-col gap-1">
      <div className="flex items-center justify-between text-sm">
        <span className="text-text">{label}</span>
        <span className="font-serif text-text">{percent}%</span>
      </div>
      <div className="h-2 w-full overflow-hidden rounded-full bg-white/5">
        <div
          className="h-full rounded-full bg-accent transition-all duration-[180ms]"
          style={{ width: `${percent}%` }}
        />
      </div>
    </div>
  );
}
