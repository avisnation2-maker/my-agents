import { createFileRoute } from "@tanstack/react-router";
import { useEffect, useRef, useState } from "react";

type Specialist = { name: string; job: string };

type ChatMessage = { role: "user" | "assistant" | "error"; text: string };

const sleep = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

const detailOf = async (response: Response): Promise<string> => {
  const body: unknown = await response.json().catch(() => null);
  if (body && typeof body === "object" && "detail" in body) {
    const detail = (body as { detail: unknown }).detail;
    if (typeof detail === "string" && detail.trim() !== "") return detail;
  }
  return `The request failed (${response.status}).`;
};

const useRoster = () => {
  const [specialists, setSpecialists] = useState<Specialist[]>([]);
  useEffect(() => {
    fetch("/api/team")
      .then((response) => (response.ok ? response.json() : Promise.reject(new Error(String(response.status)))))
      .then((data: { specialists?: Specialist[] }) => setSpecialists(data.specialists ?? []))
      .catch(() => setSpecialists([]));
  }, []);
  return specialists;
};

const BUBBLE: Record<ChatMessage["role"], string> = {
  user: "self-end bg-blue-600 text-white",
  assistant: "self-start bg-white text-slate-800 border border-slate-200",
  error: "self-start bg-red-50 text-red-700 border border-red-200",
};

const Home = () => {
  const specialists = useRoster();
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const sessionIdRef = useRef<string | null>(null);
  const listRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    listRef.current?.scrollTo({ top: listRef.current.scrollHeight });
  }, [messages, busy]);

  const send = async () => {
    const message = input.trim();
    if (message === "" || busy) return;
    setInput("");
    setBusy(true);
    setMessages((previous) => [...previous, { role: "user", text: message }]);
    try {
      const accepted = await fetch("/api/team/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message, session_id: sessionIdRef.current }),
      });
      if (!accepted.ok) throw new Error(await detailOf(accepted));
      const { session_id, turn_id }: { session_id: string; turn_id: string } = await accepted.json();
      sessionIdRef.current = session_id;
      for (;;) {
        await sleep(1500);
        const polled = await fetch(`/api/team/chat/${turn_id}`);
        if (!polled.ok) throw new Error(await detailOf(polled));
        const status: { status: string; reply?: string | null; error?: string | null } = await polled.json();
        if (status.status === "completed") {
          setMessages((previous) => [...previous, { role: "assistant", text: status.reply ?? "(no reply)" }]);
          break;
        }
        if (status.status === "failed") {
          setMessages((previous) => [...previous, { role: "error", text: status.error ?? "The turn failed." }]);
          break;
        }
      }
    } catch (error) {
      const text = error instanceof Error ? error.message : "The request failed.";
      setMessages((previous) => [...previous, { role: "error", text }]);
    } finally {
      setBusy(false);
    }
  };

  return (
    <main className="mx-auto flex h-full w-full max-w-3xl flex-col p-4 sm:p-6">
      <header className="mb-4">
        <h1 className="text-2xl font-semibold text-slate-900">Multi-Agent Team</h1>
        <p className="text-sm text-slate-500">
          One request, ten specialists. The Team Lead plans the work, dispatches the team in parallel, and delivers the
          combined answer.
        </p>
      </header>
      {specialists.length > 0 && (
        <div className="mb-4 flex flex-wrap gap-1.5">
          {specialists.map((specialist) => (
            <span
              key={specialist.name}
              title={specialist.job}
              className="rounded-full border border-slate-200 bg-slate-50 px-2.5 py-0.5 text-xs text-slate-600"
            >
              {specialist.name}
            </span>
          ))}
        </div>
      )}
      <div
        ref={listRef}
        className="flex min-h-0 flex-1 flex-col gap-2 overflow-y-auto rounded-lg border border-slate-200 bg-slate-100/60 p-3"
      >
        {messages.length === 0 && (
          <p className="m-auto text-center text-sm text-slate-400">
            Give the team a task, for example: "Write and review a short welcome email for a renewable-energy
            newsletter."
          </p>
        )}
        {messages.map((message, index) => (
          <div
            key={index}
            className={`max-w-[85%] rounded-xl px-3.5 py-2.5 text-sm leading-relaxed whitespace-pre-wrap ${BUBBLE[message.role]}`}
          >
            {message.text}
          </div>
        ))}
        {busy && (
          <div className="self-start rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-sm text-slate-500">
            The team is working…
          </div>
        )}
      </div>
      <form
        className="mt-3 flex gap-2"
        onSubmit={(event) => {
          event.preventDefault();
          void send();
        }}
      >
        <input
          value={input}
          onChange={(event) => setInput(event.target.value)}
          placeholder="Describe a task for the team…"
          aria-label="Message the team"
          className="min-w-0 flex-1 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm outline-none focus:border-blue-500"
        />
        <button
          type="submit"
          disabled={busy || input.trim() === ""}
          className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white disabled:opacity-40"
        >
          Send
        </button>
      </form>
    </main>
  );
};

export const Route = createFileRoute("/")({
  component: Home,
});
