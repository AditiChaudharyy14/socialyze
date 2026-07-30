import { useEffect, useMemo, useState } from "react";
import KpiCard from "../components/KpiCard.jsx";
import GrowthChart from "../components/GrowthChart.jsx";
import { getProfile, getRecentMedia } from "../lib/api.js";

export default function Overview() {
  const [profile, setProfile] = useState(null);
  const [media, setMedia] = useState([]);
  const [error, setError] = useState(null);

  useEffect(() => {
    Promise.all([getProfile(), getRecentMedia()])
      .then(([profileData, mediaData]) => {
        setProfile(profileData);
        setMedia(mediaData ?? []);
      })
      .catch((err) => setError(err.message));
  }, []);

  const engagementData = useMemo(
    () =>
      [...media]
        .reverse()
        .map((post) => ({
          date: new Date(post.timestamp).toLocaleDateString("en-US", {
            month: "short",
            day: "numeric",
          }),
          engagement: (post.like_count ?? 0) + (post.comments_count ?? 0),
        })),
    [media]
  );

  if (error) {
    return <p className="text-sm text-red-400">Failed to load Instagram data: {error}</p>;
  }

  return (
    <div className="flex flex-col gap-6">
      <h2 className="font-serif text-2xl font-medium text-text">Overview</h2>
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <KpiCard label="Followers" value={profile?.followers_count} />
        <KpiCard label="Posts" value={profile?.media_count} />
        <KpiCard label="Recent Media" value={media.length} />
      </div>
      <GrowthChart data={engagementData} />
    </div>
  );
}
