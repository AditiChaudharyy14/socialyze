import { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  LabelList,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { getMlInsights, postMlTrain } from "../lib/api.js";

// Cool-blue counterpart to the app's warm peach accent, used only here as
// the diverging pair for SHAP contributions (peach = pushes engagement up,
// blue = pushes it down). Chosen to sit clearly apart from the peach accent
// and from the red already used for form errors elsewhere in the app.
const NEGATIVE_COLOR = "#3987E5";

const GLASS_CARD =
  "rounded-xl border border-border bg-surface/60 p-6 shadow-lg shadow-black/20 backdrop-blur-xl transition-all duration-[180ms] hover:border-accent/30";

function formatSigned(value) {
  const rounded = Math.round(value * 10) / 10;
  return rounded > 0 ? `+${rounded}` : `${rounded}`;
}

function formatTimestamp(value) {
  if (!value) return "an unknown time";
  return new Date(value).toLocaleString("en-US", {
    weekday: "short",
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
}

function ContributionRow({ contribution, maxAbs }) {
  const { label, shap_value: value } = contribution;
  const pct = maxAbs > 0 ? (Math.abs(value) / maxAbs) * 100 : 0;
  const isPositive = value >= 0;

  return (
    <div className="grid grid-cols-[minmax(0,120px)_1fr_56px] items-center gap-3 sm:grid-cols-[160px_1fr_56px]">
      <span className="truncate text-xs text-muted" title={label}>
        {label}
      </span>
      <div className="relative flex h-5 items-center">
        <div className="absolute inset-y-0 left-1/2 w-px -translate-x-1/2 bg-border" />
        <div className="flex h-4 w-full">
          <div className="flex flex-1 justify-end">
            {!isPositive && (
              <div
                className="h-4 rounded-l"
                style={{ width: `${pct}%`, backgroundColor: NEGATIVE_COLOR }}
              />
            )}
          </div>
          <div className="flex flex-1 justify-start">
            {isPositive && (
              <div
                className="h-4 rounded-r bg-accent"
                style={{ width: `${pct}%` }}
              />
            )}
          </div>
        </div>
      </div>
      <span className="text-right text-xs font-medium tabular-nums text-text">
        {formatSigned(value)}
      </span>
    </div>
  );
}

export default function Predictions() {
  const [insights, setInsights] = useState(null);
  const [metrics, setMetrics] = useState(null);
  const [training, setTraining] = useState(false);
  const [error, setError] = useState(null);
  const [loadedOnce, setLoadedOnce] = useState(false);

  useEffect(() => {
    getMlInsights()
      .then(setInsights)
      .catch(() => {
        // No model trained yet (or a fetch hiccup) - stay in the empty
        // state and let the user train one, rather than surfacing an
        // error for what's an expected first-visit condition.
      })
      .finally(() => setLoadedOnce(true));
  }, []);

  async function handleTrain() {
    setTraining(true);
    setError(null);
    try {
      const trainedMetrics = await postMlTrain();
      setMetrics(trainedMetrics);
      setInsights(await getMlInsights());
    } catch (err) {
      setError(err.message);
    } finally {
      setTraining(false);
    }
  }

  // Backend already returns feature_importance sorted by mean_abs_shap
  // descending, and recharts renders the first data item at the TOP for a
  // vertical bar chart - so using it as-is puts the biggest driver on top.
  const chartData = insights ? insights.feature_importance : [];

  const maxAbsContribution = insights
    ? Math.max(...insights.top_post.contributions.map((c) => Math.abs(c.shap_value)), 0.001)
    : 0;

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h2 className="font-serif text-2xl font-medium text-text">Predictions</h2>
        <p className="mt-1 text-sm text-muted">
          A model trained on your own post history predicts engagement before you post, and SHAP
          explains exactly why.
        </p>
      </div>

      <div className={GLASS_CARD}>
        <h3 className="font-serif text-lg font-medium text-text">How this works</h3>
        <div className="mt-3 flex flex-col gap-3 text-sm leading-relaxed text-muted">
          <p>
            <span className="font-medium text-text">The model.</span> A Random Forest —
            hundreds of decision trees, each trained on a random slice of your posts, whose
            predictions are averaged. It's used here because engagement doesn't move in a
            straight line with these inputs (a later posting hour isn't simply "better"), and it
            plugs directly into SHAP's exact tree explainer.
          </p>
          <p>
            <span className="font-medium text-text">The features.</span> Six things known before
            a post goes out: format (image / video / carousel), caption length, hashtag count,
            posting hour, day of week, and whether it's a weekend. The target is total engagement
            (likes + comments).
          </p>
          <p>
            <span className="font-medium text-text">SHAP.</span> For every post, the model's
            prediction decomposes exactly into a base value (its average prediction across all
            your posts) plus one signed contribution per feature. A positive contribution pushed
            that post's predicted engagement up; negative pushed it down. Averaging the size of
            those contributions (ignoring sign) across every post ranks which features matter
            most overall — that's the chart below. Looking at one post's contributions explains
            that specific prediction — that's the breakdown further down.
          </p>
        </div>
      </div>

      <div className={GLASS_CARD}>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 className="font-serif text-lg font-medium text-text">Train the model</h3>
            <p className="mt-1 text-xs text-muted">
              Retrains on every timestamped post currently stored, then recomputes SHAP.
            </p>
          </div>
          <button
            type="button"
            onClick={handleTrain}
            disabled={training}
            className="rounded-lg bg-accent px-4 py-2 text-sm font-medium text-bg transition-opacity duration-[180ms] hover:opacity-90 disabled:opacity-50"
          >
            {training ? "Training…" : "Train model"}
          </button>
        </div>

        {error && <p className="mt-3 text-sm text-red-400">{error}</p>}

        {metrics && (
          <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
            <div className="rounded-lg border border-border bg-bg/40 p-3">
              <p className="text-xs text-muted">Posts used</p>
              <p className="mt-1 font-serif text-lg font-medium text-text">{metrics.n_posts}</p>
            </div>
            <div className="rounded-lg border border-border bg-bg/40 p-3">
              <p className="text-xs text-muted">R²{metrics.evaluation === "in_sample" ? " (in-sample)" : ""}</p>
              <p className="mt-1 font-serif text-lg font-medium text-text">
                {metrics.r2 != null ? metrics.r2.toFixed(2) : "—"}
              </p>
            </div>
            <div className="rounded-lg border border-border bg-bg/40 p-3">
              <p className="text-xs text-muted">Mean abs. error</p>
              <p className="mt-1 font-serif text-lg font-medium text-text">
                {metrics.mae.toFixed(1)}
              </p>
            </div>
            <div className="rounded-lg border border-border bg-bg/40 p-3">
              <p className="text-xs text-muted">Evaluated on</p>
              <p className="mt-1 font-serif text-lg font-medium text-text">
                {metrics.evaluation === "holdout" ? "Held-out data" : "Training data"}
              </p>
            </div>
          </div>
        )}
        {metrics?.low_confidence && (
          <p className="mt-3 text-xs text-muted">
            Fewer than 10 posts, so metrics are computed in-sample (no held-out test set) —
            treat R² as optimistic. Collect more posts and retrain for a trustworthy score.
          </p>
        )}
        {metrics?.evaluation === "holdout" && metrics.r2 != null && metrics.r2 < 0 && (
          <p className="mt-3 text-xs text-muted">
            R² below zero means the held-out predictions did worse than just guessing the
            average engagement — normal with only {metrics.n_posts} posts and a small test
            split. It's a sign to collect more data, not a broken model.
          </p>
        )}
      </div>

      {!insights ? (
        loadedOnce && (
          <div className={GLASS_CARD}>
            <p className="text-sm text-muted">
              No model trained yet — click "Train model" above to get started.
            </p>
          </div>
        )
      ) : (
        <>
          {insights.low_confidence && !metrics && (
            <div className={GLASS_CARD}>
              <p className="text-sm text-text">
                Trained on only {insights.n_posts} post{insights.n_posts === 1 ? "" : "s"} —
                confidence is low. Retrain as you collect more.
              </p>
            </div>
          )}

          <div className={GLASS_CARD}>
            <h3 className="font-serif text-lg font-medium text-text">
              What drives engagement most
            </h3>
            <p className="mt-1 text-xs text-muted">
              Mean absolute SHAP value per feature, across every stored post — longer bars moved
              predictions further, in either direction.
            </p>
            <div className="mt-4" style={{ height: chartData.length * 40 + 20 }}>
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={chartData}
                  layout="vertical"
                  margin={{ top: 4, right: 36, left: 8, bottom: 0 }}
                >
                  <CartesianGrid stroke="#384358" strokeDasharray="3 3" horizontal={false} />
                  <XAxis
                    type="number"
                    stroke="#9AA3B8"
                    tick={{ fill: "#9AA3B8", fontSize: 11 }}
                    tickLine={false}
                    axisLine={{ stroke: "#384358" }}
                  />
                  <YAxis
                    type="category"
                    dataKey="label"
                    width={160}
                    stroke="#9AA3B8"
                    tick={{ fill: "#9AA3B8", fontSize: 12 }}
                    tickLine={false}
                    axisLine={false}
                  />
                  <Tooltip
                    formatter={(value) => [Number(value).toFixed(2), "Mean |SHAP|"]}
                    contentStyle={{
                      background: "#242F49",
                      border: "1px solid #384358",
                      borderRadius: 8,
                      color: "#F1EEEA",
                    }}
                    labelStyle={{ color: "#9AA3B8" }}
                    cursor={{ fill: "rgba(255, 165, 134, 0.06)" }}
                  />
                  <Bar dataKey="mean_abs_shap" fill="#FFA586" radius={[0, 4, 4, 0]} barSize={18} isAnimationActive={false}>
                    <LabelList
                      dataKey="mean_abs_shap"
                      position="right"
                      formatter={(value) => Number(value).toFixed(1)}
                      fill="#9AA3B8"
                      fontSize={11}
                    />
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className={GLASS_CARD}>
            <h3 className="font-serif text-lg font-medium text-text">Why your top post worked</h3>
            <p className="mt-1 text-sm text-text">
              Your best post ({(insights.top_post.media_type || "unlabeled").toLowerCase()}),
              posted {formatTimestamp(insights.top_post.timestamp)}, earned{" "}
              <span className="font-serif font-medium text-accent">
                {insights.top_post.engagement}
              </span>{" "}
              engagements. The model's average prediction across all your posts is{" "}
              {insights.top_post.base_value.toFixed(1)} — here's what pushed this one to{" "}
              {insights.top_post.predicted_engagement.toFixed(1)}:
            </p>

            <div className="mt-5 flex items-center gap-4 text-xs text-muted">
              <span className="flex items-center gap-1.5">
                <span className="h-2.5 w-2.5 rounded-full bg-accent" /> Increases engagement
              </span>
              <span className="flex items-center gap-1.5">
                <span className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: NEGATIVE_COLOR }} />
                Decreases engagement
              </span>
            </div>

            <div className="mt-4 flex flex-col gap-2.5">
              {insights.top_post.contributions.map((contribution) => (
                <ContributionRow
                  key={contribution.feature}
                  contribution={contribution}
                  maxAbs={maxAbsContribution}
                />
              ))}
            </div>

            {insights.top_post.caption_preview && (
              <p className="mt-5 border-t border-border pt-4 text-xs text-faint">
                Caption: "{insights.top_post.caption_preview}
                {insights.top_post.caption_preview.length >= 140 ? "…" : ""}"
              </p>
            )}
          </div>
        </>
      )}
    </div>
  );
}
