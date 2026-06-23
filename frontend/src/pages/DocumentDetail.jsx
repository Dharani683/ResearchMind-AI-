import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import api from "../services/api";

function DocumentDetail() {
  const { documentId } = useParams();
  const [document, setDocument] = useState(null);
  const [chunksData, setChunksData] = useState(null);
  const [indexStatus, setIndexStatus] = useState(null);
  const [loading, setLoading] = useState(true);
  const [indexing, setIndexing] = useState(false);
  const [indexSuccess, setIndexSuccess] = useState("");
  const [indexError, setIndexError] = useState("");
  const [error, setError] = useState("");

  async function loadData() {
    try {
      const doc = await api.getDocument(documentId);
      setDocument(doc);
      
      if (doc.status === "completed" || doc.status === "indexed" || doc.status === "processed") {
        const chunks = await api.getDocumentChunks(documentId);
        setChunksData(chunks);
        
        const idxStat = await api.getIndexStatus(documentId);
        setIndexStatus(idxStat);
      }
    } catch (err) {
      setError(err.message || "Failed to load document details.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadData();
  }, [documentId]);

  const handleIndex = async () => {
    setIndexing(true);
    setIndexSuccess("");
    setIndexError("");
    try {
      const result = await api.indexDocument(documentId);
      setIndexSuccess(result.message || "Document indexed successfully!");
      // Reload page data to get the updated status
      await loadData();
    } catch (err) {
      setIndexError(err.message || "Failed to generate embeddings. Please try again.");
    } finally {
      setIndexing(false);
    }
  };

  if (loading) {
    return (
      <div className="flex min-h-[60vh] items-center justify-center">
        <div className="flex flex-col items-center gap-3">
          <div className="h-10 w-10 animate-spin rounded-full border-2 border-primary-500 border-t-transparent" />
          <p className="text-sm text-slate-400">Loading document details...</p>
        </div>
      </div>
    );
  }

  if (error || !document) {
    return (
      <div className="page-container">
        <div className="rounded-lg border border-red-500/30 bg-red-500/10 p-6 text-center">
          <p className="text-red-400 font-medium mb-4">{error || "Document not found."}</p>
          <Link to="/dashboard" className="btn-primary inline-block">
            Back to Dashboard
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="page-container max-w-5xl mx-auto">
      <div className="mb-6">
        <Link to="/dashboard" className="text-sm font-medium text-slate-400 hover:text-white transition flex items-center gap-1">
          &larr; Back to Dashboard
        </Link>
      </div>

      <div className="mb-8 flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white mb-2">{document.file_name}</h1>
          <p className="text-sm text-slate-400">ID: {document.id}</p>
        </div>
        <div className="flex items-center gap-3">
          <span className={`inline-flex items-center rounded-full px-3 py-1 text-xs font-semibold capitalize
            ${document.status === "indexed" ? "bg-emerald-500/10 text-emerald-400 border border-emerald-500/20" : ""}
            ${document.status === "completed" || document.status === "processed" ? "bg-blue-500/10 text-blue-400 border border-blue-500/20" : ""}
            ${document.status === "processing" ? "bg-amber-500/10 text-amber-400 border border-amber-500/20 animate-pulse" : ""}
            ${document.status === "pending" || document.status === "uploaded" ? "bg-slate-500/10 text-slate-400 border border-slate-500/20" : ""}
            ${document.status === "failed" ? "bg-red-500/10 text-red-400 border border-red-500/20" : ""}
          `}>
            {document.status}
          </span>
        </div>
      </div>

      {indexSuccess && (
        <div className="mb-6 rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-400">
          {indexSuccess}
        </div>
      )}

      {indexError && (
        <div className="mb-6 rounded-lg border border-red-500/30 bg-red-500/10 px-4 py-3 text-sm text-red-400">
          {indexError}
        </div>
      )}

      <div className="grid gap-6 md:grid-cols-3 mb-8">
        <div className="card">
          <p className="text-sm text-slate-500 mb-1">Upload Date</p>
          <p className="text-lg font-semibold text-slate-200">
            {new Date(document.created_at).toLocaleString()}
          </p>
        </div>
        <div className="card">
          <p className="text-sm text-slate-500 mb-1">Pages Processed</p>
          <p className="text-3xl font-bold text-primary-400">{document.pages_processed || 0}</p>
        </div>
        <div className="card">
          <p className="text-sm text-slate-500 mb-1">Chunks Created</p>
          <p className="text-3xl font-bold text-accent-400">{document.chunks_created || 0}</p>
        </div>
      </div>

      <div className="card mb-8 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 className="text-lg font-semibold text-white mb-1">Vector Index Status</h2>
          {indexStatus ? (
            <p className="text-sm text-slate-400">
              FAISS Index: <span className="font-medium text-slate-200">{indexStatus.index_exists ? "Available" : "Missing"}</span> | 
              Metadata: <span className="font-medium text-slate-200">{indexStatus.metadata_exists ? "Available" : "Missing"}</span>
            </p>
          ) : (
            <p className="text-sm text-slate-400">Vector indexing status is unavailable.</p>
          )}
        </div>
        <div>
          {document.status !== "indexed" && (
            <button
              onClick={handleIndex}
              disabled={indexing || document.status === "failed" || document.status === "processing"}
              className="btn-primary disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {indexing ? "Generating Embeddings..." : "Generate Embeddings"}
            </button>
          )}
        </div>
      </div>

      {(document.status === "completed" || document.status === "indexed" || document.status === "processed") && chunksData && (
        <div className="mt-8">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-xl font-bold text-white">Extracted Document Chunks ({chunksData.total_chunks})</h2>
          </div>
          
          <div className="space-y-4">
            {chunksData.chunks.map((chunk) => (
              <div key={chunk.id} className="card bg-slate-900/60 hover:bg-slate-900/80 transition-all duration-250">
                <div className="flex items-center justify-between mb-3 border-b border-slate-800/60 pb-2">
                  <span className="text-xs font-semibold text-primary-400 bg-primary-500/10 px-2 py-0.5 rounded-full">
                    Chunk {chunk.chunk_index + 1}
                  </span>
                  <span className="text-xs text-slate-500 font-medium">
                    Page {chunk.page_number}
                  </span>
                </div>
                <p className="text-sm text-slate-300 leading-relaxed font-mono whitespace-pre-wrap">
                  {chunk.chunk_text}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}

      {document.status === "failed" && (
        <div className="rounded-lg border border-red-500/20 bg-red-500/5 p-6 text-center">
          <p className="text-sm text-red-400">
            Text extraction and chunking failed for this document. Please verify that the PDF is valid, not password-protected, and contains selectable text.
          </p>
        </div>
      )}
    </div>
  );
}

export default DocumentDetail;
