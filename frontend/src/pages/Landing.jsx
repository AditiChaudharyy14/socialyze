import { Link } from "react-router-dom";
import { Activity, Sparkles, TrendingUp } from "lucide-react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

const focusRing =
  "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 focus-visible:ring-offset-bg";

const kpis = [
  { label: "Followers", value: "24.8K", delta: "+312 this week" },
  { label: "Engagement rate", value: "6.4%", delta: "+0.8% vs last month" },
  { label: "30-day growth", value: "+18%", delta: "ahead of target" },
];

const followerGrowth = [
  { date: "Week 1", followers: 21200 },
  { date: "Week 2", followers: 21800 },
  { date: "Week 3", followers: 22400 },
  { date: "Week 4", followers: 23100 },
  { date: "Week 5", followers: 23900 },
  { date: "Week 6", followers: 24800 },
];

const features = [
  {
    icon: Activity,
    title: "Live Analytics",
    description:
      "Track followers, reach, and engagement as they move, with dashboards that update in real time.",
  },
  {
    icon: Sparkles,
    title: "AI Insights",
    description:
      "Let AI read between the lines of your metrics and surface what's actually driving growth.",
  },
  {
    icon: TrendingUp,
    title: "Growth Forecasting",
    description: "See where your account is headed next month, not just where it's been.",
  },
];

export default function Landing() {
  return (
    <div className="min-h-screen bg-bg">
      <header className="sticky top-0 z-20 border-b border-border bg-bg/85 backdrop-blur-xl">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
          <span className="font-serif text-lg font-medium tracking-wide text-text">
            Socialyze
          </span>
          <nav className="flex items-center gap-6">
            <a
              href="#features"
              className={`hidden text-sm font-medium text-muted transition-colors duration-[180ms] hover:text-text sm:inline ${focusRing}`}
            >
              Features
            </a>
            <Link
              to="/login"
              className={`text-sm font-medium text-muted transition-colors duration-[180ms] hover:text-text ${focusRing}`}
            >
              Sign in
            </Link>
            <Link
              to="/signup"
              className={`rounded-lg bg-accent px-4 py-2 text-sm font-medium text-bg transition-opacity duration-[180ms] hover:opacity-90 ${focusRing}`}
            >
              Get started
            </Link>
          </nav>
        </div>
      </header>

      <section className="mx-auto flex max-w-3xl flex-col items-center px-6 pb-16 pt-20 text-center sm:pt-28">
        <p className="text-xs font-medium uppercase tracking-[0.3em] text-accent">
          Instagram analytics, reimagined
        </p>
        <h1 className="mt-6 font-serif text-4xl font-medium leading-tight tracking-wide text-text sm:text-5xl lg:text-6xl">
          Grow your Instagram on <em className="italic text-accent">data</em>, not guesswork
        </h1>
        <p className="mt-6 max-w-xl text-base text-muted sm:text-lg">
          Socialyze turns your raw Instagram numbers into clear, actionable insight, so every
          post is an informed decision, not a shot in the dark.
        </p>
        <div className="mt-8 flex flex-col items-center gap-3 sm:flex-row">
          <Link
            to="/signup"
            className={`rounded-lg bg-accent px-6 py-3 text-sm font-medium text-bg transition-opacity duration-[180ms] hover:opacity-90 ${focusRing}`}
          >
            Get started free
          </Link>
          <a
            href="#preview"
            className={`rounded-lg border border-border px-6 py-3 text-sm font-medium text-text transition-colors duration-[180ms] hover:border-accent/40 ${focusRing}`}
          >
            See it in action
          </a>
        </div>
        <p className="mt-6 text-xs text-faint">
          No credit card required, set up in under two minutes.
        </p>
      </section>

      <section id="preview" className="mx-auto max-w-5xl scroll-mt-20 px-6 pb-24">
        <div className="overflow-hidden rounded-2xl border border-border bg-surface shadow-2xl shadow-black/40">
          <div className="flex items-center gap-4 border-b border-border px-5 py-3">
            <div className="flex gap-1.5">
              <span className="h-2.5 w-2.5 rounded-full bg-border" />
              <span className="h-2.5 w-2.5 rounded-full bg-border" />
              <span className="h-2.5 w-2.5 rounded-full bg-border" />
            </div>
            <div className="flex-1 rounded-md bg-bg/60 px-3 py-1 text-center text-xs text-faint">
              app.socialyze.io/overview
            </div>
          </div>

          <div className="p-6 sm:p-8">
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
              {kpis.map((kpi) => (
                <div key={kpi.label} className="rounded-xl border border-border bg-bg/40 p-4">
                  <p className="text-xs font-medium text-muted">{kpi.label}</p>
                  <p className="mt-1 font-serif text-2xl font-medium text-text">{kpi.value}</p>
                  <p className="mt-1 text-xs font-medium text-accent">{kpi.delta}</p>
                </div>
              ))}
            </div>

            <div className="mt-6 h-72">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={followerGrowth} margin={{ top: 8, right: 8, left: -16, bottom: 0 }}>
                  <defs>
                    <linearGradient id="followerFill" x1="0" y1="0" x2="0" y2="1">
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
                    tickFormatter={(value) => `${(value / 1000).toFixed(0)}K`}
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
                    dataKey="followers"
                    stroke="#FFA586"
                    strokeWidth={2}
                    fill="url(#followerFill)"
                    isAnimationActive={false}
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      </section>

      <section id="features" className="mx-auto max-w-6xl scroll-mt-20 px-6 pb-24">
        <div className="text-center">
          <p className="text-xs font-medium uppercase tracking-[0.3em] text-accent">
            What you get
          </p>
          <h2 className="mt-4 font-serif text-3xl font-medium text-text sm:text-4xl">
            Everything you need to grow with intention
          </h2>
        </div>

        <div className="mt-12 grid grid-cols-1 gap-5 sm:grid-cols-3">
          {features.map((feature) => (
            <div
              key={feature.title}
              className="rounded-2xl border border-border bg-surface p-7 transition-colors duration-[180ms] hover:bg-surface-2"
            >
              <div className="flex h-11 w-11 items-center justify-center rounded-lg bg-accent/15 text-accent">
                <feature.icon className="h-5 w-5" strokeWidth={1.75} />
              </div>
              <h3 className="mt-5 font-serif text-lg font-medium text-text">{feature.title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-muted">{feature.description}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="mx-auto max-w-5xl px-6 pb-24">
        <div className="rounded-2xl border border-border bg-surface px-8 py-14 text-center sm:py-16">
          <h2 className="font-serif text-3xl font-medium text-text sm:text-4xl">
            Ready to grow with data?
          </h2>
          <p className="mx-auto mt-3 max-w-md text-sm text-muted sm:text-base">
            Join creators and small teams who've stopped guessing and started measuring.
          </p>
          <Link
            to="/signup"
            className={`mt-8 inline-block rounded-lg bg-accent px-6 py-3 text-sm font-medium text-bg transition-opacity duration-[180ms] hover:opacity-90 ${focusRing}`}
          >
            Get started free
          </Link>
        </div>
      </section>

      <footer className="border-t border-border">
        <div className="mx-auto flex max-w-6xl flex-col items-center justify-between gap-4 px-6 py-8 text-xs text-faint sm:flex-row">
          <span>© {new Date().getFullYear()} Socialyze</span>
          <div className="flex items-center gap-6">
            <a
              href="#features"
              className={`transition-colors duration-[180ms] hover:text-muted ${focusRing}`}
            >
              Features
            </a>
            <Link
              to="/login"
              className={`transition-colors duration-[180ms] hover:text-muted ${focusRing}`}
            >
              Sign in
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
