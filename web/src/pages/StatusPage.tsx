import {
  useCallback,
  useEffect,
  useLayoutEffect,
  useMemo,
  useState,
} from "react";
import { Activity, Database, RefreshCw, Server } from "lucide-react";
import { Badge } from "@nous-research/ui/ui/components/badge";
import { Button } from "@nous-research/ui/ui/components/button";
import { Spinner } from "@nous-research/ui/ui/components/spinner";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { usePageHeader } from "@/contexts/usePageHeader";
import { useI18n } from "@/i18n";
import { api, type LatencyTraceRecord, type StatusResponse } from "@/lib/api";
import { PluginSlot } from "@/plugins";

function metric(value: number | null | undefined, suffix = "ms"): string {
  if (typeof value !== "number" || !Number.isFinite(value)) return "-";
  return `${Math.round(value)} ${suffix}`;
}

function integer(value: number | null | undefined): string {
  if (typeof value !== "number" || !Number.isFinite(value)) return "-";
  return String(Math.round(value));
}

function percent(value: number | null | undefined): string {
  if (typeof value !== "number" || !Number.isFinite(value)) return "-";
  return `${Math.round(value * 1000) / 10}%`;
}

function traceDuration(trace: LatencyTraceRecord, key: string): number | null {
  const value = trace.durations_ms?.[key];
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

function traceModel(trace: LatencyTraceRecord): string {
  const value = trace.metadata?.model;
  return typeof value === "string" && value ? value : "-";
}

export default function StatusPage() {
  const [data, setData] = useState<StatusResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const { t } = useI18n();
  const { setAfterTitle, setEnd } = usePageHeader();

  const load = useCallback(() => {
    setLoading(true);
    setError(null);
    api
      .getStatus()
      .then(setData)
      .catch((err) => setError(String(err)))
      .finally(() => setLoading(false));
  }, []);

  useLayoutEffect(() => {
    const running = data?.gateway_running;
    setAfterTitle(
      <span className="flex items-center gap-2">
        {loading && <Spinner className="shrink-0 text-base text-primary" />}
        <Badge tone={running ? "success" : "secondary"} className="text-[10px]">
          {running ? t.status.running : t.status.notRunning}
        </Badge>
      </span>,
    );
    setEnd(
      <Button
        type="button"
        size="sm"
        outlined
        onClick={load}
        disabled={loading}
        prefix={loading ? <Spinner /> : <RefreshCw />}
      >
        {t.common.refresh}
      </Button>,
    );
    return () => {
      setAfterTitle(null);
      setEnd(null);
    };
  }, [
    data?.gateway_running,
    load,
    loading,
    setAfterTitle,
    setEnd,
    t.common.refresh,
    t.status.notRunning,
    t.status.running,
  ]);

  useEffect(() => {
    load();
    const interval = window.setInterval(load, 10000);
    return () => window.clearInterval(interval);
  }, [load]);

  const labels = {
    agentCache: t.status.agentCache ?? "Agent cache",
    cacheHitRate: t.status.cacheHitRate ?? "Hit rate",
    cacheHits: t.status.cacheHits ?? "Hits",
    cacheMisses: t.status.cacheMisses ?? "Misses",
    cacheSize: t.status.cacheSize ?? "Cache size",
    firstTokenP50: t.status.firstTokenP50 ?? "First token p50",
    firstTokenP95: t.status.firstTokenP95 ?? "First token p95",
    latency: t.status.latency ?? "Latency",
    llmFirstTokenP50: t.status.llmFirstTokenP50 ?? "LLM first token p50",
    recentTraces: t.status.recentTraces ?? "Recent traces",
    samples: t.status.samples ?? "Samples",
    totalP50: t.status.totalP50 ?? "Total p50",
    totalP95: t.status.totalP95 ?? "Total p95",
  };

  const latency = data?.latency;
  const recent = useMemo(
    () => (latency?.recent ?? []).slice(-30),
    [latency?.recent],
  );
  const maxRecent = Math.max(
    1,
    ...recent.map((trace) => traceDuration(trace, "first_token_ms") ?? 0),
  );
  const cache = data?.agent_cache ?? {};

  return (
    <div className="flex flex-col gap-5">
      <PluginSlot name="status:top" />

      {error && (
        <div className="border border-destructive/25 bg-destructive/10 px-4 py-3 text-sm text-destructive">
          {error}
        </div>
      )}

      <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
        <Card>
          <CardHeader className="px-4 py-3">
            <CardTitle className="flex items-center gap-2 text-sm">
              <Server className="h-4 w-4" />
              {t.status.gateway}
            </CardTitle>
          </CardHeader>
          <CardContent className="px-4 pb-4">
            <div className="text-2xl font-semibold">
              {data?.gateway_running ? t.status.running : t.status.notRunning}
            </div>
            <div className="mt-2 grid grid-cols-2 gap-2 text-xs text-muted-foreground">
              <span>{t.status.pid}</span>
              <span className="text-right">{data?.gateway_pid ?? "-"}</span>
              <span>{t.status.agent}</span>
              <span className="text-right">{integer(data?.active_agents)}</span>
              <span>{t.status.activeSessions}</span>
              <span className="text-right">{integer(data?.active_sessions)}</span>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="px-4 py-3">
            <CardTitle className="flex items-center gap-2 text-sm">
              <Activity className="h-4 w-4" />
              {labels.latency}
            </CardTitle>
          </CardHeader>
          <CardContent className="px-4 pb-4">
            <div className="text-2xl font-semibold">
              {metric(latency?.recent_p50_ms)}
            </div>
            <div className="mt-2 grid grid-cols-2 gap-2 text-xs text-muted-foreground">
              <span>{labels.firstTokenP95}</span>
              <span className="text-right">{metric(latency?.recent_p95_ms)}</span>
              <span>{labels.samples}</span>
              <span className="text-right">{integer(latency?.samples)}</span>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="px-4 py-3">
            <CardTitle className="flex items-center gap-2 text-sm">
              <Activity className="h-4 w-4" />
              {labels.totalP50}
            </CardTitle>
          </CardHeader>
          <CardContent className="px-4 pb-4">
            <div className="text-2xl font-semibold">
              {metric(latency?.total_p50_ms)}
            </div>
            <div className="mt-2 grid grid-cols-2 gap-2 text-xs text-muted-foreground">
              <span>{labels.totalP95}</span>
              <span className="text-right">{metric(latency?.total_p95_ms)}</span>
              <span>{labels.llmFirstTokenP50}</span>
              <span className="text-right">{metric(latency?.llm_first_token_p50_ms)}</span>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="px-4 py-3">
            <CardTitle className="flex items-center gap-2 text-sm">
              <Database className="h-4 w-4" />
              {labels.agentCache}
            </CardTitle>
          </CardHeader>
          <CardContent className="px-4 pb-4">
            <div className="text-2xl font-semibold">
              {percent(cache.hit_rate)}
            </div>
            <div className="mt-2 grid grid-cols-2 gap-2 text-xs text-muted-foreground">
              <span>{labels.cacheHits}</span>
              <span className="text-right">{integer(cache.hits)}</span>
              <span>{labels.cacheMisses}</span>
              <span className="text-right">{integer(cache.misses)}</span>
              <span>{labels.cacheSize}</span>
              <span className="text-right">{integer(cache.size)}</span>
            </div>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader className="px-4 py-3">
          <CardTitle className="text-sm">{labels.recentTraces}</CardTitle>
        </CardHeader>
        <CardContent className="px-4 pb-4">
          <div className="mb-4 flex h-32 items-end gap-1 border-b border-border/70">
            {recent.length === 0 ? (
              <div className="flex h-full w-full items-center justify-center text-sm text-muted-foreground">
                -
              </div>
            ) : (
              recent.map((trace, index) => {
                const value = traceDuration(trace, "first_token_ms") ?? 0;
                const height = Math.max(4, Math.round((value / maxRecent) * 100));
                return (
                  <div
                    key={`${trace.trace_id ?? "trace"}-${index}`}
                    className="min-w-2 flex-1 bg-primary/70"
                    style={{ height: `${height}%` }}
                    title={`${metric(value)} · ${trace.source ?? "-"}`}
                  />
                );
              })
            )}
          </div>

          <div className="overflow-x-auto">
            <table className="w-full min-w-[620px] text-left text-xs">
              <thead className="border-b border-border text-muted-foreground">
                <tr>
                  <th className="py-2 pr-3 font-medium">time</th>
                  <th className="py-2 pr-3 font-medium">source</th>
                  <th className="py-2 pr-3 font-medium">model</th>
                  <th className="py-2 pr-3 text-right font-medium">{labels.firstTokenP50}</th>
                  <th className="py-2 pr-3 text-right font-medium">{labels.totalP50}</th>
                  <th className="py-2 text-right font-medium">status</th>
                </tr>
              </thead>
              <tbody>
                {recent
                  .slice()
                  .reverse()
                  .map((trace, index) => (
                    <tr key={`${trace.trace_id ?? "trace"}-row-${index}`} className="border-b border-border/40">
                      <td className="py-2 pr-3 text-muted-foreground">{trace.created_at ?? "-"}</td>
                      <td className="py-2 pr-3">{trace.source ?? "-"}</td>
                      <td className="py-2 pr-3">{traceModel(trace)}</td>
                      <td className="py-2 pr-3 text-right">{metric(traceDuration(trace, "first_token_ms"))}</td>
                      <td className="py-2 pr-3 text-right">{metric(traceDuration(trace, "total_ms"))}</td>
                      <td className="py-2 text-right">{trace.status ?? "-"}</td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>

      <PluginSlot name="status:bottom" />
    </div>
  );
}
