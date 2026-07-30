import { useEffect, useState } from "react";
import InsightCard from "../components/InsightCard.jsx";
import { getInsights } from "../lib/api.js";

export default function AiInsights() {
  const [insights, setInsights] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    getInsights()
      .then((data) => setInsights(data ?? []))
      .catch((err) => setError(err.message));
  }, []);

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h2 className="font-serif text-2xl font-medium text-text">AI Insights</h2>
        <p className="mt-1 text-sm text-muted">
          Rule-based recommendations derived from your stored post metrics — no external AI, just
          the numbers.
        </p>
      </div>

      {error ? (
        <p className="text-sm text-red-400">Failed to load insights: {error}</p>
      ) : insights === null ? (
        <p className="text-sm text-muted">Analyzing post performance…</p>
      ) : insights.length === 0 ? (
        <p className="text-sm text-muted">No insights yet — collect some post data first.</p>
      ) : (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
          {insights.map((insight, index) => (
            <InsightCard
              key={index}
              title={insight.title}
              detail={insight.detail}
              metric={insight.metric}
            />
          ))}
        </div>
      )}
    </div>
  );
}
