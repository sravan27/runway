import { motion } from "framer-motion";
import {
  AlertTriangle,
  ArrowDownRight,
  ArrowUpRight,
  Check,
  ChevronRight,
  Clock3,
  Copy,
  Folder,
  GitBranch,
  LoaderCircle,
  Lock,
  Radar,
  RefreshCw,
  Route,
  ShieldAlert,
  Target,
  Terminal,
} from "lucide-react";
import type { ReactNode } from "react";
import { useMemo, useState } from "react";

import { TrajectoryChart } from "./TrajectoryChart";
import type {
  ConfigSnapshot,
  DashboardSnapshot,
  ExampleScenarioSummary,
  EvidenceGroup,
  ReturnToRoutePlan,
  RiskLevel,
  SessionTrajectory,
  SessionSummary,
  TrendComparison,
} from "../lib/types";


type FlightDeckProps = {
  workspaceSession: SessionSummary | null;
  activeSession: SessionSummary | null;
  config: ConfigSnapshot | null;
  snapshot: DashboardSnapshot | null;
  trajectory: SessionTrajectory | null;
  examples: ExampleScenarioSummary[];
  repoPathInput: string;
  semantic: boolean;
  copied: boolean;
  isLoading: boolean;
  isRefreshing: boolean;
  error: string | null;
  onRepoPathChange: (value: string) => void;
  onApplyRepoPath: () => void;
  onSelectExample: (repoPath: string) => void;
  onUseWorkspace: () => void;
  onToggleSemantic: () => void;
  onRefresh: () => void;
  onCopyPrompt: () => void;
};

const riskTone = {
  low: {
    accent: "text-emerald-200",
    badge: "border-emerald-400/20 bg-emerald-400/10 text-emerald-100",
    surface: "from-emerald-300/14 via-transparent to-transparent",
  },
  medium: {
    accent: "text-sky-100",
    badge: "border-sky-400/20 bg-sky-400/10 text-sky-100",
    surface: "from-sky-300/14 via-transparent to-transparent",
  },
  high: {
    accent: "text-amber-50",
    badge: "border-amber-300/20 bg-amber-300/10 text-amber-50",
    surface: "from-amber-300/14 via-transparent to-transparent",
  },
  severe: {
    accent: "text-rose-50",
    badge: "border-rose-300/20 bg-rose-300/10 text-rose-50",
    surface: "from-rose-300/14 via-transparent to-transparent",
  },
} as const;

const trendTone = {
  improving: { label: "Improving", icon: ArrowDownRight, iconClass: "text-emerald-300" },
  unchanged: { label: "Unchanged", icon: Route, iconClass: "text-zinc-300" },
  worsening: { label: "Worsening", icon: ArrowUpRight, iconClass: "text-amber-200" },
} as const;

const detailTabs = [
  { key: "focus", label: "Focus paths", icon: Route },
  { key: "protected", label: "Protected", icon: ShieldAlert },
  { key: "constraints", label: "Constraints", icon: Lock },
  { key: "criteria", label: "Criteria", icon: Check },
] as const;

type DetailTabKey = (typeof detailTabs)[number]["key"];

export function FlightDeck({
  workspaceSession,
  activeSession,
  config,
  snapshot,
  trajectory,
  examples,
  repoPathInput,
  semantic,
  copied,
  isLoading,
  isRefreshing,
  error,
  onRepoPathChange,
  onApplyRepoPath,
  onSelectExample,
  onUseWorkspace,
  onToggleSemantic,
  onRefresh,
  onCopyPrompt,
}: FlightDeckProps) {
  const [expandedBuckets, setExpandedBuckets] = useState<Record<string, boolean>>({});
  const [activeTab, setActiveTab] = useState<DetailTabKey>("focus");

  const risk = riskTone[snapshot?.severity ?? "medium"];
  const trend = trendTone[snapshot?.trend.status ?? "unchanged"];
  const TrendIcon = trend.icon;
  const categories = snapshot?.categories ?? activeSession?.last_categories ?? [];
  const checkedAtLabel = snapshot?.checked_at ?? activeSession?.last_checked_at ?? null;
  const checkpoints = trajectory?.checkpoints ?? snapshot?.checkpoints ?? [];
  const heroTelemetry = useMemo(() => selectHeroTelemetry(snapshot?.telemetry ?? defaultTelemetry), [snapshot]);
  const evidenceGroups = snapshot?.evidence_groups ?? defaultEvidenceGroups;
  const evidenceCount = evidenceGroups.reduce((sum, group) => sum + group.items.length, 0);

  const detailContent = useMemo(
    () => ({
      focus: snapshot?.focus_paths ?? config?.scope.focus_paths ?? config?.scope.allowed_paths ?? [],
      protected: snapshot?.protected_paths ?? config?.scope.protected_paths ?? config?.scope.blocked_paths ?? [],
      constraints: snapshot?.constraints ?? config?.constraints.bullet_constraints ?? [],
      criteria: snapshot?.acceptance_criteria ?? config?.goal.acceptance_criteria ?? [],
    }),
    [config, snapshot],
  );

  return (
    <div className="min-h-screen overflow-x-clip bg-[#07090b] text-zinc-50">
      <Backdrop />
      <div className="relative mx-auto max-w-[1480px] overflow-x-clip px-4 py-4 lg:px-6">
        <header className="rounded-[30px] border border-white/10 bg-white/[0.035] px-5 py-4 shadow-panel backdrop-blur-xl">
          <div className="flex flex-col gap-4">
            <div className="flex flex-col gap-4 xl:flex-row xl:items-center xl:justify-between">
              <div className="flex items-center gap-4">
                <div className="relative flex h-12 w-12 items-center justify-center rounded-2xl border border-white/10 bg-black/40">
                  <div className="absolute inset-1 rounded-[14px] border border-amber-200/12" />
                  <div className="h-6 w-6 rounded-full border border-zinc-600/60" />
                  <div className="absolute h-[2px] w-6 bg-amber-200/75" />
                </div>
                <div>
                  <div className="text-[10px] uppercase tracking-[0.28em] text-zinc-500">Live drift control</div>
                  <div className="mt-1 text-[26px] font-semibold tracking-tight text-zinc-50">Runway</div>
                </div>
              </div>

              <div className="grid gap-2 sm:grid-cols-2 xl:flex">
                <HeaderPill icon={Folder} label="Repo" value={snapshot?.repo_name || activeSession?.repo_name || "—"} />
                <HeaderPill icon={GitBranch} label="Branch" value={snapshot?.branch || activeSession?.branch || "—"} />
                <HeaderPill icon={Radar} label="Session" value={snapshot?.session_status || activeSession?.session_status || "Loading"} alert />
                <HeaderPill icon={Clock3} label="Last check" value={checkedAtLabel ? formatCheckedAt(checkedAtLabel) : "Not yet checked"} />
              </div>
            </div>

            <div className="grid gap-3 xl:grid-cols-[1.25fr_minmax(0,1fr)_auto_auto] xl:items-center">
              <div className="flex min-w-0 flex-wrap gap-2 overflow-hidden">
                {workspaceSession ? (
                  <SourcePill
                    active={workspaceSession.repo_root === activeSession?.repo_root}
                    label="Current workspace"
                    description={workspaceSession.repo_name}
                    onClick={onUseWorkspace}
                  />
                ) : null}
                {examples.map((example) => (
                  <SourcePill
                    key={example.name}
                    active={example.repo_path === activeSession?.repo_root}
                    label={example.label}
                    description={example.description}
                    onClick={() => onSelectExample(example.repo_path)}
                  />
                ))}
              </div>

              <div className="flex min-w-0 items-center gap-3 rounded-[20px] border border-white/10 bg-black/20 px-4 py-3">
                <Folder className="h-4 w-4 text-zinc-300" />
                <input
                  value={repoPathInput}
                  onChange={(event) => onRepoPathChange(event.target.value)}
                  placeholder="Local repo path"
                  className="w-full min-w-0 bg-transparent text-sm text-zinc-100 outline-none placeholder:text-zinc-500"
                />
              </div>

              <button
                type="button"
                onClick={onApplyRepoPath}
                className="rounded-full border border-white/10 bg-white/[0.04] px-4 py-3 text-sm text-zinc-100 transition hover:border-white/20 hover:bg-white/[0.08]"
              >
                Load
              </button>

              <button
                type="button"
                onClick={onToggleSemantic}
                className={cx(
                  "rounded-full border px-4 py-3 text-sm transition",
                  semantic
                    ? "border-amber-300/20 bg-amber-300/10 text-amber-50"
                    : "border-white/10 bg-white/[0.04] text-zinc-100 hover:border-white/20 hover:bg-white/[0.08]",
                )}
              >
                Semantic {semantic ? "on" : "off"}
              </button>
            </div>
          </div>
        </header>

        {error ? (
          <div className="mt-4 rounded-[24px] border border-rose-300/18 bg-rose-300/[0.08] px-4 py-4 text-sm text-rose-50">
            <div className="font-medium">Runway could not load this repo.</div>
            <div className="mt-1 text-rose-100/90">{error}</div>
          </div>
        ) : null}

        {isLoading && !snapshot ? (
          <LoadingShell />
        ) : (
          <main className="mt-4 grid gap-4 xl:grid-cols-[minmax(0,1.6fr)_420px]">
            <section className="space-y-4">
              <div className="relative overflow-hidden rounded-[32px] border border-white/10 bg-white/[0.035] p-5 shadow-panel backdrop-blur-xl">
                <div className={cx("pointer-events-none absolute inset-0 bg-gradient-to-br", risk.surface)} />
                <div className="relative">
                  <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
                    <div className="max-w-3xl">
                      <SectionEyebrow icon={Target} label="Live route assessment" />
                      <div className="mt-4 flex flex-wrap items-center gap-3">
                        <div className={cx("rounded-full border px-4 py-1.5 text-sm font-medium tracking-[0.22em]", risk.badge)}>
                          DRIFT RISK: {(snapshot?.severity || "medium").toUpperCase()}
                        </div>
                        <div className="text-sm text-zinc-400">Canonical rule score.</div>
                      </div>
                      <div className="mt-4 max-w-2xl text-[15px] leading-6 text-zinc-200">
                        {snapshot?.explanation || "Runway is preparing the first live drift assessment for this repo."}
                      </div>
                      <div className="mt-4 flex flex-wrap gap-2">
                        {categories.length > 0 ? categories.map((category) => <CategoryBadge key={category}>{category}</CategoryBadge>) : <CategoryBadge>Awaiting signal</CategoryBadge>}
                      </div>
                    </div>

                    <div className="grid gap-2 sm:grid-cols-3 lg:w-[480px] lg:max-w-full">
                      <StatusMetric label="Severity" value={snapshot?.severity.toUpperCase() || "CHECKING"} accent={risk.accent} />
                      <StatusMetric label="Rule score" value={snapshot ? String(snapshot.rule_score) : "—"} accent={risk.accent} />
                      <StatusMetric
                        label="Trend"
                        value={trend.label}
                        accent="text-zinc-100"
                        detail={snapshot ? `${formatTrend(snapshot.trend)} · ${checkpoints.length || 0} checks` : "n/a"}
                        icon={<TrendIcon className={cx("h-4 w-4", trend.iconClass)} />}
                      />
                    </div>
                  </div>

                  <div className="mt-4">
                    <div className="mb-3 flex flex-col gap-3 xl:flex-row xl:items-end xl:justify-between">
                      <div>
                        <div className="text-xl font-semibold tracking-tight text-zinc-50">Drift Trajectory</div>
                        <div className="mt-1 text-sm text-zinc-400">
                          Intended route vs actual session path, with protected-airspace breaches marked.
                        </div>
                      </div>
                      <div className="flex flex-wrap gap-2">
                        {heroTelemetry.map((item) => (
                          <TelemetryStrip key={item.label} label={item.label} value={item.value} compact />
                        ))}
                      </div>
                    </div>
                    <TrajectoryChart trajectory={trajectory} />
                  </div>
                </div>
              </div>

              <div className="rounded-[28px] border border-white/8 bg-white/[0.03] p-4 shadow-panel backdrop-blur-xl">
                <div className="flex flex-col gap-3 lg:flex-row lg:items-start lg:justify-between">
                  <div className="max-w-2xl">
                    <SectionEyebrow icon={ShieldAlert} label="Why Runway flagged this" />
                    <div className="mt-3 text-xl font-semibold tracking-tight text-zinc-50">Evidence summary</div>
                    <div className="mt-1 text-sm leading-6 text-zinc-400">
                      High-confidence evidence grouped by where the session breached the route, drifted outside scope, or stopped reflecting the intended outcome.
                    </div>
                  </div>
                  <div className="rounded-full border border-white/10 bg-black/20 px-3 py-1.5 text-[11px] uppercase tracking-[0.24em] text-zinc-400">
                    {evidenceCount} evidence points
                  </div>
                </div>

                <div className="mt-4 grid gap-3 lg:grid-cols-3">
                  {evidenceGroups.map((group) => (
                    <EvidenceBucket
                      key={group.key}
                      group={group}
                      expanded={Boolean(expandedBuckets[group.key])}
                      onToggle={() =>
                        setExpandedBuckets((current) => ({
                          ...current,
                          [group.key]: !current[group.key],
                        }))
                      }
                    />
                  ))}
                </div>
              </div>
            </section>

            <aside className="space-y-4">
              <div className="xl:sticky xl:top-4">
                <PromptPanel
                  prompt={snapshot?.reanchor_prompt}
                  copied={copied}
                  isRefreshing={isRefreshing}
                  semanticReview={snapshot?.semantic_review?.explanation}
                  returnToRoute={snapshot?.return_to_route}
                  severity={snapshot?.severity}
                  onCopyPrompt={onCopyPrompt}
                  onRefresh={onRefresh}
                />
              </div>

              <div className="rounded-[28px] border border-white/10 bg-white/[0.035] p-5 shadow-panel backdrop-blur-xl">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <SectionEyebrow icon={Terminal} label="Mission details" />
                    <div className="mt-3 text-xl font-semibold tracking-tight text-zinc-50">Context envelope</div>
                  </div>
                  <div className="rounded-full border border-white/10 bg-black/20 px-3 py-1.5 text-[11px] uppercase tracking-[0.24em] text-zinc-400">
                    {checkpoints.length} checkpoints
                  </div>
                </div>

                <div className="mt-4 flex flex-wrap gap-2">
                  {detailTabs.map((tab) => (
                    <button
                      key={tab.key}
                      type="button"
                      onClick={() => setActiveTab(tab.key)}
                      className={cx(
                        "rounded-full border px-3 py-1.5 text-sm transition",
                        activeTab === tab.key
                          ? "border-white/18 bg-white/[0.08] text-zinc-50"
                          : "border-white/10 bg-black/20 text-zinc-400 hover:border-white/18 hover:text-zinc-200",
                      )}
                    >
                      {tab.label}
                    </button>
                  ))}
                </div>

                <DetailList items={detailContent[activeTab]} ordered={activeTab === "criteria"} />

                <div className="mt-5 rounded-[22px] border border-white/10 bg-black/20 p-3.5">
                  <div className="text-[11px] uppercase tracking-[0.24em] text-zinc-500">Recent checkpoints</div>
                  <div className="mt-3 grid gap-2">
                    {checkpoints.length > 0 ? (
                      [...checkpoints].slice(-3).reverse().map((checkpoint, index, array) => (
                        <CheckpointRow
                          key={`${checkpoint.checked_at}-${index}`}
                          checkedAt={checkpoint.checked_at}
                          score={checkpoint.score}
                          severity={checkpoint.severity}
                          delta={index < array.length - 1 ? checkpoint.score - array[index + 1].score : null}
                        />
                      ))
                    ) : (
                      <div className="rounded-2xl border border-white/8 bg-white/[0.03] px-3 py-3 text-sm text-zinc-500">
                        No checkpoint history yet.
                      </div>
                    )}
                  </div>
                </div>
              </div>
            </aside>
          </main>
        )}
      </div>
    </div>
  );
}


function Backdrop() {
  return (
    <div className="pointer-events-none fixed inset-0 overflow-hidden">
      <div className="absolute inset-0 bg-[radial-gradient(circle_at_top,_rgba(212,163,115,0.12),_transparent_30%),radial-gradient(circle_at_84%_18%,_rgba(148,163,184,0.1),_transparent_24%),linear-gradient(180deg,_#090b0d_0%,_#07090b_100%)]" />
      <div className="absolute inset-0 bg-[linear-gradient(rgba(255,255,255,0.03)_1px,transparent_1px),linear-gradient(90deg,rgba(255,255,255,0.03)_1px,transparent_1px)] bg-[size:128px_128px] opacity-[0.14]" />
      <div className="absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-white/18 to-transparent" />
    </div>
  );
}


function HeaderPill({
  icon,
  label,
  value,
  alert = false,
}: {
  icon: ({ className }: { className?: string }) => ReactNode;
  label: string;
  value: string;
  alert?: boolean;
}) {
  const Icon = icon;
  return (
    <div className="flex min-w-0 max-w-full items-center gap-3 rounded-full border border-white/10 bg-black/20 px-3 py-2.5">
      <div className="rounded-full border border-white/10 bg-white/[0.04] p-2">
        <Icon className={cx("h-3.5 w-3.5", alert ? "text-amber-200" : "text-zinc-300")} />
      </div>
      <div className="min-w-0">
        <div className="text-[10px] uppercase tracking-[0.24em] text-zinc-500">{label}</div>
        <div className={cx("truncate break-all text-sm", alert ? "text-zinc-50" : "text-zinc-200")}>{value}</div>
      </div>
    </div>
  );
}


function SourcePill({
  active,
  label,
  description,
  onClick,
}: {
  active: boolean;
  label: string;
  description: string;
  onClick: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={cx(
        "max-w-full rounded-[18px] border px-3 py-2 text-left transition sm:rounded-full",
        active ? "border-white/18 bg-white/[0.08] text-zinc-50" : "border-white/10 bg-black/20 text-zinc-300 hover:border-white/18 hover:bg-white/[0.05]",
      )}
    >
      <div className="break-words text-[11px] uppercase tracking-[0.2em] text-zinc-500">{label}</div>
      <div className="mt-0.5 truncate text-xs leading-5 text-zinc-400">{description}</div>
    </button>
  );
}


function SectionEyebrow({
  icon,
  label,
}: {
  icon: ({ className }: { className?: string }) => ReactNode;
  label: string;
}) {
  const Icon = icon;
  return (
    <div className="inline-flex items-center gap-2 rounded-full border border-white/10 bg-black/20 px-3 py-1.5 text-[11px] uppercase tracking-[0.24em] text-zinc-400">
      <Icon className="h-3.5 w-3.5 text-zinc-300" />
      {label}
    </div>
  );
}


function StatusMetric({
  label,
  value,
  accent,
  detail,
  icon,
}: {
  label: string;
  value: string;
  accent: string;
  detail?: string;
  icon?: ReactNode;
}) {
  return (
    <div className="rounded-[22px] border border-white/10 bg-black/20 px-3.5 py-3">
      <div className="text-[10px] uppercase tracking-[0.22em] text-zinc-500">{label}</div>
      <div className={cx("mt-2 flex items-center gap-2 text-xl font-semibold tracking-tight", accent)}>
        {icon}
        <span>{value}</span>
      </div>
      {detail ? <div className="mt-1 text-xs text-zinc-500">{detail}</div> : null}
    </div>
  );
}


function TelemetryStrip({ label, value, compact = false }: { label: string; value: string; compact?: boolean }) {
  return (
    <div
      className={cx(
        "rounded-[20px] border border-white/10 bg-black/20",
        compact ? "min-w-[132px] px-3 py-2" : "px-3.5 py-2.5",
      )}
    >
      <div className="text-[10px] uppercase tracking-[0.22em] text-zinc-500">{label}</div>
      <div className="mt-1 text-sm font-medium text-zinc-100">{value}</div>
    </div>
  );
}


function CategoryBadge({ children }: { children: ReactNode }) {
  return <div className="rounded-full border border-white/10 bg-black/20 px-3 py-1.5 text-sm text-zinc-200">{children}</div>;
}


function EvidenceBucket({
  group,
  expanded,
  onToggle,
}: {
  group: EvidenceGroup;
  expanded: boolean;
  onToggle: () => void;
}) {
  const visibleItems = expanded ? group.items : group.items.slice(0, 2);
  const toneClass =
    group.tone === "critical"
      ? "border-rose-300/12 bg-rose-300/[0.04]"
      : group.tone === "warning"
        ? "border-amber-300/12 bg-amber-300/[0.04]"
        : "border-white/8 bg-white/[0.025]";

  return (
    <div className={cx("rounded-[24px] border p-4", toneClass)}>
      <div className="flex items-start justify-between gap-3">
        <div>
          <div className="text-sm font-medium text-zinc-50">{group.label}</div>
          <div className="mt-1 text-[11px] uppercase tracking-[0.22em] text-zinc-500">{group.items.length} signals</div>
        </div>
        {group.items.length > 2 ? (
          <button type="button" onClick={onToggle} className="inline-flex items-center gap-1 text-xs text-zinc-400 transition hover:text-zinc-200">
            {expanded ? "Collapse" : "Expand"}
            <ChevronRight className={cx("h-3.5 w-3.5 transition", expanded && "rotate-90")} />
          </button>
        ) : null}
      </div>

      <div className="mt-3 space-y-2.5">
        {visibleItems.length > 0 ? (
          visibleItems.map((item, index) => (
            <div key={`${item.label}-${index}`} className="rounded-[20px] border border-white/6 bg-black/15 px-3 py-3">
              <div className="flex items-start justify-between gap-2">
                <div className="break-all font-mono text-[12px] text-zinc-100">{item.label}</div>
                <div className="rounded-full border border-white/8 bg-white/[0.035] px-2 py-0.5 text-[10px] uppercase tracking-[0.18em] text-zinc-400">
                  +{item.score}
                </div>
              </div>
              <div className="mt-2 text-sm leading-6 text-zinc-400">{item.detail}</div>
              {expanded && item.snippet ? (
                <div className="mt-2 whitespace-pre-wrap break-words rounded-2xl border border-white/8 bg-[#090c0f] px-3 py-2 font-mono text-[11px] leading-5 text-zinc-300">
                  {item.snippet}
                </div>
              ) : null}
            </div>
          ))
        ) : (
          <div className="rounded-[20px] border border-white/8 bg-black/20 px-3 py-3 text-sm text-zinc-500">No signals in this bucket.</div>
        )}
      </div>
    </div>
  );
}


function PromptPanel({
  prompt,
  copied,
  isRefreshing,
  semanticReview,
  returnToRoute,
  severity,
  onCopyPrompt,
  onRefresh,
}: {
  prompt: string | undefined;
  copied: boolean;
  isRefreshing: boolean;
  semanticReview: string | undefined;
  returnToRoute: ReturnToRoutePlan | undefined;
  severity: RiskLevel | undefined;
  onCopyPrompt: () => void;
  onRefresh: () => void;
}) {
  const tone =
    severity === "severe"
      ? "border-rose-300/16 bg-[radial-gradient(circle_at_top,_rgba(251,113,133,0.08),_transparent_45%)]"
      : severity === "high"
        ? "border-amber-300/16 bg-[radial-gradient(circle_at_top,_rgba(251,191,36,0.08),_transparent_45%)]"
        : "border-white/10 bg-white/[0.035]";
  const directive = buildDirective(returnToRoute);
  const support = buildDirectiveSupport(returnToRoute);

  return (
    <div className={cx("rounded-[28px] border p-5 shadow-panel backdrop-blur-xl", tone)}>
      <div className="flex items-start justify-between gap-3">
        <div>
          <SectionEyebrow icon={AlertTriangle} label="Course correction" />
          <div className="mt-3 text-xl font-semibold tracking-tight text-zinc-50">Re-anchor prompt</div>
          <div className="mt-1 text-sm text-zinc-400">Paste this back into your coding assistant now.</div>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={onRefresh}
            className="inline-flex items-center gap-2 rounded-full border border-white/10 bg-black/20 px-3 py-2 text-sm text-zinc-200 transition hover:border-white/20 hover:bg-white/[0.05]"
          >
            {isRefreshing ? <LoaderCircle className="h-4 w-4 animate-spin" /> : <RefreshCw className="h-4 w-4" />}
            Refresh
          </button>
          <button
            type="button"
            onClick={onCopyPrompt}
            className="inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/[0.05] px-3 py-2 text-sm text-zinc-100 transition hover:border-white/20 hover:bg-white/[0.08]"
          >
            {copied ? <Check className="h-4 w-4 text-emerald-300" /> : <Copy className="h-4 w-4 text-zinc-300" />}
            {copied ? "Copied" : "Copy prompt"}
          </button>
        </div>
      </div>

      <div className="mt-4 rounded-[24px] border border-white/10 bg-black/25 px-4 py-4">
        <div className="text-[11px] uppercase tracking-[0.24em] text-zinc-500">Immediate directive</div>
        <div className="mt-2 text-lg font-semibold tracking-tight text-zinc-50">{directive}</div>
        <div className="mt-2 text-sm leading-6 text-zinc-400">{support}</div>
      </div>

      <div className="mt-4 rounded-[24px] border border-white/10 bg-[#090c0f] p-4">
        <div className="mb-3 text-[11px] uppercase tracking-[0.24em] text-zinc-500">paste-ready</div>
        <div className="whitespace-pre-wrap break-words font-mono text-[12px] leading-6 text-zinc-200">
          {prompt || "Run a check to generate a course-correction prompt."}
        </div>
      </div>

      <div className="mt-4 grid gap-2 sm:grid-cols-2">
        <RouteSummary title="Stop" items={returnToRoute?.stop ?? []} />
        <RouteSummary title="Revert" items={returnToRoute?.revert ?? []} />
        <RouteSummary title="Continue in" items={returnToRoute?.continue_in ?? []} />
        <RouteSummary title="Finish next" items={returnToRoute?.finish_next ?? []} />
      </div>

      {semanticReview ? (
        <div className="mt-4 rounded-[22px] border border-amber-300/12 bg-amber-300/[0.05] px-3.5 py-3 text-sm leading-6 text-zinc-300">
          <div className="text-[10px] uppercase tracking-[0.24em] text-amber-100/70">Advisory semantic review</div>
          <div className="mt-1">{semanticReview}</div>
        </div>
      ) : null}
    </div>
  );
}


function RouteSummary({ title, items }: { title: string; items: string[] }) {
  const tone =
    title === "Stop"
      ? "border-rose-300/14 bg-rose-300/[0.05]"
      : title === "Revert"
        ? "border-amber-300/14 bg-amber-300/[0.05]"
        : "border-white/10 bg-black/20";
  return (
    <div className={cx("rounded-[20px] border px-3.5 py-3", tone)}>
      <div className="text-[10px] uppercase tracking-[0.24em] text-zinc-500">{title}</div>
      <div className="mt-2 break-words text-sm leading-6 text-zinc-200">{items.length > 0 ? items.join(" · ") : "No directive"}</div>
    </div>
  );
}


function DetailList({ items, ordered = false }: { items: string[]; ordered?: boolean }) {
  return (
    <div className="mt-4 max-h-[270px] space-y-2.5 overflow-y-auto pr-1">
      {items.length > 0 ? (
        items.map((item, index) => (
          <div key={`${item}-${index}`} className="flex gap-3 rounded-[20px] border border-white/8 bg-black/20 px-3 py-2.5">
            <div className="mt-0.5 w-5 shrink-0 text-xs text-zinc-500">{ordered ? `${index + 1}.` : "-"}</div>
            <div className={cx("break-words leading-6 text-zinc-200", ordered ? "text-sm" : "font-mono text-[12px]")}>{item}</div>
          </div>
        ))
      ) : (
        <div className="rounded-[20px] border border-white/8 bg-black/20 px-3 py-3 text-sm text-zinc-500">No items in this view.</div>
      )}
    </div>
  );
}


function CheckpointRow({
  checkedAt,
  score,
  severity,
  delta,
}: {
  checkedAt: string;
  score: number;
  severity: RiskLevel;
  delta: number | null;
}) {
  return (
    <div className="rounded-[18px] border border-white/8 bg-white/[0.03] px-3 py-2.5">
      <div className="flex items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <SeverityDot severity={severity} />
          <div className="text-sm text-zinc-100">
            {severity.toUpperCase()} · {score}
          </div>
        </div>
        <div className="text-xs text-zinc-500">{formatRelativeTime(checkedAt)}</div>
      </div>
      <div className="mt-1 text-[11px] uppercase tracking-[0.22em] text-zinc-500">
        {delta === null ? "baseline snapshot" : `${delta > 0 ? "+" : ""}${delta} vs previous`}
      </div>
    </div>
  );
}


function SeverityDot({ severity }: { severity: RiskLevel }) {
  const tone =
    severity === "severe"
      ? "bg-rose-300"
      : severity === "high"
        ? "bg-amber-200"
        : severity === "medium"
          ? "bg-sky-200"
          : "bg-emerald-300";
  return <div className={cx("h-2.5 w-2.5 rounded-full", tone)} />;
}


function LoadingShell() {
  return (
    <div className="mt-4 grid gap-4 xl:grid-cols-[minmax(0,1.6fr)_420px]">
      <div className="space-y-4">
        <SkeletonCard className="h-[540px]" />
        <div className="grid gap-4 lg:grid-cols-3">
          <SkeletonCard className="h-[220px]" />
          <SkeletonCard className="h-[220px]" />
          <SkeletonCard className="h-[220px]" />
        </div>
      </div>
      <div className="space-y-4">
        <SkeletonCard className="h-[420px]" />
        <SkeletonCard className="h-[320px]" />
      </div>
    </div>
  );
}


function SkeletonCard({ className }: { className?: string }) {
  return (
    <div className={cx("overflow-hidden rounded-[28px] border border-white/10 bg-white/[0.035]", className)}>
      <motion.div
        className="h-full w-full bg-[linear-gradient(90deg,transparent,rgba(255,255,255,0.06),transparent)]"
        animate={{ x: ["-100%", "100%"] }}
        transition={{ repeat: Number.POSITIVE_INFINITY, duration: 1.6, ease: "linear" }}
      />
    </div>
  );
}


function formatCheckedAt(value: string) {
  return new Intl.DateTimeFormat(undefined, {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    month: "short",
    day: "numeric",
  }).format(new Date(value));
}


function formatRelativeTime(value: string) {
  const seconds = Math.max(0, Math.round((Date.now() - new Date(value).getTime()) / 1000));
  if (seconds < 5) {
    return "Just now";
  }
  if (seconds < 60) {
    return `${seconds}s ago`;
  }
  const minutes = Math.round(seconds / 60);
  if (minutes < 60) {
    return `${minutes}m ago`;
  }
  const hours = Math.round(minutes / 60);
  return `${hours}h ago`;
}


function formatTrend(trend: TrendComparison) {
  if (trend.previous_score === null || trend.previous_severity === null) {
    return `n/a -> ${trend.current_score}`;
  }

  const delta = trend.delta_score ? ` (${trend.delta_score > 0 ? "+" : ""}${trend.delta_score})` : "";
  const acceleration = trend.acceleration_status === "baseline" ? "" : ` · ${trend.acceleration_status}`;
  return `${trend.previous_score} -> ${trend.current_score}${delta}${acceleration}`;
}


function selectHeroTelemetry(metrics: { label: string; value: string }[]) {
  const priority = ["Protected breaches", "Max deviation", "Drift acceleration"];
  const selected = priority
    .map((label) => metrics.find((metric) => metric.label === label))
    .filter((metric): metric is { label: string; value: string } => Boolean(metric));
  return selected.length > 0 ? selected : metrics.slice(0, 3);
}


function buildDirective(plan: ReturnToRoutePlan | undefined) {
  const continueIn = plan?.continue_in?.[0];
  const stop = plan?.stop?.[0];

  if (continueIn && stop) {
    return `Return to ${continueIn}. Stop ${stop}.`;
  }
  if (continueIn) {
    return `Return to ${continueIn} and stay inside that slice.`;
  }
  if (stop) {
    return `Stop ${stop} and return to the recorded task.`;
  }
  return "Return to the intended task and tighten the session back inside the planned route.";
}


function buildDirectiveSupport(plan: ReturnToRoutePlan | undefined) {
  const revert = plan?.revert?.slice(0, 2) ?? [];
  const finishNext = plan?.finish_next?.slice(0, 2) ?? [];

  if (revert.length > 0 && finishNext.length > 0) {
    return `Back out ${revert.join(" and ")}, then finish ${finishNext.join(" and ")} next.`;
  }
  if (revert.length > 0) {
    return `Back out ${revert.join(" and ")} before taking the next step.`;
  }
  if (finishNext.length > 0) {
    return `Focus only on ${finishNext.join(" and ")} next.`;
  }
  return "Use the prompt below to course-correct the session with minimal additional blast radius.";
}


function cx(...parts: Array<string | false | null | undefined>) {
  return parts.filter(Boolean).join(" ");
}


const defaultTelemetry = [
  { label: "Protected breaches", value: "—" },
  { label: "Out-of-scope drift", value: "—" },
  { label: "Max deviation", value: "—" },
  { label: "Drift acceleration", value: "—" },
];


const defaultEvidenceGroups: EvidenceGroup[] = [
  {
    key: "protected_breaches",
    label: "Protected breaches",
    tone: "critical",
    note: "",
    items: [],
  },
  {
    key: "out_of_scope_drift",
    label: "Out-of-scope drift",
    tone: "warning",
    note: "",
    items: [],
  },
  {
    key: "spec_criteria_mismatch",
    label: "Spec / criteria mismatch",
    tone: "neutral",
    note: "",
    items: [],
  },
];
