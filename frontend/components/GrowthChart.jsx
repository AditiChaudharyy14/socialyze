import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from "recharts";

export default function GrowthChart({ data = [] }) {
  return (
    <div className="rounded-xl border border-border bg-surface p-6 shadow-lg shadow-black/20 transition-all duration-[180ms] hover:border-accent/30">
      <p className="mb-4 text-sm font-medium text-muted">Engagement (recent posts)</p>
      <div className="h-72">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={data} margin={{ top: 4, right: 8, left: -16, bottom: 0 }}>
            <defs>
              <linearGradient id="engagementFill" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#FFA586" stopOpacity={0.35} />
                <stop offset="100%" stopColor="#FFA586" stopOpacity={0} />
              </linearGradient>
            </defs>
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
            <Area
              type="monotone"
              dataKey="engagement"
              stroke="#FFA586"
              strokeWidth={2}
              fill="url(#engagementFill)"
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
