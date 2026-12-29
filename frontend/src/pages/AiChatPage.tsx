import { useEffect, useRef, useState } from "react";
import { Link, useOutletContext } from "react-router-dom";
import {
  Bot,
  Check,
  Copy,
  FileText,
  Loader2,
  Send,
  Settings,
  Sparkles,
  Trash2,
  User,
} from "lucide-react";
import { extractErrorMessage, fetchAIStatus, fetchResumes, sendAiChatMessage } from "@/lib/api";
import type { AIStatusResponse, ChatMessage, ResumeSummary } from "@/types";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Textarea } from "@/components/ui/textarea";

const STARTER_PROMPTS = [
  "Review my selected resume and suggest 3 concrete improvements.",
  "Rewrite my professional summary to sound sharper and ATS-friendly.",
  "Give me stronger action verbs for my experience bullets.",
  "Suggest which skills I should highlight for a software developer role.",
  "Ask me 5 interview questions based on my resume.",
];

interface DisplayMessage extends ChatMessage {
  id: string;
  usedFallback?: boolean;
}

export function AiChatPage() {
  const outlet = useOutletContext<{ setAiAvailable?: (val: boolean) => void }>();
  const [status, setStatus] = useState<AIStatusResponse | null>(null);
  const [resumes, setResumes] = useState<ResumeSummary[]>([]);
  const [selectedResumeId, setSelectedResumeId] = useState<string>("");
  const [messages, setMessages] = useState<DisplayMessage[]>([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const bottomRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    fetchAIStatus()
      .then((res) => {
        setStatus(res);
        outlet?.setAiAvailable?.(res.available);
      })
      .catch(() => {
        // Keep chat screen usable
      });
    fetchResumes()
      .then((list) => {
        setResumes(list);
        if (list.length > 0) setSelectedResumeId(list[0].id);
      })
      .catch(() => {
        // Optional resume context
      });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, sending]);

  const sendMessage = async (textToSend?: string) => {
    const content = (textToSend ?? input).trim();
    if (!content || sending) return;

    const userMsg: DisplayMessage = {
      id: `u-${Date.now()}`,
      role: "user",
      content,
    };
    const nextMessages = [...messages, userMsg];
    setMessages(nextMessages);
    setInput("");
    setError(null);
    setSending(true);

    try {
      const apiHistory: ChatMessage[] = nextMessages.map((m) => ({
        role: m.role,
        content: m.content,
      }));
      const res = await sendAiChatMessage({
        messages: apiHistory,
        resume_id: selectedResumeId || undefined,
      });
      setMessages((prev) => [
        ...prev,
        {
          id: `m-${Date.now()}`,
          role: "model",
          content: res.reply,
          usedFallback: res.used_fallback,
        },
      ]);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSending(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      void sendMessage();
    }
  };

  const handleCopy = async (id: string, text: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedId(id);
      setTimeout(() => setCopiedId(null), 1500);
    } catch {
      // Clipboard unavailable
    }
  };

  return (
    <div className="flex h-[calc(100vh-7rem)] flex-col gap-4 max-w-5xl mx-auto">
      {/* Header */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-navy-900 flex items-center gap-2">
            <Sparkles className="h-6 w-6 text-blue-600" />
            Gemini AI Chat
          </h1>
          <p className="mt-0.5 text-sm text-slate-500">
            Interactive career &amp; resume assistant powered by Google Gemini.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs">
            <FileText className="h-3.5 w-3.5 text-blue-600 shrink-0" />
            <label htmlFor="chat-resume-context" className="sr-only">
              Resume context
            </label>
            <select
              id="chat-resume-context"
              value={selectedResumeId}
              onChange={(e) => setSelectedResumeId(e.target.value)}
              className="bg-transparent text-xs font-medium text-slate-800 focus:outline-none max-w-[180px]"
            >
              <option value="">General Career Chat</option>
              {resumes.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.title}
                </option>
              ))}
            </select>
          </div>

          <Badge variant={status?.available ? "success" : "secondary"}>
            {status?.available ? `Gemini · ${status.model}` : "Key needed"}
          </Badge>

          {messages.length > 0 && (
            <Button variant="outline" size="sm" onClick={() => setMessages([])}>
              <Trash2 className="h-3.5 w-3.5" />
              Clear
            </Button>
          )}
        </div>
      </div>

      {status && !status.available && (
        <Alert variant="warning">
          <div className="flex-1 text-xs">{status.message}</div>
          <Button asChild size="sm" variant="outline">
            <Link to="/settings">
              <Settings className="h-3.5 w-3.5" /> Settings
            </Link>
          </Button>
        </Alert>
      )}

      {error && <Alert variant="destructive">{error}</Alert>}

      {/* Chat Container */}
      <Card className="flex flex-1 flex-col overflow-hidden">
        <div className="flex-1 overflow-y-auto p-4 sm:p-6 space-y-4 bg-slate-50/50">
          {messages.length === 0 ? (
            <div className="flex h-full flex-col items-center justify-center text-center py-6 space-y-5">
              <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-blue-600 text-white shadow-md shadow-blue-600/20">
                <Bot className="h-7 w-7" />
              </div>
              <div className="max-w-md space-y-1.5">
                <h2 className="text-lg font-semibold text-navy-900">
                  Ask Gemini anything about your resume
                </h2>
                <p className="text-xs text-slate-500 leading-relaxed">
                  Select a saved resume above for personalized feedback, bullet rewrites, tailoring
                  advice, or mock interview prep. Gemini never invents fake experience or skills.
                </p>
              </div>
              <div className="flex flex-wrap justify-center gap-2 max-w-2xl">
                {STARTER_PROMPTS.map((prompt) => (
                  <button
                    key={prompt}
                    type="button"
                    onClick={() => void sendMessage(prompt)}
                    className="rounded-full border border-slate-200 bg-white px-3.5 py-2 text-xs font-medium text-slate-700 shadow-sm transition hover:border-blue-300 hover:bg-blue-50 hover:text-blue-700"
                  >
                    {prompt}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((msg) => {
              const isUser = msg.role === "user";
              return (
                <div
                  key={msg.id}
                  className={`flex items-start gap-3 ${isUser ? "flex-row-reverse" : "flex-row"}`}
                >
                  <div
                    className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full ${
                      isUser ? "bg-navy-900 text-white" : "bg-blue-600 text-white"
                    }`}
                  >
                    {isUser ? <User className="h-4 w-4" /> : <Bot className="h-4 w-4" />}
                  </div>

                  <div
                    className={`group relative max-w-[82%] rounded-2xl px-4 py-3 text-sm leading-relaxed whitespace-pre-wrap shadow-sm ${
                      isUser
                        ? "bg-navy-900 text-white rounded-tr-sm"
                        : "bg-white border border-slate-200 text-slate-800 rounded-tl-sm"
                    }`}
                  >
                    {msg.content}
                    {!isUser && (
                      <div className="mt-2 flex items-center justify-between gap-2 border-t border-slate-100 pt-1.5 text-[11px] text-slate-400">
                        <span>{msg.usedFallback ? "Notice" : "Gemini AI"}</span>
                        <button
                          type="button"
                          onClick={() => handleCopy(msg.id, msg.content)}
                          className="inline-flex items-center gap-1 hover:text-blue-600"
                        >
                          {copiedId === msg.id ? (
                            <>
                              <Check className="h-3 w-3 text-emerald-600" /> Copied
                            </>
                          ) : (
                            <>
                              <Copy className="h-3 w-3" /> Copy
                            </>
                          )}
                        </button>
                      </div>
                    )}
                  </div>
                </div>
              );
            })
          )}

          {sending && (
            <div className="flex items-start gap-3">
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-blue-600 text-white">
                <Bot className="h-4 w-4" />
              </div>
              <div className="flex items-center gap-2 rounded-2xl rounded-tl-sm border border-slate-200 bg-white px-4 py-3 text-xs text-slate-500 shadow-sm">
                <Loader2 className="h-3.5 w-3.5 animate-spin text-blue-600" />
                Gemini is thinking...
              </div>
            </div>
          )}

          <div ref={bottomRef} />
        </div>

        {/* Input Bar */}
        <div className="border-t border-slate-200 bg-white p-3 sm:p-4">
          <div className="flex items-end gap-2">
            <Textarea
              rows={2}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Ask Gemini to rewrite a bullet, review your resume, or prep for an interview... (Enter to send)"
              className="min-h-[44px] max-h-36 resize-none"
              disabled={sending}
              aria-label="Chat message"
            />
            <Button
              type="button"
              size="lg"
              onClick={() => void sendMessage()}
              disabled={sending || !input.trim()}
              className="h-[44px] px-4 shrink-0"
              aria-label="Send message"
            >
              <Send className="h-4 w-4" />
              Send
            </Button>
          </div>
          <p className="mt-1.5 text-[11px] text-slate-400">
            Press Enter to send · Shift+Enter for a new line.
          </p>
        </div>
      </Card>
    </div>
  );
}
