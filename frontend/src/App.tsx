import { useEffect, useRef, useState } from "react";

import { FlightDeck } from "./components/FlightDeck";
import { fetchConfig, fetchExamples, fetchSession, fetchTrajectory, runCheck } from "./lib/api";
import type {
  ConfigSnapshot,
  DashboardSnapshot,
  ExampleScenarioSummary,
  SessionSummary,
  SessionTrajectory,
} from "./lib/types";


const REFRESH_INTERVAL_MS = 15000;

export default function App() {
  const [examples, setExamples] = useState<ExampleScenarioSummary[]>([]);
  const [workspaceSession, setWorkspaceSession] = useState<SessionSummary | null>(null);
  const [activeSession, setActiveSession] = useState<SessionSummary | null>(null);
  const [config, setConfig] = useState<ConfigSnapshot | null>(null);
  const [snapshot, setSnapshot] = useState<DashboardSnapshot | null>(null);
  const [trajectory, setTrajectory] = useState<SessionTrajectory | null>(null);
  const [repoPathInput, setRepoPathInput] = useState("");
  const [activeRepoPath, setActiveRepoPath] = useState<string | null>(null);
  const [semantic, setSemantic] = useState(false);
  const [copied, setCopied] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isBooting, setIsBooting] = useState(true);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const copyResetRef = useRef<number | null>(null);

  useEffect(() => {
    let active = true;

    async function bootstrap() {
      setIsBooting(true);
      setError(null);
      try {
        const [loadedExamples, loadedWorkspace] = await Promise.all([fetchExamples(), fetchSession()]);
        if (!active) {
          return;
        }
        setExamples(loadedExamples);
        setWorkspaceSession(loadedWorkspace);

        const initialPath = loadedExamples[0]?.repo_path || loadedWorkspace.repo_root;
        setRepoPathInput(initialPath);
        setActiveRepoPath(initialPath);
      } catch (bootstrapError) {
        if (!active) {
          return;
        }
        setError(bootstrapError instanceof Error ? bootstrapError.message : "Unable to initialize Runway.");
      } finally {
        if (active) {
          setIsBooting(false);
        }
      }
    }

    void bootstrap();

    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    if (!activeRepoPath) {
      return;
    }

    let active = true;

    async function loadRepo(showSpinner: boolean) {
      if (showSpinner) {
        setIsBooting(true);
      } else {
        setIsRefreshing(true);
      }

      setError(null);
      try {
        const [loadedSession, loadedConfig] = await Promise.all([
          fetchSession(activeRepoPath),
          fetchConfig(activeRepoPath),
        ]);
        const loadedSnapshot = await runCheck({ repo_path: activeRepoPath, semantic, persist_state: true });
        const loadedTrajectory = await fetchTrajectory(activeRepoPath);
        if (!active) {
          return;
        }
        setActiveSession(loadedSession);
        setConfig(loadedConfig);
        setSnapshot(loadedSnapshot);
        setTrajectory(loadedTrajectory);
      } catch (loadError) {
        if (!active) {
          return;
        }
        setError(loadError instanceof Error ? loadError.message : "Unable to load Runway data.");
      } finally {
        if (!active) {
          return;
        }
        setIsBooting(false);
        setIsRefreshing(false);
      }
    }

    void loadRepo(true);
    const intervalId = window.setInterval(() => {
      void loadRepo(false);
    }, REFRESH_INTERVAL_MS);

    return () => {
      active = false;
      window.clearInterval(intervalId);
    };
  }, [activeRepoPath, semantic]);

  async function handleCopyPrompt() {
    if (!snapshot) {
      return;
    }

    try {
      await navigator.clipboard.writeText(snapshot.reanchor_prompt);
      setCopied(true);
      if (copyResetRef.current) {
        window.clearTimeout(copyResetRef.current);
      }
      copyResetRef.current = window.setTimeout(() => {
        setCopied(false);
      }, 1400);
    } catch {
      setCopied(false);
    }
  }

  function handleApplyRepoPath() {
    const nextPath = repoPathInput.trim();
    if (!nextPath) {
      return;
    }
    setActiveRepoPath(nextPath);
  }

  function handleSelectExample(repoPath: string) {
    setRepoPathInput(repoPath);
    setActiveRepoPath(repoPath);
  }

  function handleUseWorkspace() {
    if (!workspaceSession) {
      return;
    }
    setRepoPathInput(workspaceSession.repo_root);
    setActiveRepoPath(workspaceSession.repo_root);
  }

  async function handleRefresh() {
    if (!activeRepoPath) {
      return;
    }

    setIsRefreshing(true);
    setError(null);
    try {
      const [loadedSession, loadedConfig] = await Promise.all([
        fetchSession(activeRepoPath),
        fetchConfig(activeRepoPath),
      ]);
      const loadedSnapshot = await runCheck({ repo_path: activeRepoPath, semantic, persist_state: true });
      const loadedTrajectory = await fetchTrajectory(activeRepoPath);
      setActiveSession(loadedSession);
      setConfig(loadedConfig);
      setSnapshot(loadedSnapshot);
      setTrajectory(loadedTrajectory);
    } catch (refreshError) {
      setError(refreshError instanceof Error ? refreshError.message : "Unable to refresh Runway.");
    } finally {
      setIsRefreshing(false);
    }
  }

  return (
    <FlightDeck
      workspaceSession={workspaceSession}
      activeSession={activeSession}
      config={config}
      snapshot={snapshot}
      trajectory={trajectory}
      examples={examples}
      repoPathInput={repoPathInput}
      semantic={semantic}
      copied={copied}
      isLoading={isBooting}
      isRefreshing={isRefreshing}
      error={error}
      onRepoPathChange={setRepoPathInput}
      onApplyRepoPath={handleApplyRepoPath}
      onSelectExample={handleSelectExample}
      onUseWorkspace={handleUseWorkspace}
      onToggleSemantic={() => setSemantic((current) => !current)}
      onRefresh={() => void handleRefresh()}
      onCopyPrompt={() => void handleCopyPrompt()}
    />
  );
}
