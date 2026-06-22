function Chat() {
  return (
    <div className="page-container">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-white">Chat</h1>
        <p className="mt-2 text-slate-400">
          Ask questions about your research documents.
        </p>
      </div>

      <div className="card mx-auto flex max-w-3xl flex-col" style={{ minHeight: "480px" }}>
        <div className="flex flex-1 flex-col items-center justify-center text-center">
          <span className="mb-4 text-4xl">🤖</span>
          <h2 className="mb-2 text-lg font-semibold text-white">
            Research Assistant
          </h2>
          <p className="max-w-md text-sm text-slate-400">
            Chat functionality will be available in a future phase. Upload documents
            first, then ask questions about your research.
          </p>
        </div>

        <div className="mt-auto border-t border-slate-800 pt-4">
          <div className="flex gap-3">
            <input
              type="text"
              disabled
              placeholder="Type your research question..."
              className="flex-1 rounded-lg border border-slate-700 bg-slate-800/50 px-4 py-2.5 text-sm text-slate-300 placeholder-slate-500 focus:outline-none disabled:cursor-not-allowed disabled:opacity-50"
            />
            <button
              type="button"
              disabled
              className="btn-primary cursor-not-allowed opacity-50"
            >
              Send
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

export default Chat;
