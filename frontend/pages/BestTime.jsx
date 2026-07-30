import { Fragment, useEffect, useMemo, useState } from "react";
import { getBestTime } from "../lib/api.js";

const HOUR_TICK_LABELS = {
  0: "12a",
  3: "3a",
  6: "6a",
  9: "9a",
  12: "12p",
  15: "3p",
  18: "6p",
  21: "9p",
};

function intensity(value, max) {
  if (!max || value <= 0) return 0;
  return Math.min(1, value / max);
}

export default function BestTime() {
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    getBestTime()
      .then(setData)
      .catch((err) => setError(err.message));
  }, []);

  const { rows, maxEngagement, hasData } = useMemo(() => {
    if (!data) return { rows: [], maxEngagement: 0, hasData: false };
    const byDay = new Map();
    for (const cell of data.grid) {
      if (!byDay.has(cell.day_index)) {
        byDay.set(cell.day_index, { day: cell.day, day_index: cell.day_index, hours: [] });
      }
      byDay.get(cell.day_index).hours[cell.hour] = cell;
    }
    const rows = [...byDay.values()].sort((a, b) => a.day_index - b.day_index);
    const max = data.grid.reduce((m, cell) => Math.max(m, cell.avg_engagement), 0);
    return { rows, maxEngagement: max, hasData: data.dated_post_count > 0 };
  }, [data]);

  if (error) {
    return <p className="text-sm text-red-400">Failed to load Instagram data: {error}</p>;
  }

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h2 className="font-serif text-2xl font-medium text-text">Best Time to Post</h2>
        <p className="mt-1 text-sm text-muted">
          Average engagement (likes + comments) by day and hour, from your stored post history.
        </p>
      </div>

      {data === null ? (
        <p className="text-sm text-muted">Loading heatmap…</p>
      ) : !hasData ? (
        <div className="rounded-xl border border-border bg-surface p-6 text-sm text-muted shadow-lg shadow-black/20">
          No timestamped posts yet — collect some data first to see your best posting times.
        </div>
      ) : (
        <>
          <div className="rounded-xl border border-border bg-surface p-6 shadow-lg shadow-black/20 transition-all duration-[180ms] hover:border-accent/30">
            <p className="text-sm text-text">
              Your best slot is{" "}
              <span className="font-serif font-medium text-accent">
                {data.best_slot.day}s around {data.best_slot.hour_label}
              </span>
              , averaging {data.best_slot.avg_engagement} engagements across{" "}
              {data.best_slot.post_count} post{data.best_slot.post_count === 1 ? "" : "s"}.
            </p>
          </div>

          <div className="overflow-x-auto rounded-xl border border-border bg-surface p-6 shadow-lg shadow-black/20 transition-all duration-[180ms] hover:border-accent/30">
            <div className="min-w-[760px]">
              <div
                className="grid items-center gap-1"
                style={{ gridTemplateColumns: "44px repeat(24, minmax(0, 1fr))" }}
              >
                <div />
                {Array.from({ length: 24 }, (_, hour) => (
                  <div key={hour} className="pb-1 text-center text-[10px] text-muted">
                    {HOUR_TICK_LABELS[hour] ?? ""}
                  </div>
                ))}
                {rows.map((row) => (
                  <Fragment key={row.day_index}>
                    <div className="pr-2 text-xs font-medium text-muted">{row.day.slice(0, 3)}</div>
                    {Array.from({ length: 24 }, (_, hour) => {
                      const cell = row.hours[hour];
                      const isBest =
                        data.best_slot &&
                        data.best_slot.day_index === row.day_index &&
                        data.best_slot.hour === hour;
                      const alpha = intensity(cell?.avg_engagement ?? 0, maxEngagement);
                      return (
                        <div
                          key={hour}
                          title={`${row.day} ${cell?.hour_label ?? ""} — ${cell?.avg_engagement ?? 0} avg engagement (${cell?.post_count ?? 0} posts)`}
                          className={`aspect-square rounded-sm transition-all duration-[180ms] ${
                            isBest ? "ring-2 ring-accent" : ""
                          }`}
                          style={{
                            backgroundColor:
                              alpha > 0
                                ? `rgba(255, 165, 134, ${0.15 + alpha * 0.75})`
                                : "rgba(255, 255, 255, 0.04)",
                          }}
                        />
                      );
                    })}
                  </Fragment>
                ))}
              </div>
            </div>
            <p className="mt-4 text-xs text-muted">
              Darker cells had more engagement on average. Hover a cell for the exact numbers.
            </p>
          </div>
        </>
      )}
    </div>
  );
}
