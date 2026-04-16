export function Composer({ disabled, draft, onChange, onSubmit }) {
  return (
    <form className="composer" onSubmit={onSubmit}>
      <textarea
        className="composer-input"
        disabled={disabled}
        onChange={(event) => onChange(event.target.value)}
        placeholder="Ask about your PDF, expenses, or use the assistant's tools..."
        rows={3}
        value={draft}
      />
      <button className="send-button" disabled={disabled || !draft.trim()} type="submit">
        Send
      </button>
    </form>
  );
}
