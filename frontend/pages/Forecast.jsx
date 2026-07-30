import { useEffect, useMemo, useState } from "react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import KpiCard from "../components/KpiCard.jsx";
import { getForecast } from "../lib/api.js";

function formatDate(date) {
  return new Date(date).toLocaleDateString("en-US", { month: "short", day: "numeric" });
}

export default function Forecast() {
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    getForecast()
      .then(setData)
      .catch((err) => setError(err.message));
  }, []);

  const chartData = useMemo(() => {
    if (!data || !data.sufficient_data) return [];
    const points = data.history.map((point) => ({
      date: formatDate(point.date),
      actual: point.followers_count,
      projected: null,
    }));
    if (points.length > 0) {
      // Anchor the projected line to the last actual point so the dashed
      // segment visually continues from the solid one instead of gapping.
      points[points.length - 1].projected = points[points.length - 1].actual;
    }
    data.projection.forEach((point) => {
      points.push({ date: formatDate(point.date), actual: null, projected: point.followers_count });
    });
    return points;
  }, [data]);

  const projectedIn14Days = data?.projection?.at(-1)?.followers_count ?? null;
  const delta =
    data?.sufficient_data && projectedIn14Days != null
      ? projectedIn14Days - data.current_followers
      : null;

  if (error) {
    return <p className="text-sm text-red-400">Failed to load Instagram data: {error}</p>;
  }

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h2 className="font-serif text-2xl font-medium text-text">Growth Forecast</h2>
        <p className="mt-1 text-sm text-muted">
          A 14-day follower projection, fit from your stored snapshot history.
        </p>
      </div>

      {data === null ? (
        <p className="text-sm text-muted">Loading forecast…</p>
      ) : !data.sufficient_data ? (
        <div className="rounded-xl border border-border bg-surface p-6 shadow-lg shadow-black/20">
          <p className="text-sm text-text">
            Collecting data — forecast improves as more snapshots are gathered.
          </p>
          {data.current_followers != null && (
            <div className="mt-4 max-w-xs">
              <KpiCard label="Current followers" value={data.current_followers} />
            </div>
          )}
        </div>
      ) : (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <KpiCard label="Current followers" value={data.current_followers} />
            <KpiCard label="Projected in 14 days" value={projectedIn14Days} />
            <KpiCard label="Projected change" value={delta != null ? (delta >= 0 ? `+${delta}` : delta) : "—"} />
          </div>

          <div className="rounded-xl border border-border bg-surface p-6 shadow-lg shadow-black/20 transition-all duration-[180ms] hover:border-accent/30">
            <p className="mb-4 text-sm font-medium text-muted">Followers: historical + projected</p>
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={chartData} margin={{ top: 4, right: 8, left: -16, bottom: 0 }}>
                  <CartesianGrid stroke="#384358" strokeDasharray="3 3" vertical={false} />
                  <XAxis
                    dataKey="date"
                    stroke="#9AA3B8"
                    tick={{ fill: "#9AA3B8", fontSize: 12 }}
                    tickLine={false}
                    axisLine={{ stroke: "#384358" }}
                  />
                  <YAxis
                    stroke="#9AA3B8"
                    tick={{ fill: "#9AA3B8", fontSize: 12 }}
                    tickLine={false}
                    axisLine={false}
                    allowDecimals={false}
                    domain={["auto", "auto"]}
                  />
                  <Tooltip
                    contentStyle={{
                      background: "#242F49",
                      border: "1px solid #384358",
                      borderRadius: 8,
                      color: "#F1EEEA",
                    }}
                    labelStyle={{ color: "#9AA3B8" }}
                  />
                  <Line
                    type="monotone"
                    dataKey="actual"
                    name="Historical"
                    stroke="#F1EEEA"
                    strokeWidth={2}
                    dot={{ r: 3, fill: "#F1EEEA" }}
                    connectNulls={false}
                  />
                  <Line
                    type="monotone"
                    dataKey="projected"
                    name="Projected"
                    stroke="#FFA586"
                    strokeWidth={2}
                    strokeDasharray="6 4"
                    dot={{ r: 3, fill: "#FFA586" }}
                    connectNulls={false}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
