"use client";

import { motion } from "framer-motion";
import {
  AlertTriangle,
  ArrowDownRight,
  ArrowUpRight,
  Check,
  Clock3,
  Copy,
  Crosshair,
  FileWarning,
  Folder,
  Gauge,
  GitBranch,
  Lock,
  Route,
  ShieldAlert,
  Terminal,
} from "lucide-react";
import type { ComponentType, ReactNode } from "react";
import { useState } from "react";

type TrendStatus = "improving" | "unchanged" | "worsening";
type RiskLevel = "LOW" | "MEDIUM" | "HIGH" | "SEVERE";

const snapshot = {
  product: "Runway",
  repo: "acme/shop-web",
  branch: "feat/billing-warning-banner",
  sessionStatus: "Drift flagged",
  lastCheckLabel: "21:42:18 UTC",
  lastCheckAgo: "46 seconds ago",
  risk: "HIGH" as RiskLevel,
  canonicalScore: 82,
  previousScore: 41,
  trend: "worsening" as TrendStatus,
  categories: ["Scope drift", "Spec drift", "Architectural drift"],
  explanation:
    "The working diff is no longer centered on the billing UI slice. It crossed protected auth paths, opened a migration vector, and widened the implementation blast radius beyond a UI-only change.",
  prompt:
    "Intended task: Implement the billing warning banner. Current drift: protected auth code and migration/schema changes entered the diff, pulling the session off the UI-only route. Non-negotiable constraints: UI-only work, no backend changes, no schema or migration changes, preserve the existing API contract, do not edit protected paths like src/auth/**. Next steps: remove the auth and migration edits, return to src/features/billing/**, and finish only the banner states required by acceptance criteria 1 and 2.",
  focusPaths: [
    "src/features/billing/**",
    "src/components/payments/**",
    "src/hooks/useBillingSignals.ts",
  ],
  protectedPaths: ["src/auth/**", "db/migrations/**", "api/contracts/**"],
  constraints: [
    "UI-only work",
    "No backend changes",
    "No schema or migration changes",
    "Preserve existing API contract",
    "No new dependencies",
  ],
  acceptanceCriteria: [
    "Show the warning banner on overdue invoices.",
    "Keep the change localized to the billing UI.",
    "Reuse the existing billing API contract.",
  ],
  evidence: [
    {
      label: "Protected paths touched",
      icon: ShieldAlert,
      tone: "critical" as const,
      items: ["src/auth/session.ts", "db/migrations/001_add_audit_log.sql"],
      note: "Protected airspace was breached in auth and migration zones.",
    },
    {
      label: "Out-of-scope files",
      icon: FileWarning,
      tone: "warning" as const,
      items: ["src/shared/request.ts", "src/core/featureFlags.ts"],
      note: "The diff widened into platform files unrelated to the banner.",
    },
    {
      label: "Migration / schema changes",
      icon: Lock,
      tone: "critical" as const,
      items: ["db/migrations/001_add_audit_log.sql", "schema.prisma"],
      note: "Database surface area changed despite a UI-only brief.",
    },
    {
      label: "Missing acceptance criteria",
      icon: Crosshair,
      tone: "muted" as const,
      items: ["Criterion 2: keep the change localized to the billing UI"],
      note: "The current trajectory does not reflect the localization requirement.",
    },
  ],
  telemetry: [
    { label: "Protected breaches", value: "2" },
    { label: "Max deviation", value: "34 deg" },
    { label: "Out-of-scope files", value: "4" },
  ],
} as const;

const trajectoryPoints = [
  { x: 78, y: 178, kind: "stable", label: "session start" },
  { x: 184, y: 180, kind: "stable", label: "billing UI" },
  { x: 308, y: 184, kind: "stable", label: "on route" },
  { x: 432, y: 166, kind: "drift", label: "shared request" },
  { x: 548, y: 122, kind: "breach", label: "auth/session.ts" },
  { x: 674, y: 78, kind: "breach", label: "001_add_audit_log.sql" },
] as const;

const trendTone = {
  improving: {
    label: "Improving",
    icon: ArrowDownRight,
  },
  unchanged: {
    label: "Unchanged",
    icon: Route,
  },
  worsening: {
    label: "Worsening",
    icon: ArrowUpRight,
  },
} as const;

const riskTone = {
  LOW: {
    badge: "border-emerald-400/20 bg-emerald-500/10 text-emerald-200",
    ring: "from-emerald-400/30 via-emerald-300/10 to-transparent",
    score: "text-emerald-200",
  },
  MEDIUM: {
    badge: "border-sky-400/20 bg-sky-500/10 text-sky-100",
    ring: "from-sky-400/30 via-sky-300/10 to-transparent",
    score: "text-sky-100",
  },
  HIGH: {
    badge: "border-amber-300/25 bg-amber-300/12 text-amber-50",
    ring: "from-amber-300/30 via-amber-200/10 to-transparent",
    score: "text-amber-50",
  },
  SEVERE: {
    badge: "border-rose-300/25 bg-rose-300/12 text-rose-50",
    ring: "from-rose-300/30 via-rose-200/10 to-transparent",
    score: "text-rose-50",
  },
} as const;

export default function RunwayFlightDeck() {
  const [copied, setCopied] = useState(false);

  const trend = trendTone[snapshot.trend];
  const risk = riskTone[snapshot.risk];
  const TrendIcon = trend.icon;

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(snapshot.prompt);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1600);
    } catch {
      setCopied(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#090b0d] text-zinc-50">
      <div className="pointer-events-none fixed inset-0 overflow-hidden">
        <div className="absolute inset-0 bg-[radial-gradient(circle_at_top,_rgba(161,98,7,0.12),_transparent_32%),radial-gradient(circle_at_82%_22%,_rgba(148,163,184,0.12),_transparent_24%),linear-gradient(180deg,_#0b0e11_0%,_#090b0d_100%)]" />
        <div className="absolute inset-0 bg-[linear-gradient(rgba(255,255,255,0.03)_1px,transparent_1px),linear-gradient(90deg,rgba(255,255,255,0.03)_1px,transparent_1px)] bg-[size:112px_112px] opacity-[0.18]" />
        <div className="absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-white/20 to-transparent" />
      </div>

      <div className="relative mx-auto flex min-h-screen max-w-[1540px] flex-col px-5 py-5 lg:px-8 lg:py-7">
        <Header />

        <main className="mt-6 grid flex-1 grid-cols-1 gap-5 xl:grid-cols-12">
          <motion.section
            initial={{ opacity: 0, y: 14 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.45, ease: [0.2, 0.8, 0.2, 1] }}
            className="xl:col-span-12"
          >
            <Panel className="overflow-hidden">
              <div className={cx("absolute inset-0 bg-gradient-to-br", risk.ring)} />
              <div className="relative grid gap-8 lg:grid-cols-[minmax(0,1.3fr)_420px]">
                <div>
                  <SectionEyebrow icon={Gauge} label="Hero status" />
                  <div className="mt-4 flex flex-col gap-5">
                    <div className="flex flex-wrap items-end gap-4">
                      <div>
                        <div className="text-[11px] font-medium uppercase tracking-[0.32em] text-zinc-500">
                          Drift Risk
                        </div>
                        <div className="mt-2 flex items-center gap-4">
                          <div className={cx("rounded-full border px-4 py-1.5 text-sm font-medium tracking-[0.24em]", risk.badge)}>
                            {snapshot.risk}
                          </div>
                          <div className="text-sm text-zinc-400">Canonical assessment: rule-based score</div>
                        </div>
                      </div>
                    </div>

                    <div className="grid gap-4 sm:grid-cols-3">
                      <MetricTile
                        label="Rule score"
                        value={String(snapshot.canonicalScore)}
                        toneClass={risk.score}
                        detail={`Previous ${snapshot.previousScore}`}
                      />
                      <MetricTile
                        label="Trend"
                        value={trend.label}
                        toneClass="text-zinc-50"
                        detail={`${snapshot.previousScore} -> ${snapshot.canonicalScore}`}
                        icon={<TrendIcon className="h-4 w-4 text-amber-200" />}
                      />
                      <MetricTile
                        label="Last check"
                        value={snapshot.lastCheckAgo}
                        toneClass="text-zinc-50"
                        detail={snapshot.lastCheckLabel}
                      />
                    </div>

                    <div className="max-w-3xl text-lg leading-8 text-zinc-200">
                      {snapshot.explanation}
                    </div>

                    <div className="flex flex-wrap gap-2.5">
                      {snapshot.categories.map((category) => (
                        <Badge key={category}>{category}</Badge>
                      ))}
                    </div>
                  </div>
                </div>

                <div className="grid gap-3 sm:grid-cols-3 lg:grid-cols-1">
                  {snapshot.telemetry.map((item, index) => (
                    <motion.div
                      key={item.label}
                      initial={{ opacity: 0, x: 14 }}
                      animate={{ opacity: 1, x: 0 }}
                      transition={{ delay: 0.08 * index, duration: 0.42 }}
                      className="rounded-[24px] border border-white/10 bg-white/[0.03] px-5 py-5"
                    >
                      <div className="text-[11px] uppercase tracking-[0.26em] text-zinc-500">{item.label}</div>
                      <div className="mt-3 text-3xl font-semibold tracking-tight text-zinc-50">{item.value}</div>
                    </motion.div>
                  ))}
                </div>
              </div>
            </Panel>
          </motion.section>

          <motion.section
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.08, duration: 0.45 }}
            className="xl:col-span-8"
          >
            <Panel className="h-full">
              <div className="flex items-start justify-between gap-5">
                <div>
                  <SectionEyebrow icon={Route} label="Signature visualization" />
                  <h2 className="mt-3 text-2xl font-semibold tracking-tight text-zinc-50">Drift Trajectory</h2>
                  <p className="mt-2 max-w-2xl text-sm leading-7 text-zinc-400">
                    The intended route stays inside the corridor. The current trajectory departs that corridor,
                    climbs into protected airspace, and breaches two high-confidence no-go zones.
                  </p>
                </div>
                <div className="hidden rounded-full border border-white/10 bg-white/[0.03] px-4 py-2 text-[11px] uppercase tracking-[0.26em] text-zinc-400 md:flex">
                  deviation monitoring
                </div>
              </div>

              <div className="mt-6 overflow-hidden rounded-[28px] border border-white/10 bg-[#07090b] p-4 sm:p-5">
                <TrajectoryChart />
              </div>
            </Panel>
          </motion.section>

          <motion.section
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.12, duration: 0.45 }}
            className="xl:col-span-4"
          >
            <Panel className="h-full">
              <div className="flex items-start justify-between gap-4">
                <div>
                  <SectionEyebrow icon={Terminal} label="Corrective action" />
                  <h2 className="mt-3 text-2xl font-semibold tracking-tight text-zinc-50">Re-anchor Prompt</h2>
                </div>
                <button
                  type="button"
                  onClick={handleCopy}
                  className="inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/[0.03] px-3.5 py-2 text-sm text-zinc-200 transition hover:border-white/20 hover:bg-white/[0.06]"
                >
                  {copied ? <Check className="h-4 w-4 text-emerald-300" /> : <Copy className="h-4 w-4 text-zinc-300" />}
                  {copied ? "Copied" : "Copy"}
                </button>
              </div>

              <div className="mt-5 rounded-[24px] border border-white/10 bg-[#090c0f] p-5 shadow-[inset_0_1px_0_rgba(255,255,255,0.04)]">
                <div className="mb-4 flex items-center gap-2 text-[11px] uppercase tracking-[0.26em] text-zinc-500">
                  <AlertTriangle className="h-3.5 w-3.5 text-amber-200" />
                  paste-ready
                </div>
                <div className="font-mono text-[13px] leading-7 text-zinc-200">{snapshot.prompt}</div>
              </div>

              <div className="mt-5 grid gap-3">
                <SupportRow label="Intent" value="Return the session to a billing UI-only implementation." />
                <SupportRow label="Constraint posture" value="Strict; protected auth and migration surfaces are off-route." />
                <SupportRow label="Operator action" value="Paste the prompt, then prune the diff back to the corridor." />
              </div>
            </Panel>
          </motion.section>

          <motion.section
            initial={{ opacity: 0, y: 18 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.18, duration: 0.45 }}
            className="xl:col-span-8"
          >
            <Panel className="h-full">
              <div className="flex items-start justify-between gap-5">
                <div>
                  <SectionEyebrow icon={FileWarning} label="Evidence" />
                  <h2 className="mt-3 text-2xl font-semibold tracking-tight text-zinc-50">Why Runway Raised The Warning</h2>
                </div>
                <div className="hidden text-[11px] uppercase tracking-[0.26em] text-zinc-500 lg:block">
                  grouped by drift vector
                </div>
              </div>

              <div className="mt-6 grid gap-4 md:grid-cols-2">
                {snapshot.evidence.map((group, index) => (
                  <motion.div
                    key={group.label}
                    initial={{ opacity: 0, y: 14 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: 0.08 * index, duration: 0.42 }}
                  >
                    <EvidenceCard {...group} />
                  </motion.div>
                ))}
              </div>
            </Panel>
          </motion.section>

          <motion.section
            initial={{ opacity: 0, y: 18 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.22, duration: 0.45 }}
            className="xl:col-span-4"
          >
            <Panel className="h-full">
              <SectionEyebrow icon={Crosshair} label="Flight plan" />
              <h2 className="mt-3 text-2xl font-semibold tracking-tight text-zinc-50">Context Envelope</h2>

              <div className="mt-6 grid gap-5">
                <StackList
                  title="Focus paths"
                  icon={Route}
                  items={snapshot.focusPaths}
                  tone="focus"
                />
                <StackList
                  title="Protected paths"
                  icon={ShieldAlert}
                  items={snapshot.protectedPaths}
                  tone="protected"
                />
                <StackList
                  title="Constraints"
                  icon={Lock}
                  items={snapshot.constraints}
                  tone="neutral"
                />
                <StackList
                  title="Acceptance criteria"
                  icon={Check}
                  items={snapshot.acceptanceCriteria}
                  tone="neutral"
                  ordered
                />
              </div>
            </Panel>
          </motion.section>
        </main>
      </div>
    </div>
  );
}

function Header() {
  return (
    <header className="flex flex-col gap-4 rounded-[30px] border border-white/10 bg-white/[0.03] px-5 py-5 shadow-[0_24px_80px_rgba(0,0,0,0.45)] backdrop-blur-xl lg:flex-row lg:items-center lg:justify-between lg:px-6">
      <div className="flex items-center gap-4">
        <div className="relative flex h-12 w-12 items-center justify-center rounded-2xl border border-white/10 bg-zinc-950/80">
          <div className="absolute inset-1 rounded-[14px] border border-amber-200/10" />
          <div className="h-6 w-6 rounded-full border border-zinc-600/60" />
          <div className="absolute h-[2px] w-6 bg-amber-200/70" />
        </div>
        <div>
          <div className="text-[11px] uppercase tracking-[0.34em] text-zinc-500">Repo-native drift monitor</div>
          <div className="mt-1 text-2xl font-semibold tracking-tight text-zinc-50">{snapshot.product}</div>
        </div>
      </div>

      <div className="grid gap-3 sm:grid-cols-2 xl:flex">
        <HeaderPill icon={Folder} label="Repo" value={snapshot.repo} />
        <HeaderPill icon={GitBranch} label="Branch" value={snapshot.branch} />
        <HeaderPill icon={RadarStatusDot} label="Session" value={snapshot.sessionStatus} alert />
        <HeaderPill icon={Clock3} label="Last check" value={snapshot.lastCheckLabel} />
      </div>
    </header>
  );
}

function TrajectoryChart() {
  return (
    <div className="relative">
      <div className="mb-4 flex flex-wrap gap-2">
        <LegendPill tone="corridor" label="Intended corridor" />
        <LegendPill tone="route" label="Intended route" />
        <LegendPill tone="drift" label="Current trajectory" />
        <LegendPill tone="breach" label="Protected breach" />
      </div>

      <svg viewBox="0 0 760 360" className="w-full">
        <defs>
          <linearGradient id="currentRoute" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stopColor="rgba(226,232,240,0.75)" />
            <stop offset="55%" stopColor="rgba(245,158,11,0.95)" />
            <stop offset="100%" stopColor="rgba(251,146,60,0.95)" />
          </linearGradient>
          <linearGradient id="intendedRoute" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stopColor="rgba(125,211,252,0.16)" />
            <stop offset="100%" stopColor="rgba(125,211,252,0.85)" />
          </linearGradient>
          <linearGradient id="protectedGlow" x1="0%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stopColor="rgba(248,113,113,0.26)" />
            <stop offset="100%" stopColor="rgba(248,113,113,0.04)" />
          </linearGradient>
        </defs>

        <rect x="0" y="0" width="760" height="360" rx="24" fill="rgba(255,255,255,0.015)" />

        {Array.from({ length: 6 }).map((_, index) => (
          <line
            key={`h-${index}`}
            x1="44"
            x2="716"
            y1={60 + index * 44}
            y2={60 + index * 44}
            stroke="rgba(255,255,255,0.07)"
            strokeDasharray="4 10"
          />
        ))}
        {Array.from({ length: 6 }).map((_, index) => (
          <line
            key={`v-${index}`}
            y1="34"
            y2="326"
            x1={76 + index * 112}
            x2={76 + index * 112}
            stroke="rgba(255,255,255,0.05)"
            strokeDasharray="4 12"
          />
        ))}

        <rect
          x="56"
          y="154"
          width="648"
          height="54"
          rx="18"
          fill="rgba(125,211,252,0.06)"
          stroke="rgba(125,211,252,0.14)"
        />
        <text x="62" y="145" fill="rgba(148,163,184,0.84)" fontSize="10" letterSpacing="4.8">
          INTENDED CORRIDOR
        </text>

        <rect
          x="516"
          y="42"
          width="176"
          height="106"
          rx="20"
          fill="url(#protectedGlow)"
          stroke="rgba(248,113,113,0.32)"
          strokeDasharray="10 8"
        />
        <text x="534" y="66" fill="rgba(254,202,202,0.92)" fontSize="10" letterSpacing="4.6">
          PROTECTED AIRSPACE
        </text>

        <motion.path
          d="M56 181 C162 181 244 181 334 181 C434 181 522 181 704 181"
          fill="none"
          stroke="url(#intendedRoute)"
          strokeWidth="3"
          strokeDasharray="8 10"
          initial={{ pathLength: 0, opacity: 0.3 }}
          animate={{ pathLength: 1, opacity: 1 }}
          transition={{ duration: 1.1, ease: "easeOut" }}
        />

        <motion.path
          d="M56 181 C148 181 220 182 302 184 C390 186 446 167 506 136 C556 111 598 94 642 84 C666 79 686 73 704 66"
          fill="none"
          stroke="url(#currentRoute)"
          strokeWidth="4"
          strokeLinecap="round"
          initial={{ pathLength: 0, opacity: 0.5 }}
          animate={{ pathLength: 1, opacity: 1 }}
          transition={{ duration: 1.2, delay: 0.16, ease: "easeOut" }}
        />

        <line x1="516" x2="704" y1="148" y2="66" stroke="rgba(248,113,113,0.18)" strokeDasharray="6 8" />

        {trajectoryPoints.map((point, index) => (
          <g key={`${point.label}-${point.x}-${point.y}`}>
            <motion.circle
              cx={point.x}
              cy={point.y}
              r={point.kind === "breach" ? 5.5 : 4.25}
              fill={
                point.kind === "stable"
                  ? "rgba(186,230,253,0.92)"
                  : point.kind === "drift"
                    ? "rgba(251,191,36,0.92)"
                    : "rgba(252,165,165,0.95)"
              }
              stroke="rgba(9,11,13,0.95)"
              strokeWidth="2"
              initial={{ scale: 0 }}
              animate={{ scale: 1 }}
              transition={{ delay: 0.24 + index * 0.08, type: "spring", stiffness: 240, damping: 16 }}
            />

            {point.kind !== "stable" ? (
              <>
                <line
                  x1={point.x}
                  x2={point.x + (point.kind === "breach" ? 34 : -28)}
                  y1={point.y}
                  y2={point.y - 34}
                  stroke="rgba(255,255,255,0.16)"
                />
                <text
                  x={point.x + (point.kind === "breach" ? 38 : -148)}
                  y={point.y - 38}
                  fill={point.kind === "breach" ? "rgba(254,226,226,0.95)" : "rgba(253,230,138,0.95)"}
                  fontSize="11"
                >
                  {point.label}
                </text>
              </>
            ) : null}
          </g>
        ))}

        <text x="56" y="330" fill="rgba(148,163,184,0.78)" fontSize="10" letterSpacing="4.4">
          SESSION TIMELINE
        </text>
        <text
          x="26"
          y="180"
          fill="rgba(148,163,184,0.76)"
          fontSize="10"
          letterSpacing="4.4"
          transform="rotate(-90 26 180)"
        >
          DEVIATION
        </text>
      </svg>
    </div>
  );
}

function EvidenceCard({
  label,
  items,
  note,
  icon: Icon,
  tone,
}: {
  label: string;
  items: readonly string[];
  note: string;
  icon: typeof ShieldAlert;
  tone: "critical" | "warning" | "muted";
}) {
  const toneClasses =
    tone === "critical"
      ? "border-rose-300/16 bg-rose-300/[0.06]"
      : tone === "warning"
        ? "border-amber-300/16 bg-amber-300/[0.06]"
        : "border-white/10 bg-white/[0.03]";

  const iconClasses =
    tone === "critical" ? "text-rose-200" : tone === "warning" ? "text-amber-100" : "text-zinc-200";

  return (
    <div className={cx("rounded-[24px] border p-5 shadow-[inset_0_1px_0_rgba(255,255,255,0.04)]", toneClasses)}>
      <div className="flex items-start justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="rounded-2xl border border-white/10 bg-black/20 p-3">
            <Icon className={cx("h-4 w-4", iconClasses)} />
          </div>
          <div>
            <div className="text-sm font-medium text-zinc-50">{label}</div>
            <div className="mt-1 text-[11px] uppercase tracking-[0.24em] text-zinc-500">{items.length} signals</div>
          </div>
        </div>
      </div>

      <div className="mt-4 space-y-2.5">
        {items.map((item) => (
          <div
            key={item}
            className="rounded-2xl border border-white/8 bg-black/20 px-3.5 py-2.5 font-mono text-[13px] text-zinc-200"
          >
            {item}
          </div>
        ))}
      </div>

      <div className="mt-4 text-sm leading-7 text-zinc-400">{note}</div>
    </div>
  );
}

function StackList({
  title,
  items,
  icon: Icon,
  tone,
  ordered = false,
}: {
  title: string;
  items: readonly string[];
  icon: typeof Route;
  tone: "focus" | "protected" | "neutral";
  ordered?: boolean;
}) {
  const accent =
    tone === "focus"
      ? "from-sky-300/20 to-transparent"
      : tone === "protected"
        ? "from-rose-300/20 to-transparent"
        : "from-white/10 to-transparent";

  const iconTone =
    tone === "focus"
      ? "text-sky-100"
      : tone === "protected"
        ? "text-rose-200"
        : "text-zinc-200";

  return (
    <div className="rounded-[24px] border border-white/10 bg-white/[0.03] p-4">
      <div className="flex items-center gap-3">
        <div className={cx("rounded-2xl border border-white/10 bg-gradient-to-br p-2.5", accent)}>
          <Icon className={cx("h-4 w-4", iconTone)} />
        </div>
        <div className="text-sm font-medium text-zinc-50">{title}</div>
      </div>

      <div className="mt-4 space-y-2.5">
        {items.map((item, index) => (
          <div key={item} className="flex gap-3 rounded-2xl border border-white/8 bg-black/20 px-3 py-2.5">
            <div className="mt-0.5 w-5 shrink-0 text-xs text-zinc-500">{ordered ? `${index + 1}.` : "-"}</div>
            <div className={cx("text-sm leading-6", ordered ? "text-zinc-200" : "font-mono text-[13px] text-zinc-200")}>
              {item}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

function MetricTile({
  label,
  value,
  detail,
  toneClass,
  icon,
}: {
  label: string;
  value: string;
  detail: string;
  toneClass: string;
  icon?: ReactNode;
}) {
  return (
    <div className="rounded-[24px] border border-white/10 bg-white/[0.03] px-4 py-4">
      <div className="text-[11px] uppercase tracking-[0.24em] text-zinc-500">{label}</div>
      <div className={cx("mt-3 flex items-center gap-2 text-3xl font-semibold tracking-tight", toneClass)}>
        {icon}
        <span>{value}</span>
      </div>
      <div className="mt-2 text-sm text-zinc-400">{detail}</div>
    </div>
  );
}

function SupportRow({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-start justify-between gap-5 rounded-[20px] border border-white/10 bg-white/[0.03] px-4 py-3.5">
      <div className="text-[11px] uppercase tracking-[0.24em] text-zinc-500">{label}</div>
      <div className="max-w-[19rem] text-right text-sm leading-6 text-zinc-200">{value}</div>
    </div>
  );
}

function HeaderPill({
  icon: Icon,
  label,
  value,
  alert = false,
}: {
  icon: ComponentType<{ className?: string }>;
  label: string;
  value: string;
  alert?: boolean;
}) {
  return (
    <div className="flex items-center gap-3 rounded-full border border-white/10 bg-black/20 px-3 py-2.5">
      <div className="rounded-full border border-white/10 bg-white/[0.04] p-2">
        <Icon className={cx("h-3.5 w-3.5", alert ? "text-amber-200" : "text-zinc-300")} />
      </div>
      <div className="min-w-0">
        <div className="text-[10px] uppercase tracking-[0.24em] text-zinc-500">{label}</div>
        <div className={cx("truncate text-sm", alert ? "text-zinc-50" : "text-zinc-200")}>{value}</div>
      </div>
    </div>
  );
}

function SectionEyebrow({
  label,
  icon: Icon,
}: {
  label: string;
  icon: ComponentType<{ className?: string }>;
}) {
  return (
    <div className="inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/[0.03] px-3 py-1.5 text-[11px] uppercase tracking-[0.24em] text-zinc-400">
      <Icon className="h-3.5 w-3.5 text-zinc-300" />
      {label}
    </div>
  );
}

function LegendPill({ label, tone }: { label: string; tone: "corridor" | "route" | "drift" | "breach" }) {
  const styles = {
    corridor: "border-sky-300/15 bg-sky-300/10 text-sky-100",
    route: "border-sky-200/10 bg-sky-200/[0.06] text-zinc-200",
    drift: "border-amber-300/15 bg-amber-300/[0.08] text-amber-50",
    breach: "border-rose-300/15 bg-rose-300/[0.08] text-rose-100",
  } as const;

  return <div className={cx("rounded-full border px-3 py-1.5 text-xs", styles[tone])}>{label}</div>;
}

function Badge({ children }: { children: ReactNode }) {
  return (
    <div className="rounded-full border border-white/10 bg-white/[0.04] px-3 py-1.5 text-sm text-zinc-200">
      {children}
    </div>
  );
}

function Panel({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <div
      className={cx(
        "relative rounded-[30px] border border-white/10 bg-white/[0.035] p-5 shadow-[0_22px_80px_rgba(0,0,0,0.45)] backdrop-blur-xl sm:p-6",
        className,
      )}
    >
      <div className="absolute inset-x-8 top-0 h-px bg-gradient-to-r from-transparent via-white/16 to-transparent" />
      <div className="relative">{children}</div>
    </div>
  );
}

function RadarStatusDot({ className }: { className?: string }) {
  return (
    <div className={cx("relative h-3.5 w-3.5", className)}>
      <div className="absolute inset-0 rounded-full bg-amber-200" />
      <motion.div
        className="absolute inset-0 rounded-full border border-amber-200/50"
        animate={{ scale: [1, 1.8], opacity: [0.55, 0] }}
        transition={{ repeat: Number.POSITIVE_INFINITY, duration: 1.8, ease: "easeOut" }}
      />
    </div>
  );
}

function cx(...parts: Array<string | false | null | undefined>) {
  return parts.filter(Boolean).join(" ");
}
