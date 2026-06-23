import { useEffect, useState, useRef } from "react";
import api from "../services/api";

function MultiDocAnalysis() {
  const [documents, setDocuments] = useState([]);
  const [selectedIds, setSelectedIds] = useState([]);
  const [loadingDocs, setLoadingDocs] = useState(true);
  const [error, setError] = useState("");

  const [activeTab, setActiveTab] = useState("chat");

  // Tab 1: Chat States
  const [chatQuestion, setChatQuestion] = useState("");
  const [messages, setMessages] = useState([]);
  const [sendingChat, setSendingChat] = useState(false);
  const [chatError, setChatError] = useState("");
  const messagesEndRef = useRef(null);

  // Tab 2: Compare States
  const [compareData, setCompareData] = useState(null);
  const [comparing, setComparing] = useState(false);
  const [compareError, setCompareError] = useState("");

  // Tab 3: Summary States
  const [summaryData, setSummaryData] = useState(null);
  const [summarizing, setSummarizing] = useState(false);
  const [summaryError, setSummaryError] = useState("");

  // Scroll to bottom of chat
  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    if (activeTab === "chat") {
      scrollToBottom();
    }
  }, [messages, sendingChat, activeTab]);

  // Load documents
  useEffect(() => {
    async function loadDocuments() {
      try {
        const data = await api.getDocuments();
        // Only keep indexed documents
        const indexedDocs = data.filter((d) => d.status === "indexed");
        setDocuments(indexedDocs);
      } catch (err) {
        setError(err.message || "Failed to load documents.");
      } finally {
        setLoadingDocs(false);
      }
    }
    loadDocuments();
  }, []);

  // Handle Document Selection
  const handleToggleDoc = (docId) => {
    setSelectedIds((prev) =>
      prev.includes(docId) ? prev.filter((id) => id !== docId) : [...prev, docId]
    );
  };

  // Reset analysis states when selection changes
  useEffect(() => {
    setCompareData(null);
    setSummaryData(null);
    setMessages([]);
    setChatError("");
    setCompareError("");
    setSummaryError("");
  }, [selectedIds]);

  // Tab 1: Send multi-document chat
  const handleSendChat = async (e) => {
    e.preventDefault();
    if (!chatQuestion.trim() || selectedIds.length < 2 || sendingChat) return;

    const userQuestion = chatQuestion.trim();
    setChatQuestion("");
    setChatError("");

    setMessages((prev) => [
      ...prev,
      {
        id: Date.now().toString(),
        sender: "user",
        text: userQuestion,
      },
    ]);

    setSendingChat(true);

    try {
      const response = await api.multiAskDocuments(selectedIds, userQuestion);
      setMessages((prev) => [
        ...prev,
        {
          id: Date.now().toString() + "-ai",
          sender: "assistant",
          text: response.answer,
          sources: response.sources || [],
          confidence: response.confidence || 0.0,
        },
      ]);
    } catch (err) {
      setChatError(err.message || "Failed to get multi-document answer.");
    } finally {
      setSendingChat(false);
    }
  };

  // Tab 2: Compare documents
  const handleCompare = async () => {
    setComparing(true);
    setCompareError("");
    try {
      const result = await api.compareDocuments(selectedIds);
      setCompareData(result);
    } catch (err) {
      setCompareError(err.message || "Failed to compare selected documents.");
    } finally {
      setComparing(false);
    }
  };

  // Tab 3: Combined Summary
  const handleSummary = async () => {
    setSummarizing(true);
    setSummaryError("");
    try {
      const result = await api.multiSummaryDocuments(selectedIds);
      setSummaryData(result);
    } catch (err) {
      setSummaryError(err.message || "Failed to generate multi-document summary.");
    } finally {
      setSummarizing(false);
    }
  };

  // Group sources by document name
  const groupSources = (sources) => {
    if (!sources) return {};
    const grouped = {};
    sources.forEach((src) => {
      const docName = src.document_name || "Unknown Document";
      if (!grouped[docName]) {
        grouped[docName] = [];
      }
      grouped[docName].push(src);
    });
    return grouped;
  };

  const isSelectionValid = selectedIds.length >= 2;

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      {/* Header */}
      <div className="mb-6">
        <h1 className="text-3xl font-bold text-white">Multi-Document Analysis</h1>
        <p className="mt-2 text-slate-400">
          Synthesize knowledge, compare methodologies, and chat across multiple indexed documents simultaneously.
        </p>
      </div>

      {error && (
        <div className="mb-6 rounded-lg border border-red-500/30 bg-red-500/10 px-4 py-3 text-sm text-red-400">
          {error}
        </div>
      )}

      {loadingDocs ? (
        <div className="flex h-96 items-center justify-center card">
          <div className="flex flex-col items-center gap-3">
            <div className="h-8 w-8 animate-spin rounded-full border-2 border-primary-500 border-t-transparent" />
            <p className="text-sm text-slate-400">Loading document workspace...</p>
          </div>
        </div>
      ) : documents.length === 0 ? (
        <div className="flex h-96 flex-col items-center justify-center text-center card">
          <span className="mb-4 text-5xl">📚</span>
          <h2 className="mb-2 text-xl font-bold text-white">No Indexed Documents</h2>
          <p className="max-w-md text-sm text-slate-400 mb-6">
            You must have at least 2 indexed documents to perform cross-document research. Please index documents from the library.
          </p>
          <a href="/dashboard" className="btn-primary">
            Go to Library &rarr;
          </a>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-4">
          
          {/* Left Sidebar - Document Checkbox Selection */}
          <div className="lg:col-span-1 flex flex-col gap-4">
            <div className="card flex flex-col gap-4 h-[650px] lg:h-[700px]">
              <div>
                <h3 className="font-semibold text-white text-sm uppercase tracking-wider mb-1">
                  Select Documents
                </h3>
                <p className="text-xs text-slate-400 mb-3">
                  Selected: <span className="font-bold text-primary-400">{selectedIds.length}</span> (min 2)
                </p>
                
                <div className="space-y-2 max-h-[500px] overflow-y-auto pr-1">
                  {documents.map((doc) => (
                    <label
                      key={doc.id}
                      className={`flex items-start gap-3 rounded-lg border p-3 cursor-pointer transition select-none
                        ${
                          selectedIds.includes(doc.id)
                            ? "border-primary-500 bg-primary-500/5 text-slate-200"
                            : "border-slate-800 bg-slate-900/20 text-slate-400 hover:border-slate-700"
                        }
                      `}
                    >
                      <input
                        type="checkbox"
                        checked={selectedIds.includes(doc.id)}
                        onChange={() => handleToggleDoc(doc.id)}
                        className="mt-1 h-4 w-4 rounded border-slate-700 bg-slate-800 text-primary-600 focus:ring-primary-500"
                      />
                      <div className="flex-1 min-w-0">
                        <p className="text-xs font-semibold break-all leading-tight text-slate-200 mb-1">
                          {doc.file_name}
                        </p>
                        <span className="text-[10px] text-slate-500 block">
                          {doc.chunks_created || 0} chunks
                        </span>
                      </div>
                    </label>
                  ))}
                </div>
              </div>
            </div>
          </div>

          {/* Right Main Work Area */}
          <div className="lg:col-span-3">
            {!isSelectionValid ? (
              <div className="card flex flex-col items-center justify-center text-center h-[650px] lg:h-[700px] py-12">
                <span className="text-5xl mb-4">🔍</span>
                <h3 className="text-lg font-bold text-white mb-2">Cross-Document Analysis</h3>
                <p className="max-w-sm text-sm text-slate-400">
                  Select at least 2 documents from the left sidebar to enable multi-document search, comparison, and summaries.
                </p>
              </div>
            ) : (
              <div className="card flex flex-col h-[650px] lg:h-[700px] p-0 overflow-hidden">
                
                {/* Tab Navigation */}
                <div className="border-b border-slate-800 bg-slate-900/60 px-4 flex gap-1 overflow-x-auto">
                  {[
                    { id: "chat", name: "Cross-Doc Chat", icon: "💬" },
                    { id: "compare", name: "Compare Docs", icon: "⚖" },
                    { id: "summary", name: "Combined Summary", icon: "📑" },
                  ].map((tab) => (
                    <button
                      key={tab.id}
                      onClick={() => setActiveTab(tab.id)}
                      className={`py-3 px-4 text-sm font-semibold flex items-center gap-2 border-b-2 transition whitespace-nowrap
                        ${
                          activeTab === tab.id
                            ? "border-primary-500 text-primary-400 bg-primary-500/5"
                            : "border-transparent text-slate-400 hover:text-slate-200"
                        }
                      `}
                    >
                      <span>{tab.icon}</span>
                      {tab.name}
                    </button>
                  ))}
                </div>

                {/* Tab Area */}
                <div className="flex-1 overflow-y-auto p-6 scrollbar-thin">
                  
                  {/* Tab 1: Chat */}
                  {activeTab === "chat" && (
                    <div className="flex flex-col h-full justify-between">
                      <div className="flex-1 overflow-y-auto space-y-4 mb-4 scrollbar-thin">
                        {chatError && (
                          <div className="rounded-lg border border-red-500/30 bg-red-500/10 px-4 py-3 text-sm text-red-400">
                            {chatError}
                          </div>
                        )}
                        {messages.length === 0 ? (
                          <div className="text-center text-slate-400 py-12">
                            <p className="text-lg mb-2">👋 Multi-Document Chat Workspace</p>
                            <p className="text-xs max-w-sm mx-auto">
                              Ask questions that span multiple files. The AI will synthesize insights and display sources from each file.
                            </p>
                          </div>
                        ) : (
                          messages.map((msg) => (
                            <div
                              key={msg.id}
                              className={`flex gap-3 max-w-[85%] ${
                                msg.sender === "user" ? "ml-auto flex-row-reverse" : ""
                              }`}
                            >
                              <div className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full text-xs font-bold
                                ${msg.sender === "user" ? "bg-primary-600 text-white" : "bg-slate-800 text-slate-300"}
                              `}>
                                {msg.sender === "user" ? "U" : "AI"}
                              </div>
                              <div className="space-y-2">
                                <div className={`rounded-xl px-4 py-3 text-sm leading-relaxed
                                  ${msg.sender === "user" ? "bg-primary-600 text-white" : "bg-slate-800/80 text-slate-200 border border-slate-800"}
                                `}>
                                  {msg.text}
                                </div>

                                {msg.sender === "assistant" && msg.confidence !== undefined && (
                                  <div className="text-[10px] font-bold">
                                    <span className="text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded border border-emerald-500/20">
                                      Confidence Score: {(msg.confidence * 100).toFixed(0)}%
                                    </span>
                                  </div>
                                )}

                                {/* Citations Grouped By Document */}
                                {msg.sender === "assistant" && msg.sources && msg.sources.length > 0 && (
                                  <div className="space-y-2 pt-2 border-t border-slate-800/60 mt-2">
                                    <span className="text-slate-500 text-[10px] uppercase font-bold tracking-wider block">Citations:</span>
                                    {Object.entries(groupSources(msg.sources)).map(([docName, srcs]) => (
                                      <div key={docName} className="text-xs bg-slate-950/40 p-2 rounded border border-slate-800/60">
                                        <p className="font-bold text-slate-200 mb-1 break-all">{docName}</p>
                                        <div className="flex flex-wrap gap-1">
                                          {srcs.map((src, i) => (
                                            <span
                                              key={i}
                                              className="rounded bg-slate-800 px-2 py-0.5 text-[10px] text-accent-400"
                                              title={`Score: ${(src.score * 100).toFixed(1)}%`}
                                            >
                                              Page {src.page_number} ({(src.score * 100).toFixed(0)}%)
                                            </span>
                                          ))}
                                        </div>
                                      </div>
                                    ))}
                                  </div>
                                )}
                              </div>
                            </div>
                          ))
                        )}
                        {sendingChat && (
                          <div className="flex gap-3">
                            <div className="flex h-8 w-8 items-center justify-center rounded-full bg-slate-800 text-xs">AI</div>
                            <div className="rounded-xl bg-slate-800/80 px-4 py-3 text-sm text-slate-400">Synthesizing multi-document insights...</div>
                          </div>
                        )}
                        <div ref={messagesEndRef} />
                      </div>

                      <form onSubmit={handleSendChat} className="flex gap-2 border-t border-slate-800 pt-4">
                        <input
                          type="text"
                          value={chatQuestion}
                          onChange={(e) => setChatQuestion(e.target.value)}
                          disabled={sendingChat}
                          placeholder="Ask a question across selected files..."
                          className="flex-1 rounded-lg border border-slate-700 bg-slate-800 px-4 py-3 text-sm text-slate-200 focus:outline-none focus:border-primary-500"
                        />
                        <button
                          type="submit"
                          disabled={sendingChat || !chatQuestion.trim()}
                          className="btn-primary px-6"
                        >
                          Send
                        </button>
                      </form>
                    </div>
                  )}

                  {/* Tab 2: Compare */}
                  {activeTab === "compare" && (
                    <div className="space-y-6">
                      {compareError && (
                        <div className="rounded-lg border border-red-500/30 bg-red-500/10 px-4 py-3 text-sm text-red-400">
                          {compareError}
                        </div>
                      )}

                      {!compareData ? (
                        <div className="text-center py-12">
                          <p className="text-slate-400 text-sm mb-4">No comparative analysis generated yet.</p>
                          <button
                            onClick={handleCompare}
                            disabled={comparing}
                            className="btn-primary"
                          >
                            {comparing ? "Comparing Documents..." : "Generate Comparative Analysis"}
                          </button>
                        </div>
                      ) : (
                        <div className="space-y-6">
                          <div className="card border-slate-800/80 bg-slate-900/40">
                            <h3 className="text-lg font-bold text-white mb-2">Comparative Summary</h3>
                            <p className="text-sm text-slate-300 leading-relaxed whitespace-pre-line">
                              {compareData.summary}
                            </p>
                          </div>

                          <div>
                            <h3 className="text-md font-bold text-white mb-3">Common Themes</h3>
                            <ul className="list-disc pl-5 space-y-2 text-sm text-slate-300">
                              {compareData.common_themes?.map((theme, i) => (
                                <li key={i}>{theme}</li>
                              ))}
                            </ul>
                          </div>

                          <div>
                            <h3 className="text-md font-bold text-white mb-3">Differences</h3>
                            <ul className="list-disc pl-5 space-y-2 text-sm text-slate-300">
                              {compareData.differences?.map((diff, i) => (
                                <li key={i}>{diff}</li>
                              ))}
                            </ul>
                          </div>

                          <div>
                            <h3 className="text-md font-bold text-white mb-3">Unique Points Per Document</h3>
                            <ul className="list-disc pl-5 space-y-2 text-sm text-slate-300">
                              {compareData.unique_points?.map((pt, i) => (
                                <li key={i}>{pt}</li>
                              ))}
                            </ul>
                          </div>
                        </div>
                      )}
                    </div>
                  )}

                  {/* Tab 3: Summary */}
                  {activeTab === "summary" && (
                    <div className="space-y-6">
                      {summaryError && (
                        <div className="rounded-lg border border-red-500/30 bg-red-500/10 px-4 py-3 text-sm text-red-400">
                          {summaryError}
                        </div>
                      )}

                      {!summaryData ? (
                        <div className="text-center py-12">
                          <p className="text-slate-400 text-sm mb-4">No combined summary generated yet.</p>
                          <button
                            onClick={handleSummary}
                            disabled={summarizing}
                            className="btn-primary"
                          >
                            {summarizing ? "Generating Summary..." : "Generate Combined Summary"}
                          </button>
                        </div>
                      ) : (
                        <div className="space-y-6">
                          <div className="card border-slate-800/80 bg-slate-900/40">
                            <h3 className="text-lg font-bold text-white mb-2">Overall Synthesized Summary</h3>
                            <p className="text-sm text-slate-300 leading-relaxed whitespace-pre-line">
                              {summaryData.combined_summary}
                            </p>
                          </div>

                          <div>
                            <h3 className="text-md font-bold text-white mb-3">Key Synthesized Findings</h3>
                            <ul className="list-decimal pl-5 space-y-2 text-sm text-slate-300">
                              {summaryData.key_findings?.map((f, i) => (
                                <li key={i}>{f}</li>
                              ))}
                            </ul>
                          </div>

                          <div>
                            <h3 className="text-md font-bold text-white mb-3">Cross-Document Technical Insights</h3>
                            <div className="grid gap-3 sm:grid-cols-2">
                              {summaryData.technical_insights?.map((ins, i) => (
                                <div key={i} className="rounded-lg border border-slate-800 bg-slate-950/60 p-3 text-sm text-slate-300">
                                  {ins}
                                </div>
                              ))}
                            </div>
                          </div>
                        </div>
                      )}
                    </div>
                  )}

                </div>
              </div>
            )}
          </div>

        </div>
      )}
    </div>
  );
}

export default MultiDocAnalysis;
