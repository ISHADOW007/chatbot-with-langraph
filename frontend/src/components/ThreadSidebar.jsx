export function ThreadSidebar({
  activeThreadId,
  currentDocument,
  isUploading,
  memories,
  threads,
  userId,
  onCreateThread,
  onRefreshMemories,
  onSelectThread,
  onUpload,
}) {
  function handleFileChange(event) {
    const file = event.target.files?.[0];
    if (file) {
      onUpload(file);
    }
    event.target.value = "";
  }

  return (
    <div className="sidebar-content">
      <button className="primary-button" onClick={onCreateThread} type="button">
        New Thread
      </button>

      <label className="upload-tile">
        <input accept="application/pdf" hidden onChange={handleFileChange} type="file" />
        <span className="upload-title">{isUploading ? "Indexing PDF..." : "Upload PDF"}</span>
        <span className="upload-subtitle">
          {currentDocument ? currentDocument.filename : "Attach a PDF to the active thread"}
        </span>
      </label>

      <div className="thread-section">
        <div className="thread-section-header">
          <span>Long-Term Memory</span>
          <button className="ghost-button" onClick={onRefreshMemories} type="button">
            Refresh
          </button>
        </div>

        <div className="memory-card">
          <span className="thread-id">{userId.slice(0, 8)}</span>
          {memories.length === 0 ? (
            <p className="empty-copy">No persistent memories stored yet.</p>
          ) : (
            memories.map((memory, index) => (
              <p className="memory-item" key={`${memory}-${index}`}>
                {memory}
              </p>
            ))
          )}
        </div>
      </div>

      <div className="thread-section">
        <div className="thread-section-header">
          <span>Past Conversations</span>
        </div>

        <div className="thread-list">
          {threads.length === 0 ? (
            <p className="empty-copy">Threads will appear here after you start chatting.</p>
          ) : (
            threads.map((thread) => (
              <button
                className={`thread-card ${thread.thread_id === activeThreadId ? "active" : ""}`}
                key={thread.thread_id}
                onClick={() => onSelectThread(thread.thread_id)}
                type="button"
              >
                <span className="thread-id">{thread.thread_id.slice(0, 8)}</span>
                <span className="thread-meta">{thread.document?.filename ?? "Chat only"}</span>
              </button>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
