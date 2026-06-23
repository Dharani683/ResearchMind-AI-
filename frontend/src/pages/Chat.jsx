import { useEffect, useState, useRef } from "react";
import api from "../services/api";
import SourceViewer from "../components/SourceViewer";

function Chat() {
  const [documents, setDocuments] = useState([]);
  const [selectedDocId, setSelectedDocId] = useState("");
  const [selectedDoc, setSelectedDoc] = useState(null);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loadingDocs, setLoadingDocs] = useState(true);
  const [loadingChat, setLoadingChat] = useState(false);
  const [sending, setSending] = useState(false);
  const [indexStatus, setIndexStatus] = useState(null);
  const [error, setError] = useState("");
  const [chatError, setChatError] = useState("");
  
  // Phase 7 states
  const [docSources, setDocSources] = useState([]);
  const [viewerOpen, setViewerOpen] = useState(false);
  const [viewerPage, setViewerPage] = useState(undefined);
  const [viewerChunkIdx, setViewerChunkIdx] = useState(undefined);
  const [viewerScore, setViewerScore] = useState(undefined);
  
  const messagesEndRef = useRef(null);

  // Scroll to bottom of chat
  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, sending]);

  // Load documents
  useEffect(() => {
    async function loadDocuments() {
      try {
        const data = await api.getDocuments();
        setDocuments(data);
        if (data.length > 0) {
          // Find first indexed document to select by default, or just the first one
          const firstIndexed = data.find(d => d.status === "indexed");
          if (firstIndexed) {
            setSelectedDocId(firstIndexed.id);
          } else {
            setSelectedDocId(data[0].id);
          }
        }
      } catch (err) {
        setError(err.message || "Failed to load documents.");
      } finally {
        setLoadingDocs(false);
      }
    }
    loadDocuments();
  }, []);

  // Load chat history and check index status when document selection changes
  useEffect(() => {
    if (!selectedDocId) {
      setSelectedDoc(null);
      setIndexStatus(null);
      setMessages([]);
      return;
    }

    const doc = documents.find((d) => d.id === selectedDocId);
    setSelectedDoc(doc);
    setChatError("");
    setLoadingChat(true);

    async function loadDocChat() {
      try {
        // Get Index Status
        const idxStat = await api.getIndexStatus(selectedDocId);
        setIndexStatus(idxStat);

        // Fetch document sources mapping
        try {
          const sourcesData = await api.getDocumentSources(selectedDocId);
          setDocSources(sourcesData.sources || []);
        } catch (srcErr) {
          console.error("Failed to load document sources metadata:", srcErr);
        }

        // Get Chat History
        const history = await api.getChatHistory(selectedDocId);
        // Map history (question + answer) to messages list
        const formatted = [];
        history.forEach((h) => {
          formatted.push({
            id: `q-${h.id}`,
            sender: "user",
            text: h.question,
            timestamp: h.created_at,
          });
          formatted.push({
            id: `a-${h.id}`,
            sender: "assistant",
            text: h.answer,
            timestamp: h.created_at,
            sources: h.sources || [],
            confidence: h.confidence || 0.0,
          });
        });
        setMessages(formatted);
      } catch (err) {
        setChatError(err.message || "Failed to load chat history or status.");
      } finally {
        setLoadingChat(false);
      }
    }

    loadDocChat();
  }, [selectedDocId, documents]);

  const handleSend = async (e) => {
    e.preventDefault();
    if (!input.trim() || !selectedDocId || sending) return;

    const userQuestion = input.trim();
    setInput("");
    setChatError("");
    
    // Add user message to state
    const userMsgId = Date.now().toString();
    setMessages((prev) => [
      ...prev,
      {
        id: userMsgId,
        sender: "user",
        text: userQuestion,
        timestamp: new Date().toISOString(),
      },
    ]);

    setSending(true);

    try {
      const response = await api.askDocument(selectedDocId, userQuestion);
      
      // Add AI message to state
      setMessages((prev) => [
        ...prev,
        {
          id: Date.now().toString() + "-ai",
          sender: "assistant",
          text: response.answer,
          sources: response.sources || [],
          confidence: response.confidence || 0.0,
          timestamp: new Date().toISOString(),
        },
      ]);
    } catch (err) {
      setChatError(err.message || "Failed to retrieve an answer from Gemini API.");
    } finally {
      setSending(false);
    }
  };

  const isDocReady = indexStatus?.index_exists && indexStatus?.metadata_exists;

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      {/* Page Header */}
      <div className="mb-6">
        <h1 className="text-3xl font-bold text-white">Research Assistant</h1>
        <p className="mt-2 text-slate-400">
          Ask questions and receive context-aware answers using Retrieval-Augmented Generation (RAG).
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
            <p className="text-sm text-slate-400">Loading document library...</p>
          </div>
        </div>
      ) : documents.length === 0 ? (
        <div className="flex h-96 flex-col items-center justify-center text-center card">
          <span className="mb-4 text-5xl">📚</span>
          <h2 className="mb-2 text-xl font-bold text-white">No Documents Found</h2>
          <p className="max-w-md text-sm text-slate-400 mb-6">
            Please upload a PDF document and generate its embeddings to begin RAG question answering.
          </p>
          <a href="/upload" className="btn-primary">
            Upload PDF &rarr;
          </a>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-4">
          {/* Left Sidebar: Document Selection */}
          <div className="lg:col-span-1 flex flex-col gap-4">
            <div className="card flex flex-col gap-4 h-[600px] lg:h-[650px]">
              <div>
                <h3 className="font-semibold text-white text-sm uppercase tracking-wider mb-3">
                  Select Document
                </h3>
                <div className="relative">
                  <select
                    value={selectedDocId}
                    onChange={(e) => setSelectedDocId(e.target.value)}
                    className="w-full rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-sm text-slate-200 focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500"
                  >
                    {documents.map((doc) => (
                      <option key={doc.id} value={doc.id}>
                        {doc.file_name.length > 25
                          ? doc.file_name.substring(0, 22) + "..."
                          : doc.file_name}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="border-t border-slate-800 pt-4 flex-1 overflow-y-auto">
                <h4 className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-3">
                  Document Details
                </h4>
                {selectedDoc ? (
                  <div className="space-y-3 text-sm">
                    <div>
                      <span className="text-slate-500 block text-xs">Name</span>
                      <span className="text-slate-200 font-medium break-all">{selectedDoc.file_name}</span>
                    </div>
                    <div>
                      <span className="text-slate-500 block text-xs">Status</span>
                      <span className={`inline-flex items-center rounded-full px-2 py-0.5 mt-1 text-xs font-semibold capitalize
                        ${selectedDoc.status === "indexed" ? "bg-emerald-500/10 text-emerald-400" : "bg-slate-500/10 text-slate-400"}
                      `}>
                        {selectedDoc.status}
                      </span>
                    </div>
                    <div>
                      <span className="text-slate-500 block text-xs">Chunks</span>
                      <span className="text-slate-200 font-medium">{selectedDoc.chunks_created || 0} chunks</span>
                    </div>
                    
                    {indexStatus && (
                      <div className="pt-2 border-t border-slate-800/60 mt-3">
                        <span className="text-slate-500 block text-xs mb-1">Index Status</span>
                        <div className="space-y-1">
                          <div className="flex items-center justify-between text-xs">
                            <span className="text-slate-400">FAISS Index</span>
                            <span className={indexStatus.index_exists ? "text-emerald-400" : "text-red-400"}>
                              {indexStatus.index_exists ? "Available" : "Missing"}
                            </span>
                          </div>
                          <div className="flex items-center justify-between text-xs">
                            <span className="text-slate-400">Metadata</span>
                            <span className={indexStatus.metadata_exists ? "text-emerald-400" : "text-red-400"}>
                              {indexStatus.metadata_exists ? "Available" : "Missing"}
                            </span>
                          </div>
                        </div>
                      </div>
                    )}
                  </div>
                ) : (
                  <p className="text-slate-500 text-xs">No document selected.</p>
                )}
              </div>
              
              {selectedDoc && selectedDoc.status !== "indexed" && (
                <div className="border-t border-slate-800 pt-4">
                  <a
                    href={`/documents/${selectedDoc.id}`}
                    className="btn-secondary w-full text-center text-xs"
                  >
                    Go to index details &rarr;
                  </a>
                </div>
              )}
            </div>
          </div>

          {/* Right Main Chat Area */}
          <div className="lg:col-span-3">
            <div className="card flex flex-col h-[600px] lg:h-[650px] p-0 overflow-hidden">
              {/* Chat Header */}
              <div className="border-b border-slate-800 px-6 py-4 flex items-center justify-between bg-slate-900/40">
                <div className="flex items-center gap-3">
                  <span className="text-xl">🤖</span>
                  <div>
                    <h3 className="font-semibold text-white leading-tight">
                      RAG Assistant
                    </h3>
                    <p className="text-xs text-slate-400 mt-0.5 truncate max-w-md">
                      {selectedDoc ? `Chatting with: ${selectedDoc.file_name}` : "Select a document"}
                    </p>
                  </div>
                </div>

                {selectedDoc && (
                  <div className="flex items-center gap-2">
                    <span className={`h-2.5 w-2.5 rounded-full ${isDocReady ? "bg-emerald-500" : "bg-red-500 animate-pulse"}`} />
                    <span className="text-xs text-slate-400 font-medium">
                      {isDocReady ? "Indexed & Ready" : "Not Indexed"}
                    </span>
                  </div>
                )}
              </div>

              {/* Messages List */}
              <div className="flex-1 overflow-y-auto p-6 space-y-6 scrollbar-thin">
                {chatError && (
                  <div className="rounded-lg border border-red-500/30 bg-red-500/10 px-4 py-3 text-sm text-red-400">
                    {chatError}
                  </div>
                )}

                {loadingChat ? (
                  <div className="flex h-full items-center justify-center">
                    <div className="flex flex-col items-center gap-2">
                      <div className="h-6 w-6 animate-spin rounded-full border-2 border-primary-500 border-t-transparent" />
                      <p className="text-xs text-slate-400">Loading conversation history...</p>
                    </div>
                  </div>
                ) : !selectedDocId ? (
                  <div className="flex h-full flex-col items-center justify-center text-center text-slate-500">
                    <span className="text-4xl mb-2">💬</span>
                    <p className="text-sm">Select a document from the left sidebar to start a conversation.</p>
                  </div>
                ) : !isDocReady ? (
                  <div className="flex h-full flex-col items-center justify-center text-center text-slate-500 px-6">
                    <span className="text-4xl mb-3">⚠️</span>
                    <h4 className="text-white font-semibold mb-2">Embedding Index Missing</h4>
                    <p className="text-sm max-w-sm mb-4">
                      This document has not been indexed yet. Generate embeddings so the assistant can retrieve answers.
                    </p>
                    <a href={`/documents/${selectedDocId}`} className="btn-primary py-2 px-4 text-xs">
                      Index Now &rarr;
                    </a>
                  </div>
                ) : messages.length === 0 ? (
                  <div className="flex h-full flex-col items-center justify-center text-center text-slate-500">
                    <span className="text-4xl mb-2">👋</span>
                    <p className="text-sm">Hello! Ask me any question about this document.</p>
                  </div>
                ) : (
                  messages.map((msg) => (
                    <div
                      key={msg.id}
                      className={`flex gap-3 max-w-[85%] ${
                        msg.sender === "user" ? "ml-auto flex-row-reverse" : ""
                      }`}
                    >
                      <div className={`flex h-8 w-8 shrink-0 select-none items-center justify-center rounded-full text-xs font-semibold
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
                        
                        {/* Confidence Score & Rating */}
                        {msg.sender === "assistant" && msg.confidence !== undefined && (
                          <div className="pt-1 pl-1 text-[11px] font-bold">
                            {msg.confidence >= 0.8 ? (
                              <span className="text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded border border-emerald-500/20">High Confidence</span>
                            ) : msg.confidence >= 0.5 ? (
                              <span className="text-amber-400 bg-amber-500/10 px-2 py-0.5 rounded border border-amber-500/20">Medium Confidence</span>
                            ) : (
                              <span className="text-red-400 bg-red-500/10 px-2 py-0.5 rounded border border-red-500/20">Low Confidence</span>
                            )}
                            <span className="text-slate-400 font-normal ml-2">Score: {(msg.confidence * 100).toFixed(0)}%</span>
                          </div>
                        )}

                        {/* Sources */}
                        {msg.sender === "assistant" && msg.sources && msg.sources.length > 0 && (
                          <div className="flex flex-wrap gap-1.5 pt-1 pl-1">
                            <span className="text-slate-500 text-[10px] uppercase font-bold tracking-wider self-center mr-1">Sources:</span>
                            {msg.sources.map((src, index) => (
                              <button
                                key={index}
                                type="button"
                                onClick={() => {
                                  setViewerPage(src.page_number);
                                  setViewerChunkIdx(src.chunk_index);
                                  setViewerScore(src.score);
                                  setViewerOpen(true);
                                }}
                                className="inline-flex items-center gap-1 rounded bg-slate-800/60 hover:bg-slate-700/80 transition-colors px-2 py-0.5 text-[11px] font-semibold text-accent-400 border border-slate-700/60 cursor-pointer"
                                title={`Click to view chunk. Score: ${(src.score * 100).toFixed(1)}%`}
                              >
                                Page {src.page_number}
                                <span className="text-[10px] text-slate-500">({(src.score * 100).toFixed(0)}%)</span>
                              </button>
                            ))}
                          </div>
                        )}
                      </div>
                    </div>
                  ))
                )}

                {/* Thinking loader */}
                {sending && (
                  <div className="flex gap-3 max-w-[80%]">
                    <div className="flex h-8 w-8 items-center justify-center rounded-full bg-slate-800 text-slate-300 text-xs font-semibold">
                      AI
                    </div>
                    <div className="rounded-xl bg-slate-800/80 px-4 py-3 text-sm text-slate-400 border border-slate-800 flex items-center gap-1">
                      <span className="h-2 w-2 rounded-full bg-slate-400 animate-bounce" style={{ animationDelay: '0ms' }} />
                      <span className="h-2 w-2 rounded-full bg-slate-400 animate-bounce" style={{ animationDelay: '150ms' }} />
                      <span className="h-2 w-2 rounded-full bg-slate-400 animate-bounce" style={{ animationDelay: '300ms' }} />
                    </div>
                  </div>
                )}

                <div ref={messagesEndRef} />
              </div>

              {/* Chat Input form */}
              <div className="border-t border-slate-800 p-4 bg-slate-950/40">
                <form onSubmit={handleSend} className="flex gap-3">
                  <input
                    type="text"
                    value={input}
                    onChange={(e) => setInput(e.target.value)}
                    disabled={!selectedDocId || !isDocReady || sending}
                    placeholder={
                      !selectedDocId
                        ? "Select a document first..."
                        : !isDocReady
                        ? "Document must be indexed before chatting..."
                        : "Ask a question about the document..."
                    }
                    className="flex-1 rounded-lg border border-slate-700 bg-slate-800/50 px-4 py-3 text-sm text-slate-200 placeholder-slate-500 focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500 disabled:cursor-not-allowed disabled:opacity-50"
                  />
                  <button
                    type="submit"
                    disabled={!selectedDocId || !isDocReady || sending || !input.trim()}
                    className="btn-primary px-6 disabled:cursor-not-allowed disabled:opacity-50 flex items-center gap-2"
                  >
                    {sending ? "Sending..." : "Ask AI"}
                  </button>
                </form>
              </div>
            </div>
          </div>
        </div>
      )}
      
      {/* Document Source Details Modal */}
      <SourceViewer
        isOpen={viewerOpen}
        onClose={() => setViewerOpen(false)}
        documentId={selectedDocId}
        pageNumber={viewerPage}
        chunkIndex={viewerChunkIdx}
        score={viewerScore}
        docSources={docSources}
      />
    </div>
  );
}

export default Chat;
