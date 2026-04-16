import { useEffect, useMemo, useState, useTransition } from "react";

import {
  createThread,
  getThread,
  getThreads,
  getUserMemories,
  sendMessage,
  uploadDocument,
} from "./api";
import { ChatPanel } from "./components/ChatPanel";
import { Composer } from "./components/Composer";
import { ThreadSidebar } from "./components/ThreadSidebar";

function upsertThread(threads, incoming) {
  const filtered = threads.filter((thread) => thread.thread_id !== incoming.thread_id);
  return [incoming, ...filtered];
}

export default function App() {
  const [userId] = useState(() => {
    const existing = window.localStorage.getItem("chatbotUserId");
    if (existing) {
      return existing;
    }

    const generated = window.crypto?.randomUUID?.() ?? `user-${Date.now()}`;
    window.localStorage.setItem("chatbotUserId", generated);
    return generated;
  });
  const [threads, setThreads] = useState([]);
  const [activeThreadId, setActiveThreadId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [document, setDocument] = useState(null);
  const [memories, setMemories] = useState([]);
  const [draft, setDraft] = useState("");
  const [isSending, setIsSending] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [isPending, startTransition] = useTransition();

  useEffect(() => {
    let isMounted = true;

    async function bootstrap() {
      try {
        const memoryPayload = await getUserMemories(userId);
        if (isMounted) {
          setMemories(memoryPayload.memories ?? []);
        }

        const payload = await getThreads();
        if (!isMounted) {
          return;
        }

        const availableThreads = payload.threads ?? [];
        setThreads(availableThreads);

        if (availableThreads.length > 0) {
          await handleThreadSelect(availableThreads[0].thread_id, false);
          return;
        }

        const created = await createThread();
        if (!isMounted) {
          return;
        }

        setActiveThreadId(created.thread_id);
        setMessages(created.messages ?? []);
        setDocument(created.document ?? null);
        setThreads([
          {
            thread_id: created.thread_id,
            created_at: new Date().toISOString(),
            document: created.document ?? null,
            has_document: Boolean(created.document),
          },
        ]);
      } catch (err) {
        if (isMounted) {
          setError(err.message);
        }
      }
    }

    bootstrap();
    return () => {
      isMounted = false;
    };
  }, [userId]);

  async function refreshMemories() {
    try {
      const payload = await getUserMemories(userId);
      setMemories(payload.memories ?? []);
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleThreadSelect(threadId, showNotice = true) {
    setError("");
    try {
      const payload = await getThread(threadId);
      startTransition(() => {
        setActiveThreadId(payload.thread_id);
        setMessages(payload.messages ?? []);
        setDocument(payload.document ?? null);
      });
      if (showNotice) {
        setNotice(`Loaded thread ${threadId.slice(0, 8)}.`);
      }
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleCreateThread() {
    setError("");
    try {
      const created = await createThread();
      setActiveThreadId(created.thread_id);
      setMessages(created.messages ?? []);
      setDocument(created.document ?? null);
      setThreads((current) =>
        upsertThread(current, {
          thread_id: created.thread_id,
          created_at: new Date().toISOString(),
          document: created.document ?? null,
          has_document: Boolean(created.document),
        }),
      );
      setNotice("Started a fresh chat thread.");
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleUpload(file) {
    if (!activeThreadId || !file) {
      return;
    }

    setIsUploading(true);
    setError("");
    try {
      const payload = await uploadDocument(activeThreadId, file);
      setDocument(payload.document);
      setThreads((current) =>
        upsertThread(current, {
          thread_id: activeThreadId,
          created_at: new Date().toISOString(),
          document: payload.document,
          has_document: true,
        }),
      );
      setNotice(`Indexed ${payload.document.filename}.`);
    } catch (err) {
      setError(err.message);
    } finally {
      setIsUploading(false);
    }
  }

  async function handleSubmit(event) {
    event.preventDefault();
    const message = draft.trim();
    if (!message || !activeThreadId || isSending) {
      return;
    }

    const previousMessages = messages;
    const optimisticMessages = [...previousMessages, { role: "user", content: message }];
    setMessages(optimisticMessages);
    setDraft("");
    setIsSending(true);
    setError("");

    try {
      const payload = await sendMessage(activeThreadId, message, userId);
      setMessages(payload.messages ?? optimisticMessages);
      setDocument(payload.document ?? null);
      setMemories(payload.memories ?? memories);
      setThreads((current) =>
        upsertThread(current, {
          thread_id: payload.thread_id,
          created_at: new Date().toISOString(),
          document: payload.document ?? null,
          has_document: Boolean(payload.document),
        }),
      );
      setNotice("Assistant replied successfully.");
    } catch (err) {
      setMessages(previousMessages);
      setError(err.message);
    } finally {
      setIsSending(false);
    }
  }

  const threadCountLabel = useMemo(() => {
    if (threads.length === 1) {
      return "1 thread";
    }
    return `${threads.length} threads`;
  }, [threads.length]);

  return (
    <div className="app-shell">
      <div className="backdrop" />
      <aside className="sidebar">
        <div className="brand-block">
          <p className="eyebrow">LangGraph Workspace</p>
          <h1>PDF Research Copilot</h1>
          <p className="subtle">{threadCountLabel}</p>
        </div>

        <ThreadSidebar
          activeThreadId={activeThreadId}
          currentDocument={document}
          isUploading={isUploading}
          memories={memories}
          threads={threads}
          userId={userId}
          onCreateThread={handleCreateThread}
          onRefreshMemories={refreshMemories}
          onSelectThread={handleThreadSelect}
          onUpload={handleUpload}
        />
      </aside>

      <main className="main-panel">
        <header className="panel-header">
          <div>
            <p className="eyebrow">Current Thread</p>
            <h2>{activeThreadId ? activeThreadId : "Preparing workspace..."}</h2>
          </div>
          <div className="status-strip">
            {document ? (
              <span className="pill">
                PDF: {document.filename} ({document.chunks} chunks)
              </span>
            ) : (
              <span className="pill muted">No PDF indexed</span>
            )}
            <span className="pill muted">Memory profile: {userId.slice(0, 8)}</span>
            {isPending ? <span className="pill muted">Loading thread...</span> : null}
          </div>
        </header>

        {notice ? <div className="notice-banner">{notice}</div> : null}
        {error ? <div className="error-banner">{error}</div> : null}

        <ChatPanel isBusy={isSending} messages={messages} />

        <Composer
          disabled={!activeThreadId || isSending}
          draft={draft}
          onChange={setDraft}
          onSubmit={handleSubmit}
        />
      </main>
    </div>
  );
}
