import { useEffect, useMemo, useState } from "react";
import ShareBar from "../components/ShareBar.jsx";
import { getAudience } from "../lib/api.js";

const GENDER_LABELS = { F: "Women", M: "Men", U: "Unspecified" };

const SECTIONS = [
  {
    key: "gender",
    title: "Gender split",
    note: "follower_demographics, breakdown=gender",
    labelFor: (key) => GENDER_LABELS[key] ?? key,
  },
  {
    key: "age",
    title: "Age ranges",
    note: "follower_demographics, breakdown=age",
    labelFor: (key) => key,
  },
  {
    key: "city",
    title: "Top cities",
    note: "follower_demographics, breakdown=city — share of all reported cities",
    labelFor: (key) => key,
    limit: 5,
  },
  {
    key: "country",
    title: "Top countries",
    note: "follower_demographics, breakdown=country — share of all reported countries",
    labelFor: (key) => key,
    limit: 5,
  },
];

function withShare(items) {
  const total = items.reduce((sum, item) => sum + (item.value ?? 0), 0);
  return [...items]
    .sort((a, b) => (b.value ?? 0) - (a.value ?? 0))
    .map((item) => ({
      ...item,
      percent: total > 0 ? Math.round((item.value / total) * 1000) / 10 : 0,
    }));
}

export default function Audience() {
  const [audience, setAudience] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    getAudience()
      .then((data) => setAudience(data ?? {}))
      .catch((err) => setError(err.message));
  }, []);

  const sections = useMemo(() => {
    if (!audience) return [];
    return SECTIONS.map((section) => {
      const items = withShare(audience[section.key] ?? []).map((item) => ({
        ...item,
        label: section.labelFor(item.key),
      }));
      return {
        ...section,
        items: section.limit ? items.slice(0, section.limit) : items,
      };
    });
  }, [audience]);

  const hasData = sections.some((section) => section.items.length > 0);

  if (error) {
    return <p className="text-sm text-red-400">Failed to load Instagram data: {error}</p>;
  }

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h2 className="font-serif text-2xl font-medium text-text">Audience</h2>
        <p className="mt-1 text-sm text-muted">
          Who follows you, from Instagram's follower_demographics insight.
        </p>
      </div>

      {audience === null ? (
        <p className="text-sm text-muted">Loading audience data…</p>
      ) : !hasData ? (
        <div className="rounded-xl border border-border bg-surface p-6 text-sm text-muted shadow-lg shadow-black/20">
          Audience data not available yet — follower_demographics needs a Business or Creator
          account with enough followers and recent activity for Instagram to report it.
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
          {sections.map((section) => (
            <div
              key={section.key}
              className="rounded-xl border border-border bg-surface p-6 shadow-lg shadow-black/20 transition-all duration-[180ms] hover:border-accent/30"
            >
              <h3 className="font-serif text-lg font-medium text-text">{section.title}</h3>
              <p className="mt-1 text-xs text-muted">{section.note}</p>
              <div className="mt-4">
                {section.items.length === 0 ? (
                  <p className="text-sm text-muted">No data for this breakdown.</p>
                ) : (
                  <div className="flex flex-col gap-3">
                    {section.items.map((item) => (
                      <ShareBar key={item.key} label={item.label} percent={item.percent} />
                    ))}
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
