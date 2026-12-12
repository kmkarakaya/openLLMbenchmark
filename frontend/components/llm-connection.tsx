"use client";

import { useState } from "react";
import { Card } from "./card";
import { Field } from "./field";
import { Select } from "./select";
import { getModels } from "../lib/api";
import { useAppState } from "../lib/app-state";
import type { LlmConnection } from "../lib/types";

export function LlmConnectionSettings({ onModels }: { onModels: (models: string[]) => void }) {
  const { config, setConfig, ollamaApiKey } = useAppState();
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const update = (patch: Partial<LlmConnection>) => {
    onModels([]);
    setConfig({ ...patch, model1: "", model2: "" });
    setMessage("");
    setError("");
  };
  const connect = async () => {
    setBusy(true);
    setError("");
    setMessage("");
    try {
      const models = await getModels(config.provider === "openai" ? config.providerApiKey.trim() : ollamaApiKey, config.provider, config.baseUrl.trim());
      onModels(models);
      setMessage(models.length ? `Connected. ${models.length} models available.` : "Connected, but the server returned no models.");
    } catch (exc) {
      onModels([]);
      setError(exc instanceof Error ? exc.message : String(exc));
    } finally {
      setBusy(false);
    }
  };
  const inputClass = "focus-ring w-full rounded-ui border border-border bg-white px-3 py-2 text-sm";
  return (
    <Card title="LLM Server Connection">
      <div className="grid gap-4 md:grid-cols-2">
        <Field label="API Type">
          <Select disabled={busy} value={config.provider} onChange={(e) => update({ provider: e.target.value as LlmConnection["provider"] })}>
            <option value="ollama">Ollama (cloud and local)</option>
            <option value="openai">OpenAI compatible server</option>
          </Select>
        </Field>
        {config.provider === "openai" ? <>
          <Field label="Server Base URL" helper="Include /v1 if required by your server.">
            <input disabled={busy} type="url" className={inputClass} value={config.baseUrl} onChange={(e) => update({ baseUrl: e.target.value })} placeholder="e.g. http://localhost:11434/v1" />
          </Field>
          <Field label="API Key" helper="Optional for servers without authentication. Saved only for this browser tab session.">
            <input disabled={busy} type="password" autoComplete="off" className={inputClass} value={config.providerApiKey} onChange={(e) => update({ providerApiKey: e.target.value })} />
          </Field>
          <button type="button" disabled={busy || !config.providerApiKey} className="rounded-ui border border-border px-4 py-2 text-sm disabled:opacity-50" onClick={() => update({ providerApiKey: "" })}>Clear API Key</button>
        </> : null}
      </div>
      <p className="mt-3 text-xs text-muted">Connection settings are kept for this browser tab session, including page reloads.</p>
      <button type="button" className="mt-3 rounded-ui bg-primary px-4 py-2 text-sm font-semibold text-white disabled:opacity-50" disabled={busy || (config.provider === "openai" && !config.baseUrl.trim())} onClick={() => void connect()}>
        {busy ? "Connecting..." : "Test Connection / Load Models"}
      </button>
      {message ? <p className="mt-2 text-sm" role="status">{message}</p> : null}
      {error ? <p className="mt-2 text-sm text-danger" role="alert">{error}</p> : null}
    </Card>
  );
}
