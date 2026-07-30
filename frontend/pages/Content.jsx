import { useEffect, useMemo, useState } from "react";
import KpiCard from "../components/KpiCard.jsx";
import { getRecentMedia } from "../lib/api.js";

const COLUMNS = [
  { key: "caption", label: "Caption" },
  { key: "media_type", label: "Type" },
  { key: "like_count", label: "Likes" },
  { key: "comments_count", label: "Comments" },
  { key: "engagement", label: "Engagement" },
  { key: "timestamp", label: "Date" },
];

const MEDIA_TYPE_LABELS = {
  IMAGE: "Image",
  VIDEO: "Video",
  CAROUSEL_ALBUM: "Carousel",
};

function previewCaption(caption) {
  if (!caption) return null;
  const trimmed = caption.trim().replace(/\s+/g, " ");
  return trimmed.length > 40 ? `${trimmed.slice(0, 40)}…` : trimmed;
}

function formatDate(timestamp) {
  if (!timestamp) return "—";
  return new Date(timestamp).toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
  });
}

export default function Content() {
  const [media, setMedia] = useState(null);
  const [error, setError] = useState(null);
  const [sort, setSort] = useState({ key: "engagement", direction: "desc" });

  useEffect(() => {
    getRecentMedia()
      .then((data) => setMedia(data ?? []))
      .catch((err) => setError(err.message));
  }, []);

  const posts = useMemo(
    () =>
      (media ?? []).map((post) => ({
        ...post,
        engagement: (post.like_count ?? 0) + (post.comments_count ?? 0),
      })),
    [media]
  );

  const stats = useMemo(() => {
    if (media === null) return {};
    if (posts.length === 0) return { total: 0, avgEngagement: 0, bestEngagement: 0 };
    const totalEngagement = posts.reduce((sum, post) => sum + post.engagement, 0);
    return {
      total: posts.length,
      avgEngagement: Math.round(totalEngagement / posts.length),
      bestEngagement: Math.max(...posts.map((post) => post.engagement)),
    };
  }, [media, posts]);

  const sortedPosts = useMemo(() => {
    const factor = sort.direction === "asc" ? 1 : -1;
    return [...posts].sort((a, b) => {
      const valA = a[sort.key];
      const valB = b[sort.key];
      if (sort.key === "timestamp") {
        return (new Date(valA ?? 0) - new Date(valB ?? 0)) * factor;
      }
      if (typeof valA === "number" || typeof valB === "number") {
        return ((valA ?? 0) - (valB ?? 0)) * factor;
      }
      return String(valA ?? "").localeCompare(String(valB ?? "")) * factor;
    });
  }, [posts, sort]);

  function toggleSort(key) {
    setSort((current) =>
      current.key === key
        ? { key, direction: current.direction === "asc" ? "desc" : "asc" }
        : { key, direction: "desc" }
    );
  }

  if (error) {
    return <p className="text-sm text-red-400">Failed to load Instagram data: {error}</p>;
  }

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h2 className="font-serif text-2xl font-medium text-text">Content</h2>
        <p className="mt-1 text-sm text-muted">
          Every recent post, ranked by how it actually performed.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <KpiCard label="Posts shown" value={stats.total} />
        <KpiCard label="Avg. engagement" value={stats.avgEngagement} />
        <KpiCard label="Best post engagement" value={stats.bestEngagement} />
      </div>

      <div className="overflow-hidden rounded-xl border border-border bg-surface shadow-lg shadow-black/20 transition-all duration-[180ms] hover:border-accent/30">
        {media === null ? (
          <p className="p-6 text-sm text-muted">Loading posts…</p>
        ) : posts.length === 0 ? (
          <p className="p-6 text-sm text-muted">No posts yet — collect some data first.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-left text-sm">
              <thead>
                <tr className="border-b border-border">
                  {COLUMNS.map((column) => {
                    const isActive = sort.key === column.key;
                    return (
                      <th
                        key={column.key}
                        scope="col"
                        aria-sort={
                          isActive ? (sort.direction === "asc" ? "ascending" : "descending") : "none"
                        }
                        className={`whitespace-nowrap px-4 py-3 font-medium transition-colors duration-[180ms] ${
                          isActive ? "bg-accent/10 text-accent" : "text-muted"
                        }`}
                      >
                        <button
                          type="button"
                          onClick={() => toggleSort(column.key)}
                          className="flex items-center gap-1 transition-colors duration-[180ms] hover:text-accent"
                        >
                          {column.label}
                          {isActive ? (
                            <span aria-hidden="true" className="text-[10px]">
                              {sort.direction === "asc" ? "▲" : "▼"}
                            </span>
                          ) : null}
                        </button>
                      </th>
                    );
                  })}
                </tr>
              </thead>
              <tbody>
                {sortedPosts.map((post) => {
                  const preview = previewCaption(post.caption);
                  return (
                    <tr
                      key={post.id}
                      className="border-b border-border/60 transition-colors duration-[180ms] last:border-0 hover:bg-white/5"
                    >
                      <td
                        className={`px-4 py-3 ${sort.key === "caption" ? "bg-accent/5" : ""} ${
                          preview ? "text-text" : "italic text-muted"
                        }`}
                      >
                        {preview ?? "No caption"}
                      </td>
                      <td
                        className={`px-4 py-3 text-muted ${
                          sort.key === "media_type" ? "bg-accent/5" : ""
                        }`}
                      >
                        {MEDIA_TYPE_LABELS[post.media_type] ?? post.media_type ?? "—"}
                      </td>
                      <td
                        className={`px-4 py-3 font-serif text-text ${
                          sort.key === "like_count" ? "bg-accent/5" : ""
                        }`}
                      >
                        {post.like_count ?? 0}
                      </td>
                      <td
                        className={`px-4 py-3 font-serif text-text ${
                          sort.key === "comments_count" ? "bg-accent/5" : ""
                        }`}
                      >
                        {post.comments_count ?? 0}
                      </td>
                      <td
                        className={`px-4 py-3 font-serif font-medium text-text ${
                          sort.key === "engagement" ? "bg-accent/5" : ""
                        }`}
                      >
                        {post.engagement}
                      </td>
                      <td
                        className={`px-4 py-3 text-muted ${
                          sort.key === "timestamp" ? "bg-accent/5" : ""
                        }`}
                      >
                        {formatDate(post.timestamp)}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
