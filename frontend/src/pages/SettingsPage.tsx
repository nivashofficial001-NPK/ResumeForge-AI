import { useEffect, useState } from "react";
import { useOutletContext } from "react-router-dom";
import { Database, Download, KeyRound, Save, ShieldCheck, Trash2 } from "lucide-react";
import {
  clearAllLocalData,
  exportAllDataJson,
  extractErrorMessage,
  fetchAIStatus,
  fetchSettings,
  updateSettings,
} from "@/lib/api";
import { formatBytes } from "@/lib/utils";
import type { AppSettings } from "@/types";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

export function SettingsPage() {
  const outlet = useOutletContext<{ setAiAvailable?: (val: boolean) => void }>();
  const [settings, setSettings] = useState<AppSettings | null>(null);
  const [geminiApiKey, setGeminiApiKey] = useState("");
  const [geminiModel, setGeminiModel] = useState("gemini-3.5-flash-lite");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [confirmClearOpen, setConfirmClearOpen] = useState(false);

  const loadSettings = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await fetchSettings();
      setSettings(data);
      setGeminiModel(data.gemini_model);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadSettings();
  }, []);

  const handleSave = async () => {
    setSaving(true);
    setError(null);
    setStatusMessage(null);
    try {
      const updated = await updateSettings({
        gemini_model: geminiModel,
        gemini_api_key: geminiApiKey.trim() || undefined,
      });
      setSettings(updated);
      setGeminiApiKey("");
      const ai = await fetchAIStatus();
      outlet?.setAiAvailable?.(ai.available);
      setStatusMessage(
        ai.available
          ? `Gemini API connected (${ai.model}).`
          : `Settings saved. ${ai.message}`
      );
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const handleClearKey = async () => {
    setSaving(true);
    setError(null);
    setStatusMessage(null);
    try {
      const updated = await updateSettings({
        gemini_model: geminiModel,
        clear_api_key: true,
      });
      setSettings(updated);
      setGeminiApiKey("");
      outlet?.setAiAvailable?.(false);
      setStatusMessage("Gemini API key removed from local settings.");
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const handleExportJson = async () => {
    try {
      const data = await exportAllDataJson();
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = "resumeforge_backup.json";
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
      setStatusMessage("Exported all resumes as JSON backup.");
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleClearData = async () => {
    try {
      await clearAllLocalData();
      setConfirmClearOpen(false);
      await loadSettings();
      setStatusMessage("All local resumes, saved jobs, and activity logs have been deleted.");
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-navy-900">Settings</h1>
        <p className="mt-1 text-sm text-slate-500">
          Configure Google Gemini API access, inspect local SQLite storage, and manage your data.
        </p>
      </div>

      {error && <Alert variant="destructive">{error}</Alert>}
      {statusMessage && <Alert variant="success">{statusMessage}</Alert>}

      {/* Gemini API Config */}
      <Card>
        <CardHeader>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <CardTitle className="flex items-center gap-2">
                <KeyRound className="h-4 w-4 text-blue-600" />
                Google Gemini API Configuration
              </CardTitle>
              <CardDescription>
                Powers AI writing suggestions, AI ATS score checker, and resume optimization.
              </CardDescription>
            </div>
            <Badge variant={settings?.gemini_api_key_configured ? "success" : "secondary"}>
              {settings?.gemini_api_key_configured
                ? `Key saved (${settings.gemini_api_key_masked})`
                : "No key configured"}
            </Badge>
          </div>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <Label htmlFor="gemini-api-key">Gemini API Key</Label>
              <Input
                id="gemini-api-key"
                type="password"
                autoComplete="off"
                className="mt-1.5"
                value={geminiApiKey}
                onChange={(e) => setGeminiApiKey(e.target.value)}
                placeholder={
                  settings?.gemini_api_key_configured
                    ? "Enter a new key to replace saved key"
                    : "AIza..."
                }
              />
            </div>
            <div>
              <Label htmlFor="gemini-model">Model Name</Label>
              <Input
                id="gemini-model"
                className="mt-1.5"
                value={geminiModel}
                onChange={(e) => setGeminiModel(e.target.value)}
                placeholder="gemini-3.5-flash-lite"
              />
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-1.5 text-xs">
            <span className="text-slate-500 mr-1">Model presets:</span>
            {["gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-3-flash-preview", "gemini-flash-lite-latest"].map((m) => (
              <button
                key={m}
                type="button"
                onClick={() => setGeminiModel(m)}
                className={`rounded-md border px-2 py-0.5 transition ${
                  geminiModel === m
                    ? "border-blue-600 bg-blue-50 text-blue-700 font-medium"
                    : "border-slate-200 bg-white text-slate-600 hover:bg-slate-50"
                }`}
              >
                {m}
              </button>
            ))}
          </div>

          <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs text-slate-600 space-y-1">
            <p className="font-semibold text-navy-900">How to get a Gemini API Key</p>
            <p>
              1. Visit{" "}
              <a
                href="https://aistudio.google.com/apikey"
                target="_blank"
                rel="noreferrer"
                className="text-blue-700 underline"
              >
                https://aistudio.google.com/apikey
              </a>{" "}
              and create an API key.
            </p>
            <p>
              2. Paste it above and click <strong>Save &amp; Verify</strong> (or set{" "}
              <code className="rounded bg-white px-1.5 py-0.5 border border-slate-200">
                GEMINI_API_KEY
              </code>{" "}
              inside <code className="rounded bg-white px-1.5 py-0.5 border border-slate-200">.env</code>).
            </p>
            <p>
              3. Your key is stored locally in SQLite and is never returned in plain text or logged.
            </p>
          </div>

          <div className="flex flex-wrap gap-2">
            <Button onClick={handleSave} disabled={saving || loading}>
              <Save className="h-4 w-4" />
              {saving ? "Saving..." : "Save & Verify Gemini Key"}
            </Button>
            {settings?.gemini_api_key_configured && (
              <Button variant="outline" onClick={handleClearKey} disabled={saving}>
                Remove Key
              </Button>
            )}
          </div>
        </CardContent>
      </Card>

      {/* Local Storage Info */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Database className="h-4 w-4 text-blue-600" />
            Local Storage & Application Info
          </CardTitle>
          <CardDescription>Everything stays on your local machine unless you run a Gemini AI action.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-2 gap-4 sm:grid-cols-4 text-sm">
            <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
              <p className="text-[11px] text-slate-500">Version</p>
              <p className="font-semibold text-navy-900">{settings?.app_version || "1.0.0"}</p>
            </div>
            <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
              <p className="text-[11px] text-slate-500">Database Size</p>
              <p className="font-semibold text-navy-900">
                {settings ? formatBytes(settings.database_size_bytes) : "—"}
              </p>
            </div>
            <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
              <p className="text-[11px] text-slate-500">Resumes Stored</p>
              <p className="font-semibold text-navy-900">{settings?.total_resumes ?? 0}</p>
            </div>
            <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
              <p className="text-[11px] text-slate-500">Saved Jobs</p>
              <p className="font-semibold text-navy-900">{settings?.total_jobs ?? 0}</p>
            </div>
          </div>

          <Alert variant="neutral">
            <ShieldCheck className="h-4 w-4 shrink-0 mt-0.5 text-blue-600" />
            <p className="text-xs leading-relaxed">
              {settings?.privacy_note ||
                "All resumes and settings are stored locally in SQLite without telemetry."}
            </p>
          </Alert>
        </CardContent>
      </Card>

      {/* Data Controls */}
      <Card className="border-red-100">
        <CardHeader>
          <CardTitle>Data Backup & Deletion</CardTitle>
          <CardDescription>Export a JSON backup or wipe all local records.</CardDescription>
        </CardHeader>
        <CardContent className="flex flex-wrap gap-3">
          <Button variant="outline" onClick={handleExportJson}>
            <Download className="h-4 w-4" />
            Export All Resumes (JSON)
          </Button>
          <Button variant="destructive" onClick={() => setConfirmClearOpen(true)}>
            <Trash2 className="h-4 w-4" />
            Delete All Local Data
          </Button>
        </CardContent>
      </Card>

      <Dialog open={confirmClearOpen} onOpenChange={setConfirmClearOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Delete all local data?</DialogTitle>
            <DialogDescription>
              This permanently deletes every resume, saved job description, and activity record from
              your local SQLite database. Export a JSON backup first if you want to keep a copy.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="outline" onClick={() => setConfirmClearOpen(false)}>
              Cancel
            </Button>
            <Button variant="destructive" onClick={handleClearData}>
              Yes, Delete Everything
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
