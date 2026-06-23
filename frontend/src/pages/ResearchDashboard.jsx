import { useEffect, useState, useRef } from "react";
import api from "../services/api";
import SourceViewer from "../components/SourceViewer";

function ResearchDashboard() {
  // Global & Sidebar state
  const [documents, setDocuments] = useState([]);
  const [selectedDocId, setSelectedDocId] = useState("");
  const [selectedDoc, setSelectedDoc] = useState(null);
  const [indexStatus, setIndexStatus] = useState(null);
  const [error, setError] = useState("");
  const [loadingDocs, setLoadingDocs] = useState(true);

  // Tab State
  const [activeTab, setActiveTab] = useState("chat");

  // Phase 7 States (used for source popups)
  const [docSources, setDocSources] = useState([]);
  const [viewerOpen, setViewerOpen] = useState(false);
  const [viewerPage, setViewerPage] = useState(undefined);
  const [viewerChunkIdx, setViewerChunkIdx] = useState(undefined);
  const [viewerScore, setViewerScore] = useState(undefined);

  // Tab 1: Chat States
  const [messages, setMessages] = useState([]);
  const [chatInput, setChatInput] = useState("");
  const [loadingChat, setLoadingChat] = useState(false);
  const [sendingChat, setSendingChat] = useState(false);
  const [chatError, setChatError] = useState("");
  const messagesEndRef = useRef(null);

  // Tab 2 & 5: Research Report States
  const [report, setReport] = useState(null);
  const [generatingReport, setGeneratingReport] = useState(false);
  const [reportError, setReportError] = useState("");

  // Tab 3: Study Notes States
  const [notes, setNotes] = useState(null);
  const [generatingNotes, setGeneratingNotes] = useState(false);
  const [notesError, setNotesError] = useState("");

  // Tab 4: Interview Questions States
  const [questions, setQuestions] = useState(null);
  const [generatingQuestions, setGeneratingQuestions] = useState(false);
  const [questionsError, setQuestionsError] = useState("");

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
        setDocuments(data);
        if (data.length > 0) {
          const firstIndexed = data.find((d) => d.status === "indexed");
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

  // Fetch document details, chat history, research history when selected doc changes
  useEffect(() => {
    if (!selectedDocId) {
      setSelectedDoc(null);
      setIndexStatus(null);
      setMessages([]);
      setReport(null);
      setNotes(null);
      setQuestions(null);
      return;
    }

    const doc = documents.find((d) => d.id === selectedDocId);
    setSelectedDoc(doc);
    setChatError("");
    setReportError("");
    setNotesError("");
    setQuestionsError("");
    setLoadingChat(true);

    async function loadDocData() {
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

        // Fetch Research History
        const researchHistory = await api.getResearchHistory(selectedDocId);
        if (researchHistory.reports && researchHistory.reports.length > 0) {
          // Find standard research report
          const standardReport = researchHistory.reports.find(
            (r) => r.report_type === "research"
          );
          if (standardReport) setReport(standardReport.content);

          // Find interview questions
          const interviewQ = researchHistory.reports.find(
            (r) => r.report_type === "interview_questions"
          );
          if (interviewQ) setQuestions(interviewQ.content);
        } else {
          setReport(null);
          setQuestions(null);
        }

        if (researchHistory.notes && researchHistory.notes.length > 0) {
          setNotes(researchHistory.notes[0].content);
        } else {
          setNotes(null);
        }
      } catch (err) {
        setChatError(err.message || "Failed to load document data.");
      } finally {
        setLoadingChat(false);
      }
    }

    loadDocData();
  }, [selectedDocId, documents]);

  // Tab 1 Chat: Send message
  const handleSendChat = async (e) => {
    e.preventDefault();
    if (!chatInput.trim() || !selectedDocId || sendingChat) return;

    const userQuestion = chatInput.trim();
    setChatInput("");
    setChatError("");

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

    setSendingChat(true);

    try {
      const response = await api.askDocument(selectedDocId, userQuestion);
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
      setChatError(err.message || "Failed to retrieve an answer.");
    } finally {
      setSendingChat(false);
    }
  };

  // Tab 2 & 5: Generate Report
  const handleGenerateReport = async () => {
    setGeneratingReport(true);
    setReportError("");
    try {
      const res = await api.generateResearchReport(selectedDocId);
      setReport(res);
    } catch (err) {
      setReportError(err.message || "Failed to generate research report.");
    } finally {
      setGeneratingReport(false);
    }
  };

  // Tab 3: Generate Notes
  const handleGenerateNotes = async () => {
    setGeneratingNotes(true);
    setNotesError("");
    try {
      const res = await api.generateStudyNotes(selectedDocId);
      setNotes(res);
    } catch (err) {
      setNotesError(err.message || "Failed to generate study notes.");
    } finally {
      setGeneratingNotes(false);
    }
  };

  // Tab 4: Generate Interview Questions
  const handleGenerateQuestions = async () => {
    setGeneratingQuestions(true);
    setQuestionsError("");
    try {
      const res = await api.generateInterviewQuestions(selectedDocId);
      setQuestions(res);
    } catch (err) {
      setQuestionsError(err.message || "Failed to generate interview questions.");
    } finally {
      setGeneratingQuestions(false);
    }
  };

  // Copy Notes to Clipboard
  const handleCopyNotes = () => {
    if (!notes) return;
    const textContent = `
=== STUDY NOTES ===
QUICK NOTES:
${notes.quick_notes.map((n) => `- ${n}`).join("\n")}

DETAILED NOTES:
${notes.detailed_notes.map((n) => `- ${n}`).join("\n")}

REVISION NOTES:
${notes.revision_notes.map((n) => `- ${n}`).join("\n")}
    `;
    navigator.clipboard.writeText(textContent);
    alert("Study notes copied to clipboard!");
  };

  // Download Notes as text file
  const handleDownloadNotes = () => {
    if (!notes) return;
    const textContent = `
=== STUDY NOTES ===
QUICK NOTES:
${notes.quick_notes.map((n) => `- ${n}`).join("\n")}

DETAILED NOTES:
${notes.detailed_notes.map((n) => `- ${n}`).join("\n")}

REVISION NOTES:
${notes.revision_notes.map((n) => `- ${n}`).join("\n")}
    `;
    const element = document.createElement("a");
    const file = new Blob([textContent], { type: "text/plain" });
    element.href = URL.createObjectURL(file);
    element.download = `${selectedDoc?.file_name || "document"}_study_notes.txt`;
    document.body.appendChild(element);
    element.click();
    document.body.removeChild(element);
  };

  const isDocReady = indexStatus?.index_exists && indexStatus?.metadata_exists;

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      {/* Page Header */}
      <div className="mb-6">
        <h1 className="text-3xl font-bold text-white">Research Workspace</h1>
        <p className="mt-2 text-slate-400">
          Conduct deep document analysis, generate structured notes, view summaries, and practice with AI-generated interview questions.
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
          <h2 className="mb-2 text-xl font-bold text-white">No Documents Found</h2>
          <p className="max-w-md text-sm text-slate-400 mb-6">
            Please upload a PDF document and index it to access the research dashboard.
          </p>
          <a href="/upload" className="btn-primary">
            Upload PDF &rarr;
          </a>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-4">
          
          {/* Left Sidebar */}
          <div className="lg:col-span-1 flex flex-col gap-4">
            <div className="card flex flex-col gap-4 h-[650px] lg:h-[700px]">
              <div>
                <h3 className="font-semibold text-white text-sm uppercase tracking-wider mb-3">
                  Select Document
                </h3>
                <select
                  value={selectedDocId}
                  onChange={(e) => setSelectedDocId(e.target.value)}
                  className="w-full rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-sm text-slate-200 focus:border-primary-500 focus:outline-none"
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

              <div className="border-t border-slate-800 pt-4 flex-1 overflow-y-auto">
                <h4 className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-3">
                  Workspace Status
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
                  </div>
                ) : (
                  <p className="text-slate-500 text-xs">Select a document.</p>
                )}
              </div>
            </div>
          </div>

          {/* Right Work Area */}
          <div className="lg:col-span-3">
            <div className="card flex flex-col h-[650px] lg:h-[700px] p-0 overflow-hidden">
              
              {/* Tab Navigation */}
              <div className="border-b border-slate-800 bg-slate-900/60 px-4 flex gap-1 overflow-x-auto">
                {[
                  { id: "chat", name: "RAG Chat", icon: "💬" },
                  { id: "summary", name: "Summary", icon: "📝" },
                  { id: "notes", name: "Study Notes", icon: "📓" },
                  { id: "interview", name: "Interview Prep", icon: "💡" },
                  { id: "report", name: "Research Report", icon: "📊" },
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

              {/* Tab Contents */}
              <div className="flex-1 overflow-y-auto p-6 scrollbar-thin">
                
                {/* 1. Chat Tab */}
                {activeTab === "chat" && (
                  <div className="flex flex-col h-full justify-between">
                    <div className="flex-1 overflow-y-auto space-y-4 mb-4 scrollbar-thin">
                      {chatError && (
                        <div className="rounded-lg border border-red-500/30 bg-red-500/10 px-4 py-3 text-sm text-red-400">
                          {chatError}
                        </div>
                      )}
                      {loadingChat ? (
                        <div className="flex h-full items-center justify-center">
                          <div className="h-6 w-6 animate-spin rounded-full border-2 border-primary-500 border-t-transparent" />
                        </div>
                      ) : !isDocReady ? (
                        <div className="text-center text-slate-500 py-12">
                          <p>Document index is missing. Index the document to chat.</p>
                        </div>
                      ) : messages.length === 0 ? (
                        <div className="text-center text-slate-400 py-12">
                          <p className="text-lg mb-2">👋 Welcome to your AI assistant!</p>
                          <p className="text-sm">Ask any question about this document to get started.</p>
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
                                  {msg.confidence >= 0.8 ? (
                                    <span className="text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded border border-emerald-500/20">High Confidence</span>
                                  ) : msg.confidence >= 0.5 ? (
                                    <span className="text-amber-400 bg-amber-500/10 px-2 py-0.5 rounded border border-amber-500/20">Medium Confidence</span>
                                  ) : (
                                    <span className="text-red-400 bg-red-500/10 px-2 py-0.5 rounded border border-red-500/20">Low Confidence</span>
                                  )}
                                </div>
                              )}

                              {msg.sender === "assistant" && msg.sources && msg.sources.length > 0 && (
                                <div className="flex flex-wrap gap-1.5 pt-1">
                                  <span className="text-slate-500 text-[10px] uppercase font-bold tracking-wider">Sources:</span>
                                  {msg.sources.map((src, index) => (
                                    <button
                                      key={index}
                                      onClick={() => {
                                        setViewerPage(src.page_number);
                                        setViewerChunkIdx(src.chunk_index);
                                        setViewerScore(src.score);
                                        setViewerOpen(true);
                                      }}
                                      className="rounded bg-slate-800/60 hover:bg-slate-700 px-2 py-0.5 text-[11px] font-semibold text-accent-400 border border-slate-700/60"
                                    >
                                      Page {src.page_number}
                                    </button>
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
                          <div className="rounded-xl bg-slate-800/80 px-4 py-3 text-sm text-slate-400">Thinking...</div>
                        </div>
                      )}
                      <div ref={messagesEndRef} />
                    </div>

                    <form onSubmit={handleSendChat} className="flex gap-2 border-t border-slate-800 pt-4">
                      <input
                        type="text"
                        value={chatInput}
                        onChange={(e) => setChatInput(e.target.value)}
                        disabled={!isDocReady || sendingChat}
                        placeholder="Ask a question..."
                        className="flex-1 rounded-lg border border-slate-700 bg-slate-800 px-4 py-3 text-sm text-slate-200 focus:outline-none focus:border-primary-500"
                      />
                      <button
                        type="submit"
                        disabled={!isDocReady || sendingChat || !chatInput.trim()}
                        className="btn-primary px-6"
                      >
                        Ask
                      </button>
                    </form>
                  </div>
                )}

                {/* 2. Summary Tab */}
                {activeTab === "summary" && (
                  <div className="space-y-6">
                    {reportError && (
                      <div className="rounded-lg border border-red-500/30 bg-red-500/10 px-4 py-3 text-sm text-red-400">
                        {reportError}
                      </div>
                    )}

                    {!report ? (
                      <div className="text-center py-12">
                        <p className="text-slate-400 text-sm mb-4">No summary generated yet.</p>
                        <button
                          onClick={handleGenerateReport}
                          disabled={generatingReport}
                          className="btn-primary"
                        >
                          {generatingReport ? "Generating Summary..." : "Generate AI Summary"}
                        </button>
                      </div>
                    ) : (
                      <div className="space-y-6">
                        <div className="card border-slate-800/80 bg-slate-900/40">
                          <h3 className="text-lg font-bold text-white mb-2">Executive Summary</h3>
                          <p className="text-sm text-slate-300 leading-relaxed whitespace-pre-line">
                            {report.executive_summary}
                          </p>
                        </div>

                        <div>
                          <h3 className="text-md font-bold text-white mb-3">Key Findings</h3>
                          <ul className="space-y-2">
                            {report.key_findings.map((f, i) => (
                              <li key={i} className="flex gap-2 text-sm text-slate-300">
                                <span className="text-primary-400 font-bold">{i + 1}.</span>
                                <span>{f}</span>
                              </li>
                            ))}
                          </ul>
                        </div>

                        <div>
                          <h3 className="text-md font-bold text-white mb-3">Technical Insights</h3>
                          <div className="grid gap-3 md:grid-cols-2">
                            {report.technical_insights.map((ins, i) => (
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

                {/* 3. Study Notes Tab */}
                {activeTab === "notes" && (
                  <div className="space-y-6">
                    {notesError && (
                      <div className="rounded-lg border border-red-500/30 bg-red-500/10 px-4 py-3 text-sm text-red-400">
                        {notesError}
                      </div>
                    )}

                    {!notes ? (
                      <div className="text-center py-12">
                        <p className="text-slate-400 text-sm mb-4">No study notes generated yet.</p>
                        <button
                          onClick={handleGenerateNotes}
                          disabled={generatingNotes}
                          className="btn-primary"
                        >
                          {generatingNotes ? "Generating Notes..." : "Generate Study Notes"}
                        </button>
                      </div>
                    ) : (
                      <div className="space-y-6">
                        <div className="flex justify-end gap-2">
                          <button onClick={handleCopyNotes} className="btn-secondary text-xs px-3 py-1">
                            📋 Copy Notes
                          </button>
                          <button onClick={handleDownloadNotes} className="btn-secondary text-xs px-3 py-1">
                            💾 Download (.txt)
                          </button>
                        </div>

                        <div>
                          <h3 className="text-md font-bold text-white mb-3">⚡ Quick Notes</h3>
                          <ul className="list-disc pl-5 space-y-1 text-sm text-slate-300">
                            {notes.quick_notes.map((n, i) => (
                              <li key={i}>{n}</li>
                            ))}
                          </ul>
                        </div>

                        <div>
                          <h3 className="text-md font-bold text-white mb-3">📖 Detailed Notes</h3>
                          <ul className="list-disc pl-5 space-y-1 text-sm text-slate-300">
                            {notes.detailed_notes.map((n, i) => (
                              <li key={i}>{n}</li>
                            ))}
                          </ul>
                        </div>

                        <div>
                          <h3 className="text-md font-bold text-white mb-3">🔁 Revision Notes</h3>
                          <ul className="list-disc pl-5 space-y-1 text-sm text-slate-300">
                            {notes.revision_notes.map((n, i) => (
                              <li key={i}>{n}</li>
                            ))}
                          </ul>
                        </div>
                      </div>
                    )}
                  </div>
                )}

                {/* 4. Interview Questions Tab */}
                {activeTab === "interview" && (
                  <div className="space-y-6">
                    {questionsError && (
                      <div className="rounded-lg border border-red-500/30 bg-red-500/10 px-4 py-3 text-sm text-red-400">
                        {questionsError}
                      </div>
                    )}

                    {!questions ? (
                      <div className="text-center py-12">
                        <p className="text-slate-400 text-sm mb-4">No questions generated yet.</p>
                        <button
                          onClick={handleGenerateQuestions}
                          disabled={generatingQuestions}
                          className="btn-primary"
                        >
                          {generatingQuestions ? "Generating Prep Questions..." : "Generate AI Interview Prep"}
                        </button>
                      </div>
                    ) : (
                      <div className="space-y-6">
                        <div className="flex justify-between items-center">
                          <h3 className="text-lg font-bold text-white">Interview Questions</h3>
                          <button
                            onClick={handleGenerateQuestions}
                            disabled={generatingQuestions}
                            className="btn-secondary text-xs px-3 py-1.5"
                          >
                            🔄 Regenerate / More
                          </button>
                        </div>

                        {["beginner", "intermediate", "advanced"].map((level) => (
                          <div key={level}>
                            <h4 className="text-sm font-bold text-primary-400 uppercase tracking-wider mb-3">
                              {level} Level
                            </h4>
                            <div className="space-y-3">
                              {questions[level]?.map((q, idx) => (
                                <div key={idx} className="rounded-lg border border-slate-800 bg-slate-900/40 p-4 space-y-2">
                                  <p className="text-sm font-bold text-slate-100">Q: {q.question}</p>
                                  <p className="text-sm text-slate-300">A: {q.answer}</p>
                                  <p className="text-xs text-slate-500">Source: {q.source}</p>
                                </div>
                              ))}
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}

                {/* 5. Research Report Tab */}
                {activeTab === "report" && (
                  <div className="space-y-6">
                    {!report ? (
                      <div className="text-center py-12">
                        <p className="text-slate-400 text-sm mb-4">No report generated yet.</p>
                        <button
                          onClick={handleGenerateReport}
                          disabled={generatingReport}
                          className="btn-primary"
                        >
                          Generate Complete Report
                        </button>
                      </div>
                    ) : (
                      <div className="space-y-6">
                        <div>
                          <h3 className="text-lg font-bold text-white mb-2">Important Concepts</h3>
                          <div className="grid gap-4 sm:grid-cols-2">
                            {report.important_concepts?.map((c, i) => (
                              <div key={i} className="rounded-xl border border-slate-800 bg-slate-900/20 p-4">
                                <h4 className="text-sm font-bold text-primary-400 mb-1">{c.concept_name}</h4>
                                <p className="text-xs text-slate-300 leading-relaxed mb-2">{c.explanation}</p>
                                <span className="text-[10px] text-slate-500">Citation: {c.source}</span>
                              </div>
                            ))}
                          </div>
                        </div>

                        <div>
                          <h3 className="text-lg font-bold text-white mb-3">Action Items</h3>
                          <ul className="space-y-2">
                            {report.action_items?.map((item, i) => (
                              <li key={i} className="flex gap-2 text-sm text-slate-300">
                                <span className="text-accent-400 font-bold">✔</span>
                                <span>{item}</span>
                              </li>
                            ))}
                          </ul>
                        </div>
                      </div>
                    )}
                  </div>
                )}

              </div>
            </div>
          </div>

        </div>
      )}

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

export default ResearchDashboard;
