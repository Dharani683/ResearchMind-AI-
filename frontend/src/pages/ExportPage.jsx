import { useEffect, useState } from "react";
import api from "../services/api";

function ExportPage() {
  const [documents, setDocuments] = useState([]);
  const [selectedIds, setSelectedIds] = useState([]);
  const [loadingDocs, setLoadingDocs] = useState(true);
  const [error, setError] = useState("");

  // Input States
  const [title, setTitle] = useState("Research Report Overview");
  const [outputType, setOutputType] = useState("ppt"); // 'ppt', 'pdf', 'docx'
  const [slideCount, setSlideCount] = useState(8);

  // Status States
  const [generating, setGenerating] = useState(false);
  const [successMessage, setSuccessMessage] = useState("");
  const [genError, setGenError] = useState("");

  // History State
  const [history, setHistory] = useState([]);
  const [loadingHistory, setLoadingHistory] = useState(true);

  // Fetch documents and export history
  async function loadHistory() {
    setLoadingHistory(true);
    try {
      const data = await api.getGeneratedOutputs();
      setHistory(data);
    } catch (err) {
      console.error("Failed to load export history:", err);
    } finally {
      setLoadingHistory(false);
    }
  }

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
    loadHistory();
  }, []);

  const handleToggleDoc = (docId) => {
    setSelectedIds((prev) =>
      prev.includes(docId) ? prev.filter((id) => id !== docId) : [...prev, docId]
    );
  };

  const handleGenerate = async (e) => {
    e.preventDefault();
    if (selectedIds.length === 0) {
      setGenError("Please select at least one document.");
      return;
    }

    setGenerating(true);
    setSuccessMessage("");
    setGenError("");

    try {
      let response;
      if (outputType === "ppt") {
        response = await api.generatePPT(selectedIds, title, slideCount);
      } else {
        response = await api.generateReport(selectedIds, title, outputType);
      }

      setSuccessMessage(response.message || "File generated successfully!");
      // Reload export history list
      await loadHistory();
    } catch (err) {
      setGenError(err.message || "Generation failed. Please try again.");
    } finally {
      setGenerating(false);
    }
  };

  const handleDownload = async (outputId, fileName) => {
    try {
      await api.downloadOutput(outputId, fileName);
    } catch (err) {
      alert("Failed to download file. It might have been deleted from local storage.");
    }
  };

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      {/* Header */}
      <div className="mb-6">
        <h1 className="text-3xl font-bold text-white">Export & Outputs Generator</h1>
        <p className="mt-2 text-slate-400">
          Package your research findings. Generate presentation slide decks and structured report documents instantly.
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
            <p className="text-sm text-slate-400">Loading export library...</p>
          </div>
        </div>
      ) : documents.length === 0 ? (
        <div className="flex h-96 flex-col items-center justify-center text-center card">
          <span className="mb-4 text-5xl">📄</span>
          <h2 className="mb-2 text-xl font-bold text-white">No Indexed Documents</h2>
          <p className="max-w-md text-sm text-slate-400 mb-6">
            Please upload and index documents before generating presentation slides or reports.
          </p>
          <a href="/upload" className="btn-primary">
            Upload & Index &rarr;
          </a>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
          
          {/* Left Inputs Panel */}
          <div className="lg:col-span-2 space-y-6">
            <form onSubmit={handleGenerate} className="card space-y-6">
              <h2 className="text-xl font-bold text-white mb-4">Export Configurations</h2>

              {/* Selection */}
              <div>
                <label className="block text-sm font-semibold text-slate-300 mb-2">
                  Select Documents to Include
                </label>
                <div className="grid gap-3 sm:grid-cols-2 max-h-[250px] overflow-y-auto pr-1">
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
                        <p className="text-xs font-semibold break-all leading-tight text-slate-200">
                          {doc.file_name}
                        </p>
                      </div>
                    </label>
                  ))}
                </div>
              </div>

              {/* Form parameters */}
              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label className="block text-sm font-semibold text-slate-300 mb-2">
                    Title of Output
                  </label>
                  <input
                    type="text"
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                    required
                    className="w-full rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-sm text-slate-200 focus:border-primary-500 focus:outline-none"
                  />
                </div>

                <div>
                  <label className="block text-sm font-semibold text-slate-300 mb-2">
                    Format type
                  </label>
                  <select
                    value={outputType}
                    onChange={(e) => setOutputType(e.target.value)}
                    className="w-full rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-sm text-slate-200 focus:border-primary-500 focus:outline-none"
                  >
                    <option value="ppt">PowerPoint Slideshow (.pptx)</option>
                    <option value="pdf">Research Report (.pdf)</option>
                    <option value="docx">Research Report (.docx)</option>
                  </select>
                </div>
              </div>

              {outputType === "ppt" && (
                <div>
                  <label className="block text-sm font-semibold text-slate-300 mb-2">
                    Slide Count ({slideCount})
                  </label>
                  <input
                    type="range"
                    min="5"
                    max="15"
                    value={slideCount}
                    onChange={(e) => setSlideCount(parseInt(e.target.value))}
                    className="w-full h-2 bg-slate-800 rounded-lg appearance-none cursor-pointer accent-primary-500"
                  />
                  <div className="flex justify-between text-xs text-slate-500 mt-1">
                    <span>5 slides</span>
                    <span>10 slides</span>
                    <span>15 slides</span>
                  </div>
                </div>
              )}

              {genError && (
                <div className="rounded-lg border border-red-500/20 bg-red-500/5 px-4 py-3 text-sm text-red-400">
                  {genError}
                </div>
              )}

              {successMessage && (
                <div className="rounded-lg border border-emerald-500/20 bg-emerald-500/5 px-4 py-3 text-sm text-emerald-400">
                  {successMessage}
                </div>
              )}

              <button
                type="submit"
                disabled={generating || selectedIds.length === 0}
                className="btn-primary w-full py-3 flex items-center justify-center gap-2"
              >
                {generating ? (
                  <>
                    <div className="h-4 w-4 animate-spin rounded-full border-2 border-white border-t-transparent" />
                    Packaging output files...
                  </>
                ) : (
                  `Generate ${outputType.toUpperCase()}`
                )}
              </button>
            </form>
          </div>

          {/* Right History Panel */}
          <div className="lg:col-span-1">
            <div className="card h-full flex flex-col min-h-[500px]">
              <h3 className="font-bold text-white text-lg border-b border-slate-800 pb-3 mb-4">
                Export History
              </h3>

              {loadingHistory ? (
                <div className="flex-1 flex items-center justify-center">
                  <div className="h-6 w-6 animate-spin rounded-full border-2 border-primary-500 border-t-transparent" />
                </div>
              ) : history.length === 0 ? (
                <p className="text-center text-slate-500 text-sm py-12">No files exported yet.</p>
              ) : (
                <div className="space-y-3 overflow-y-auto flex-1 pr-1 max-h-[550px] scrollbar-thin">
                  {history.map((item) => (
                    <div
                      key={item.id}
                      className="rounded-lg border border-slate-800 bg-slate-900/40 p-4 space-y-3"
                    >
                      <div className="flex items-start justify-between gap-2">
                        <div className="min-w-0">
                          <p className="text-xs font-bold text-slate-200 truncate" title={item.file_name}>
                            {item.file_name}
                          </p>
                          <span className="text-[10px] text-slate-500">
                            {new Date(item.created_at).toLocaleString()}
                          </span>
                        </div>
                        <span className="rounded bg-slate-800 px-2 py-0.5 text-[9px] font-bold text-primary-400 uppercase">
                          {item.output_type}
                        </span>
                      </div>

                      <button
                        onClick={() => handleDownload(item.id, item.file_name)}
                        className="btn-secondary w-full text-center py-1.5 text-xs"
                      >
                        📥 Download File
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

        </div>
      )}
    </div>
  );
}

export default ExportPage;
