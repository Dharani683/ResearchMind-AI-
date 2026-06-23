import { useEffect, useState } from "react";
import api from "../services/api";

function AgentWorkspace() {
  const [documents, setDocuments] = useState([]);
  const [selectedIds, setSelectedIds] = useState([]);
  const [loadingDocs, setLoadingDocs] = useState(true);
  const [error, setError] = useState("");

  // Input states
  const [query, setQuery] = useState("");
  const [agentMode, setAgentMode] = useState("research"); // 'research', 'report', 'presentation', 'notes', 'questions'

  // Execution states
  const [executing, setExecuting] = useState(false);
  const [execSteps, setExecSteps] = useState([]);
  const [execResponse, setExecResponse] = useState(null);
  const [execError, setExecError] = useState("");

  // Tabs for displaying generated output parts
  const [activeTab, setActiveTab] = useState("research");

  useEffect(() => {
    async function loadDocuments() {
      try {
        const data = await api.getDocuments();
        const indexedDocs = data.filter((d) => d.status === "indexed");
        setDocuments(indexedDocs);
      } catch (err) {
        setError(err.message || "Failed to load indexed documents.");
      } finally {
        setLoadingDocs(false);
      }
    }
    loadDocuments();
  }, []);

  const handleToggleDoc = (docId) => {
    setSelectedIds((prev) =>
      prev.includes(docId) ? prev.filter((id) => id !== docId) : [...prev, docId]
    );
  };

  const handleRunAgent = async (e) => {
    e.preventDefault();
    if (selectedIds.length === 0) {
      setExecError("Please select at least one document.");
      return;
    }
    if (!query.trim()) {
      setExecError("Please enter a research query or prompt.");
      return;
    }

    setExecuting(true);
    setExecError("");
    setExecResponse(null);
    setExecSteps(["supervisor", "research"]); // Initial steps

    try {
      let response;
      if (agentMode === "research") {
        response = await api.runAgentResearch(selectedIds, query);
      } else if (agentMode === "report") {
        response = await api.runAgentReport(selectedIds, query);
      } else if (agentMode === "presentation") {
        response = await api.runAgentPresentation(selectedIds, query);
      } else if (agentMode === "notes") {
        response = await api.runAgentNotes(selectedIds, query);
      } else if (agentMode === "questions") {
        response = await api.runAgentQuestions(selectedIds, query);
      }

      setExecSteps(response.workflow_steps || ["supervisor", "research", agentMode, "citation", "composer"]);
      setExecResponse(response);
      setActiveTab(agentMode); // Set active tab matching execution type
    } catch (err) {
      setExecError(err.message || "Multi-Agent workflow execution failed.");
    } finally {
      setExecuting(false);
    }
  };

  const isSelectionValid = selectedIds.length > 0;

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      {/* Header */}
      <div className="mb-6">
        <h1 className="text-3xl font-bold text-white">LangGraph Agent Workspace</h1>
        <p className="mt-2 text-slate-400">
          Coordinate specialized AI agents dynamically to solve complex research questions.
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
            <p className="text-sm text-slate-400">Loading Agent Workspace...</p>
          </div>
        </div>
      ) : documents.length === 0 ? (
        <div className="flex h-96 flex-col items-center justify-center text-center card">
          <span className="mb-4 text-5xl">🤖</span>
          <h2 className="mb-2 text-xl font-bold text-white">No Indexed Documents Found</h2>
          <p className="max-w-md text-sm text-slate-400 mb-6">
            You must have indexed documents in your library to start multi-agent analysis.
          </p>
          <a href="/dashboard" className="btn-primary">
            Go to Library &rarr;
          </a>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-4">
          
          {/* Left Sidebar - Inputs & Document Selector */}
          <div className="lg:col-span-1 flex flex-col gap-4">
            <div className="card flex flex-col gap-4 h-[650px] lg:h-[700px] overflow-y-auto">
              <div>
                <h3 className="font-semibold text-white text-sm uppercase tracking-wider mb-2">
                  1. Target Documents
                </h3>
                <div className="space-y-2 max-h-[220px] overflow-y-auto pr-1">
                  {documents.map((doc) => (
                    <label
                      key={doc.id}
                      className={`flex items-start gap-3 rounded-lg border p-2 cursor-pointer transition select-none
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
                        className="mt-1 h-3.5 w-3.5 rounded border-slate-700 bg-slate-800 text-primary-600 focus:ring-primary-500"
                      />
                      <span className="text-xs truncate break-all block leading-tight text-slate-200">
                        {doc.file_name}
                      </span>
                    </label>
                  ))}
                </div>
              </div>

              <div className="border-t border-slate-800 pt-3">
                <h3 className="font-semibold text-white text-sm uppercase tracking-wider mb-2">
                  2. Choose Agent Mode
                </h3>
                <select
                  value={agentMode}
                  onChange={(e) => setAgentMode(e.target.value)}
                  className="w-full rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-xs text-slate-200 focus:outline-none"
                >
                  <option value="research">Comprehensive Research</option>
                  <option value="report">Structured Report Writer</option>
                  <option value="presentation">Presentation Slide Planner</option>
                  <option value="notes">Intelligent Notes Generator</option>
                  <option value="questions">Interview Questions Writer</option>
                </select>
              </div>

              <form onSubmit={handleRunAgent} className="border-t border-slate-800 pt-3 flex flex-col gap-3">
                <h3 className="font-semibold text-white text-sm uppercase tracking-wider">
                  3. Query / Goal prompt
                </h3>
                <textarea
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  required
                  placeholder="Enter research prompt..."
                  className="w-full h-24 rounded-lg border border-slate-700 bg-slate-800 p-2 text-xs text-slate-200 focus:outline-none focus:border-primary-500 resize-none"
                />

                {execError && (
                  <p className="text-red-400 text-xs bg-red-500/5 p-2 rounded border border-red-500/20">
                    {execError}
                  </p>
                )}

                <button
                  type="submit"
                  disabled={executing || !isSelectionValid || !query.trim()}
                  className="btn-primary w-full py-2.5 text-xs flex items-center justify-center gap-2"
                >
                  {executing ? (
                    <>
                      <div className="h-3 w-3 animate-spin rounded-full border-2 border-white border-t-transparent" />
                      Invoking Graph...
                    </>
                  ) : (
                    "Execute Workflow"
                  )}
                </button>
              </form>
            </div>
          </div>

          {/* Right Main Panel */}
          <div className="lg:col-span-3 flex flex-col gap-4">
            
            {/* Workflow Visualization Trace */}
            <div className="card p-4 border-slate-800/80 bg-slate-900/20">
              <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-3">
                Agent execution plan (LangGraph Workflow)
              </h3>
              
              <div className="flex items-center flex-wrap gap-2 text-xs">
                {/* 1. Supervisor Node */}
                <div className={`px-3 py-1.5 rounded-lg border font-mono transition
                  ${
                    execSteps.includes("supervisor")
                      ? "border-emerald-500 bg-emerald-500/10 text-emerald-400 font-bold"
                      : "border-slate-800 bg-slate-900/40 text-slate-500"
                  }
                `}>
                  🤖 Supervisor Agent
                </div>
                <span className="text-slate-600">&rarr;</span>

                {/* 2. Research Node */}
                <div className={`px-3 py-1.5 rounded-lg border font-mono transition
                  ${
                    execSteps.includes("research")
                      ? "border-emerald-500 bg-emerald-500/10 text-emerald-400 font-bold"
                      : "border-slate-800 bg-slate-900/40 text-slate-500"
                  }
                `}>
                  🔍 Research Agent
                </div>
                <span className="text-slate-600">&rarr;</span>

                {/* 3. Specialized Task Node */}
                <div className={`px-3 py-1.5 rounded-lg border font-mono transition capitalize
                  ${
                    execSteps.includes(agentMode)
                      ? "border-emerald-500 bg-emerald-500/10 text-emerald-400 font-bold"
                      : "border-slate-800 bg-slate-900/40 text-slate-500"
                  }
                `}>
                  ⚙ {agentMode} Agent
                </div>
                <span className="text-slate-600">&rarr;</span>

                {/* 4. Citation Node */}
                <div className={`px-3 py-1.5 rounded-lg border font-mono transition
                  ${
                    execSteps.includes("citation")
                      ? "border-emerald-500 bg-emerald-500/10 text-emerald-400 font-bold"
                      : "border-slate-800 bg-slate-900/40 text-slate-500"
                  }
                `}>
                  📌 Citation Agent
                </div>
                <span className="text-slate-600">&rarr;</span>

                {/* 5. Composer Node */}
                <div className={`px-3 py-1.5 rounded-lg border font-mono transition
                  ${
                    execSteps.includes("composer")
                      ? "border-emerald-500 bg-emerald-500/10 text-emerald-400 font-bold"
                      : "border-slate-800 bg-slate-900/40 text-slate-500"
                  }
                `}>
                  🏁 Final Composer
                </div>
              </div>
            </div>

            {/* Response Contents */}
            <div className="card flex-1 flex flex-col h-[480px] lg:h-[530px] p-0 overflow-hidden">
              
              {/* Tab Navigation */}
              <div className="border-b border-slate-800 bg-slate-900/60 px-4 flex gap-1 overflow-x-auto">
                {[
                  { id: "research", name: "Research Output", icon: "🔍" },
                  { id: "summary", name: "Summary", icon: "📑" },
                  { id: "notes", name: "Study Notes", icon: "📓" },
                  { id: "questions", name: "Interview prep", icon: "💡" },
                  { id: "report", name: "Report Details", icon: "📝" },
                  { id: "presentation", name: "Presentation outline", icon: "📊" },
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

              {/* Outputs display area */}
              <div className="flex-1 overflow-y-auto p-6 scrollbar-thin">
                {!execResponse ? (
                  <div className="text-center text-slate-500 py-12">
                    <span className="text-5xl mb-4 block">🤖</span>
                    <p className="text-sm">Enter configurations on the left panel and click &quot;Execute Workflow&quot; to invoke agents.</p>
                  </div>
                ) : (
                  <div className="space-y-6">
                    {/* General confidence badge */}
                    <div className="flex justify-between items-center bg-slate-950/40 p-3 rounded-lg border border-slate-800">
                      <span className="text-xs text-slate-400">Confidence metric:</span>
                      <span className="text-xs font-bold text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded border border-emerald-500/20">
                        Score: {(execResponse.confidence * 100).toFixed(0)}%
                      </span>
                    </div>

                    {/* Active tab contents */}
                    {activeTab === "research" && (
                      <div className="prose prose-slate max-w-none text-slate-200 text-sm leading-relaxed whitespace-pre-wrap font-sans">
                        {execResponse.answer}
                      </div>
                    )}

                    {activeTab === "summary" && (
                      <div className="prose prose-slate max-w-none text-slate-200 text-sm leading-relaxed whitespace-pre-wrap font-sans">
                        {execResponse.answer.includes("### Summary:") 
                          ? execResponse.answer.split("### Summary:")[1]?.split("###")[0] 
                          : execResponse.answer}
                      </div>
                    )}

                    {activeTab === "notes" && (
                      <div className="prose prose-slate max-w-none text-slate-200 text-sm leading-relaxed whitespace-pre-wrap font-sans">
                        {execResponse.answer.includes("### Study Notes:") 
                          ? execResponse.answer.split("### Study Notes:")[1]?.split("###")[0] 
                          : execResponse.answer}
                      </div>
                    )}

                    {activeTab === "questions" && (
                      <div className="prose prose-slate max-w-none text-slate-200 text-sm leading-relaxed whitespace-pre-wrap font-sans">
                        {execResponse.answer.includes("### Questions:") 
                          ? execResponse.answer.split("### Questions:")[1]?.split("###")[0] 
                          : execResponse.answer}
                      </div>
                    )}

                    {activeTab === "report" && (
                      <div className="prose prose-slate max-w-none text-slate-200 text-sm leading-relaxed whitespace-pre-wrap font-sans">
                        {execResponse.answer.includes("### Research Report:") 
                          ? execResponse.answer.split("### Research Report:")[1]?.split("###")[0] 
                          : execResponse.answer}
                      </div>
                    )}

                    {activeTab === "presentation" && (
                      <div className="prose prose-slate max-w-none text-slate-200 text-sm leading-relaxed whitespace-pre-wrap font-sans">
                        {execResponse.answer.includes("### Slide Presentation Outline:") 
                          ? execResponse.answer.split("### Slide Presentation Outline:")[1]?.split("###")[0] 
                          : execResponse.answer}
                      </div>
                    )}

                    {/* Sources section */}
                    {execResponse.sources && execResponse.sources.length > 0 && (
                      <div className="space-y-2 pt-4 border-t border-slate-800">
                        <span className="text-[10px] uppercase font-bold tracking-wider text-slate-500 block">Workflow Citation Sources:</span>
                        <div className="grid gap-2 sm:grid-cols-2">
                          {execResponse.sources.map((src, i) => (
                            <div key={i} className="text-xs bg-slate-900/40 border border-slate-800 p-2 rounded break-all">
                              <span className="font-bold text-slate-200 block mb-0.5">{src.document_name}</span>
                              <span className="text-slate-400">Page {src.page_number} (relevance score: {(src.score * 100).toFixed(0)}%)</span>
                            </div>
                          ))}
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
    </div>
  );
}

export default AgentWorkspace;
