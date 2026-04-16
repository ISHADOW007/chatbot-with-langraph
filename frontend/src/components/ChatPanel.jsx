export function ChatPanel({ isBusy, messages }) {
  return (
    <section className="chat-panel">
      {messages.length === 0 ? (
        <div className="empty-state">
          <p className="eyebrow">Ready</p>
          <h3>Ask about a PDF, track expenses, do quick math, search the web, or request a stock quote.</h3>
          <p>
            Upload a document first if you want retrieval-based answers. The assistant can also
            call your deployed expense tracker MCP server when that helps.
          </p>
        </div>
      ) : (
        messages.map((message, index) => (
          <article className={`message-bubble ${message.role}`} key={`${message.role}-${index}`}>
            <span className="message-role">{message.role === "user" ? "You" : "Assistant"}</span>
            <p>{message.content}</p>
          </article>
        ))
      )}

      {isBusy ? (
        <article className="message-bubble assistant pending">
          <span className="message-role">Assistant</span>
          <p>Thinking through your request...</p>
        </article>
      ) : null}
    </section>
  );
}
