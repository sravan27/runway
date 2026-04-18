import { motion } from "framer-motion";
import { ArrowDownRight, ArrowUpRight, Radar } from "lucide-react";
import { useEffect, useMemo, useState } from "react";

import type {
  RecoveryWindowStatus,
  SessionTrajectory,
  TrajectoryCheckpoint,
  TrajectoryEvent,
} from "../lib/types";


type PlotPoint = {
  x: number;
  y: number;
  checkpoint: TrajectoryCheckpoint;
  index: number;
};


export function TrajectoryChart({ trajectory }: { trajectory: SessionTrajectory | null }) {
  const checkpoints = trajectory?.checkpoints ?? [];
  const events = trajectory?.major_events ?? [];
  const [selectedIndex, setSelectedIndex] = useState<number>(Math.max(checkpoints.length - 1, 0));

  useEffect(() => {
    setSelectedIndex(Math.max(checkpoints.length - 1, 0));
  }, [checkpoints.length]);

  const plotPoints = useMemo(() => buildPlotPoints(checkpoints), [checkpoints]);
  const selectedPoint = plotPoints[selectedIndex] ?? plotPoints[plotPoints.length - 1] ?? null;
  const selectedEvents = selectedPoint ? events.filter((event) => event.checkpoint_index === selectedPoint.index) : [];
  const routePath = buildRoutePath(plotPoints);
  const latestPoint = plotPoints[plotPoints.length - 1] ?? null;
  const latestEvent = events[events.length - 1] ?? null;
  const protectedBreaches = events.filter((event) => event.kind === "protected_breach").length;
  const recoveryWindow = trajectory?.recovery_window;
  const recoveryTone = recoveryWindowTone[(recoveryWindow?.status ?? "not_started") as RecoveryWindowStatus];
  const selectedNewEvidence = selectedPoint?.checkpoint.new_evidence_refs ?? [];
  const selectedSnippet =
    selectedEvents.find((event) => event.snippet)?.snippet ||
    selectedPoint?.checkpoint.finding_summaries.find((finding) => finding.snippet)?.snippet ||
    null;

  if (!trajectory || checkpoints.length === 0) {
    return (
      <div className="rounded-[28px] border border-white/8 bg-[#07090b] px-4 py-5">
        <div className="mb-3 flex flex-wrap gap-2 text-[11px] uppercase tracking-[0.22em] text-zinc-500">
          <LegendPill tone="corridor" label="Intended corridor" />
          <LegendPill tone="route" label="Observed trajectory" />
          <LegendPill tone="drift" label="Deviation events" />
        </div>
        <div className="flex min-h-[280px] items-center justify-center rounded-[24px] border border-dashed border-white/10 bg-black/20 px-6 text-center text-sm text-zinc-500">
          Run a few checks and Runway will turn them into a session flight recorder.
        </div>
      </div>
    );
  }

  return (
    <div className="rounded-[28px] border border-white/8 bg-[#07090b] px-4 py-4">
      <div className="mb-3 flex flex-wrap gap-2 text-[11px] uppercase tracking-[0.22em] text-zinc-500">
        <LegendPill tone="protected" label="Protected airspace" />
        <LegendPill tone="corridor" label="Intended corridor" />
        <LegendPill tone="route" label="Observed trajectory" />
        <LegendPill tone="drift" label="Deviation events" />
        <LegendPill tone="breach" label="Protected breach" />
      </div>

      <div className="mb-4 grid gap-3 xl:grid-cols-2 2xl:grid-cols-[minmax(0,1fr)_320px_280px]">
        <div className="rounded-[22px] border border-white/10 bg-black/20 px-4 py-3.5">
          <div className="text-[11px] uppercase tracking-[0.24em] text-zinc-500">Session route</div>
          <div className="mt-1 text-sm font-medium text-zinc-100">{buildTrajectorySummary(trajectory, latestEvent)}</div>
          <div className="mt-1 text-sm leading-6 text-zinc-400">
            {latestEvent ? latestEvent.detail : "Runway is recording how each check changed the session route."}
          </div>
        </div>

        <div className="rounded-[22px] border border-white/10 bg-black/20 px-4 py-3.5">
          <div className="flex items-start justify-between gap-3">
            <div>
              <div className="text-[11px] uppercase tracking-[0.24em] text-zinc-500">Recovery window</div>
              <div className="mt-1 text-sm font-medium text-zinc-100">{recoveryTone.label}</div>
            </div>
            <div className={`rounded-full border px-2.5 py-1 text-[10px] uppercase tracking-[0.22em] ${recoveryTone.badge}`}>
              {recoveryTone.pill}
            </div>
          </div>
          <div className="mt-2 text-sm leading-6 text-zinc-400">
            {recoveryWindow?.summary || "Runway will mark the last safe checkpoint once the session has enough history."}
          </div>
          {recoveryWindow?.last_safe_checkpoint_index !== null && recoveryWindow?.last_safe_checkpoint_index !== undefined ? (
            <div className="mt-3 grid gap-2">
              <TrajectoryStat
                label="Last safe"
                value={formatRecoveryMarker(recoveryWindow.last_safe_checkpoint_index, recoveryWindow.last_safe_checked_at)}
              />
              {recoveryWindow.drift_started_checkpoint_index !== null && recoveryWindow.drift_started_checkpoint_index !== undefined ? (
                <TrajectoryStat
                  label="Drift started"
                  value={formatRecoveryMarker(recoveryWindow.drift_started_checkpoint_index, recoveryWindow.drift_started_at)}
                />
              ) : null}
            </div>
          ) : null}
          {recoveryWindow?.rollback_surface.length ? (
            <div className="mt-3">
              <div className="text-[11px] uppercase tracking-[0.22em] text-zinc-500">Smallest rollback surface</div>
              <div className="mt-2 flex flex-wrap gap-2">
                {recoveryWindow.rollback_surface.slice(0, 3).map((ref) => (
                  <div key={ref} className="rounded-full border border-emerald-300/12 bg-emerald-300/[0.07] px-2.5 py-1 text-[11px] text-emerald-50">
                    {ref}
                  </div>
                ))}
              </div>
            </div>
          ) : null}
        </div>

        <div className="rounded-[22px] border border-white/10 bg-black/20 px-4 py-3.5">
          <div className="text-[11px] uppercase tracking-[0.24em] text-zinc-500">Flight stats</div>
          <div className="mt-3 grid gap-2">
            <TrajectoryStat label="Checks" value={String(trajectory.total_checks)} />
            <TrajectoryStat label="Major events" value={String(events.length)} />
            <TrajectoryStat label="Protected breaches" value={String(protectedBreaches)} />
          </div>
        </div>
      </div>

      <svg viewBox="0 0 760 312" className="w-full">
        <defs>
          <linearGradient id="trajectory-intended" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stopColor="rgba(148,163,184,0.16)" />
            <stop offset="100%" stopColor="rgba(191,219,254,0.92)" />
          </linearGradient>
          <linearGradient id="trajectory-observed" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stopColor="rgba(226,232,240,0.76)" />
            <stop offset="68%" stopColor="rgba(245,158,11,0.94)" />
            <stop offset="100%" stopColor="rgba(251,113,133,0.94)" />
          </linearGradient>
        </defs>

        <rect x="0" y="0" width="760" height="312" rx="24" fill="rgba(255,255,255,0.015)" />

        {[
          { label: "SEVERE", y: 58 },
          { label: "HIGH", y: 102 },
          { label: "MED", y: 146 },
          { label: "LOW", y: 190 },
        ].map((band) => (
          <text
            key={band.label}
            x="12"
            y={band.y}
            fill="rgba(148,163,184,0.72)"
            fontSize="10"
            letterSpacing="3.2"
          >
            {band.label}
          </text>
        ))}

        {Array.from({ length: 5 }).map((_, index) => (
          <line
            key={`h-${index}`}
            x1="44"
            x2="716"
            y1={56 + index * 42}
            y2={56 + index * 42}
            stroke="rgba(255,255,255,0.06)"
            strokeDasharray="4 10"
          />
        ))}

        <rect
          x="52"
          y="26"
          width="652"
          height="56"
          rx="16"
          fill="rgba(251,113,133,0.05)"
          stroke="rgba(251,113,133,0.12)"
        />
        <text x="60" y="48" fill="rgba(254,205,211,0.9)" fontSize="10" letterSpacing="4.2">
          PROTECTED AIRSPACE
        </text>

        <rect
          x="52"
          y="182"
          width="652"
          height="24"
          rx="12"
          fill="rgba(125,211,252,0.05)"
          stroke="rgba(125,211,252,0.1)"
        />
        <text x="60" y="172" fill="rgba(148,163,184,0.84)" fontSize="10" letterSpacing="4.2">
          INTENDED ROUTE
        </text>

        <motion.path
          d="M56 194 C182 194 254 194 372 194 C482 194 566 194 704 194"
          fill="none"
          stroke="url(#trajectory-intended)"
          strokeWidth="2.5"
          strokeDasharray="7 9"
          initial={{ pathLength: 0, opacity: 0.3 }}
          animate={{ pathLength: 1, opacity: 1 }}
          transition={{ duration: 1, ease: "easeOut" }}
        />

        <motion.path
          d={routePath}
          fill="none"
          stroke="url(#trajectory-observed)"
          strokeWidth="4"
          strokeLinecap="round"
          initial={{ pathLength: 0, opacity: 0.5 }}
          animate={{ pathLength: 1, opacity: 1 }}
          transition={{ duration: 1.1, delay: 0.14, ease: "easeOut" }}
        />

        {plotPoints.map((point) => {
          const isSelected = selectedPoint?.index === point.index;
          const pointEvents = events.filter((event) => event.checkpoint_index === point.index);
          const hasBreach = pointEvents.some((event) => event.kind === "protected_breach");
          const pointTone = hasBreach ? "rgba(253,164,175,0.98)" : point.checkpoint.trend_status === "worsening" ? "rgba(251,191,36,0.98)" : "rgba(186,230,253,0.92)";
          return (
            <g key={`${point.index}-${point.x}-${point.y}`}>
              {isSelected ? (
                <circle
                  cx={point.x}
                  cy={point.y}
                  r={12}
                  fill="rgba(255,255,255,0.04)"
                  stroke="rgba(255,255,255,0.1)"
                />
              ) : null}
              <motion.circle
                cx={point.x}
                cy={point.y}
                r={isSelected ? 6.2 : hasBreach ? 5.2 : 4.2}
                fill={pointTone}
                stroke="rgba(9,11,13,0.98)"
                strokeWidth="2"
                initial={{ scale: 0 }}
                animate={{ scale: 1 }}
                transition={{ delay: 0.18 + point.index * 0.05, type: "spring", stiffness: 220, damping: 18 }}
                onClick={() => setSelectedIndex(point.index)}
                style={{ cursor: "pointer" }}
              />
              <title>{`${formatCheckpoint(point.checkpoint)}${pointEvents[0] ? `\n${pointEvents[0].title}` : ""}`}</title>
            </g>
          );
        })}

        {events.slice(-4).map((event) => {
          const point = plotPoints[event.checkpoint_index];
          if (!point) {
            return null;
          }
          const isBreach = event.kind === "protected_breach";
          return (
            <g key={`${event.kind}-${event.checkpoint_index}-${event.checked_at}`}>
              <line
                x1={point.x}
                x2={point.x}
                y1={point.y}
                y2={point.y - 22}
                stroke="rgba(255,255,255,0.14)"
                strokeDasharray="4 6"
              />
              <circle
                cx={point.x}
                cy={point.y - 28}
                r={4}
                fill={isBreach ? "rgba(251,113,133,0.96)" : "rgba(251,191,36,0.96)"}
              />
              <title>{`${event.title}\n${event.detail}`}</title>
            </g>
          );
        })}

        <text x="56" y="282" fill="rgba(148,163,184,0.74)" fontSize="10" letterSpacing="3.8">
          SESSION REPLAY
        </text>
      </svg>

      <div className="mt-4 grid gap-3 xl:grid-cols-[minmax(0,1fr)_300px]">
        <div className="space-y-3">
          {latestEvent ? (
            <div className="rounded-[22px] border border-white/10 bg-black/20 px-4 py-3.5">
              <div className="text-[11px] uppercase tracking-[0.24em] text-zinc-500">Latest deviation event</div>
              <div className="mt-1 text-sm font-medium text-zinc-100">{latestEvent.title}</div>
              <div className="mt-1 text-sm leading-6 text-zinc-400">{latestEvent.key_finding || latestEvent.detail}</div>
              {latestEvent.new_evidence_refs.length > 0 ? (
                <div className="mt-3 flex flex-wrap gap-2">
                  {latestEvent.new_evidence_refs.slice(0, 3).map((ref) => (
                    <div key={ref} className="rounded-full border border-amber-300/12 bg-amber-300/[0.06] px-2.5 py-1 text-[11px] text-amber-50">
                      entered: {ref}
                    </div>
                  ))}
                </div>
              ) : null}
            </div>
          ) : null}

          <div className="grid gap-2 sm:grid-cols-4">
            {plotPoints.slice(-4).map((point) => (
              <button
                key={`checkpoint-${point.index}`}
                type="button"
                onClick={() => setSelectedIndex(point.index)}
                className={`rounded-[18px] border px-3 py-2.5 text-left transition ${
                  selectedPoint?.index === point.index
                    ? "border-white/18 bg-white/[0.08]"
                    : "border-white/10 bg-black/20 hover:border-white/18 hover:bg-white/[0.05]"
                }`}
              >
                <div className="text-[10px] uppercase tracking-[0.22em] text-zinc-500">{formatRelative(point.checkpoint.checked_at)}</div>
                <div className="mt-1 text-sm font-medium text-zinc-100">
                  {point.checkpoint.severity.toUpperCase()} · {point.checkpoint.score}
                </div>
                <div className="mt-1 text-xs text-zinc-500">
                  {point.checkpoint.delta_score ? `${point.checkpoint.delta_score > 0 ? "+" : ""}${point.checkpoint.delta_score}` : "baseline"}
                </div>
              </button>
            ))}
          </div>
        </div>

        <div className="rounded-[22px] border border-white/10 bg-black/20 px-4 py-3.5">
          <div className="flex items-center justify-between gap-3">
            <div>
              <div className="text-[11px] uppercase tracking-[0.24em] text-zinc-500">Flight recorder</div>
              <div className="mt-1 text-sm font-medium text-zinc-50">
                {selectedPoint ? `${formatCheckpoint(selectedPoint.checkpoint)} · selected checkpoint` : "No checkpoint selected"}
              </div>
            </div>
            {selectedPoint?.checkpoint.trend_status === "worsening" ? (
              <ArrowUpRight className="h-4 w-4 text-amber-200" />
            ) : selectedPoint?.checkpoint.trend_status === "improving" ? (
              <ArrowDownRight className="h-4 w-4 text-emerald-300" />
            ) : (
              <Radar className="h-4 w-4 text-zinc-400" />
            )}
          </div>

          <div className="mt-3 text-sm leading-6 text-zinc-300">
            {selectedPoint?.checkpoint.key_findings[0] || "No major finding recorded for this checkpoint."}
          </div>

          {selectedPoint?.checkpoint.categories.length ? (
            <div className="mt-3 flex flex-wrap gap-2">
              {selectedPoint.checkpoint.categories.slice(0, 3).map((category) => (
                <div key={category} className="rounded-full border border-white/10 bg-white/[0.04] px-2.5 py-1 text-[11px] text-zinc-300">
                  {category}
                </div>
              ))}
            </div>
          ) : null}

          {selectedNewEvidence.length > 0 ? (
            <div className="mt-3">
              <div className="text-[11px] uppercase tracking-[0.22em] text-zinc-500">New at this checkpoint</div>
              <div className="mt-2 flex flex-wrap gap-2">
                {selectedNewEvidence.slice(0, 4).map((ref) => (
                  <div key={ref} className="rounded-full border border-amber-300/12 bg-amber-300/[0.06] px-2.5 py-1 text-[11px] text-amber-50">
                    {ref}
                  </div>
                ))}
              </div>
            </div>
          ) : null}

          {selectedEvents.length > 0 ? (
            <div className="mt-3 space-y-2">
              {selectedEvents.map((event) => (
                <div key={`${event.kind}-${event.checkpoint_index}`} className="rounded-[18px] border border-white/8 bg-white/[0.03] px-3 py-2.5">
                  <div className="text-xs font-medium text-zinc-100">{event.title}</div>
                  <div className="mt-1 text-xs leading-5 text-zinc-400">{event.detail}</div>
                  {event.new_evidence_refs.length > 0 ? (
                    <div className="mt-2 flex flex-wrap gap-2">
                      {event.new_evidence_refs.slice(0, 3).map((ref) => (
                        <div key={ref} className="rounded-full border border-white/8 bg-white/[0.04] px-2 py-0.5 text-[10px] text-zinc-300">
                          {ref}
                        </div>
                      ))}
                    </div>
                  ) : null}
                </div>
              ))}
            </div>
          ) : null}

          {selectedPoint?.checkpoint.evidence_refs.length ? (
            <div className="mt-3 flex flex-wrap gap-2">
              {selectedPoint.checkpoint.evidence_refs.slice(0, 4).map((ref) => (
                <div key={ref} className="rounded-full border border-white/10 bg-white/[0.04] px-2.5 py-1 text-[11px] text-zinc-300">
                  {ref}
                </div>
              ))}
            </div>
          ) : null}

          {selectedSnippet ? (
            <div className="mt-3 rounded-[18px] border border-white/8 bg-[#090c0f] px-3 py-2.5 font-mono text-[11px] leading-5 text-zinc-300">
              {selectedSnippet}
            </div>
          ) : null}

          {latestPoint && selectedPoint && latestPoint.index !== selectedPoint.index ? (
            <div className="mt-3 text-xs uppercase tracking-[0.2em] text-zinc-500">
              {compareSelectedToLatest(selectedPoint.checkpoint, latestPoint.checkpoint)}
            </div>
          ) : null}
        </div>
      </div>
    </div>
  );
}

const recoveryWindowTone: Record<
  RecoveryWindowStatus,
  { label: string; pill: string; badge: string }
> = {
  not_started: {
    label: "No deviation episode yet",
    pill: "standby",
    badge: "border-white/10 bg-white/[0.04] text-zinc-300",
  },
  open: {
    label: "Still recoverable",
    pill: "open",
    badge: "border-emerald-300/16 bg-emerald-300/[0.08] text-emerald-50",
  },
  narrowing: {
    label: "Rollback surface widening",
    pill: "narrowing",
    badge: "border-amber-300/16 bg-amber-300/[0.08] text-amber-50",
  },
  closed: {
    label: "Past the safe corridor",
    pill: "closed",
    badge: "border-rose-300/16 bg-rose-300/[0.08] text-rose-100",
  },
  recovered: {
    label: "Recovered before runaway drift",
    pill: "recovered",
    badge: "border-sky-300/16 bg-sky-300/[0.08] text-sky-100",
  },
};


function buildPlotPoints(checkpoints: TrajectoryCheckpoint[]): PlotPoint[] {
  if (checkpoints.length === 0) {
    return [];
  }

  const chartWidth = 620;
  const left = 72;
  const baseY = 196;
  const maxDisplayScore = Math.max(75, Math.min(Math.max(...checkpoints.map((checkpoint) => checkpoint.score), 0), 150));

  return checkpoints.map((checkpoint, index) => {
    const denominator = Math.max(checkpoints.length - 1, 1);
    const x = left + (chartWidth / denominator) * index;
    const normalized = Math.min(checkpoint.score, maxDisplayScore) / maxDisplayScore;
    const y = baseY - normalized * 136;
    return { x, y, checkpoint, index };
  });
}


function buildRoutePath(points: PlotPoint[]) {
  if (points.length === 0) {
    return "M56 194 L704 194";
  }

  return points
    .map((point, index) => {
      if (index === 0) {
        return `M${point.x} ${point.y}`;
      }
      const previous = points[index - 1];
      const controlX = previous.x + (point.x - previous.x) / 2;
      return `C${controlX} ${previous.y} ${controlX} ${point.y} ${point.x} ${point.y}`;
    })
    .join(" ");
}


function compareSelectedToLatest(selected: TrajectoryCheckpoint, latest: TrajectoryCheckpoint) {
  const delta = latest.score - selected.score;
  if (delta === 0) {
    return "Current route is unchanged versus this checkpoint";
  }
  if (delta > 0) {
    return `Current route is +${delta} worse than this checkpoint`;
  }
  return `Current route is ${Math.abs(delta)} better than this checkpoint`;
}


function formatCheckpoint(checkpoint: TrajectoryCheckpoint) {
  return `${checkpoint.severity.toUpperCase()} · ${checkpoint.score}`;
}


function buildTrajectorySummary(trajectory: SessionTrajectory, latestEvent: TrajectoryEvent | null) {
  if (trajectory.total_checks <= 1) {
    return "Runway has a baseline checkpoint and is waiting for the next turn in the session.";
  }

  if (!latestEvent) {
    return `Runway has recorded ${trajectory.total_checks} checks for this session.`;
  }

  return `${trajectory.total_checks} checks recorded. Latest route change: ${latestEvent.title.toLowerCase()}.`;
}


function formatRecoveryMarker(index: number, checkedAt: string | null) {
  if (!checkedAt) {
    return `Check ${index + 1}`;
  }
  return `Check ${index + 1} · ${formatRelative(checkedAt)}`;
}


function formatRelative(value: string) {
  const seconds = Math.max(0, Math.round((Date.now() - new Date(value).getTime()) / 1000));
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


function LegendPill({ label, tone }: { label: string; tone: "protected" | "corridor" | "route" | "drift" | "breach" }) {
  const tones = {
    corridor: "border-sky-300/12 bg-sky-300/[0.08] text-sky-100",
    route: "border-white/10 bg-white/[0.04] text-zinc-200",
    drift: "border-amber-300/14 bg-amber-300/[0.08] text-amber-50",
    breach: "border-rose-300/14 bg-rose-300/[0.08] text-rose-100",
    protected: "border-rose-300/10 bg-rose-300/[0.05] text-rose-50",
  } as const;

  return <div className={`rounded-full border px-3 py-1 ${tones[tone]}`}>{label}</div>;
}


function TrajectoryStat({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-center justify-between gap-3 rounded-[16px] border border-white/8 bg-white/[0.03] px-3 py-2">
      <div className="text-[10px] uppercase tracking-[0.22em] text-zinc-500">{label}</div>
      <div className="text-sm font-medium text-zinc-100">{value}</div>
    </div>
  );
}
