import { useEffect, useState } from "react";
import api from "../services/api";

function SourceViewer({ isOpen, onClose, documentId, pageNumber, chunkIndex, score, docSources }) {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [chunkDetails, setChunkDetails] = useState(null);

  useEffect(() => {
    if (!isOpen || !documentId || pageNumber === undefined || chunkIndex === undefined) {
      return;
    }

    async function fetchDetails() {
      setLoading(true);
      setError("");
      setChunkDetails(null);
      try {
        if (!docSources || docSources.length === 0) {
          throw new Error("Source metadata is loading or unavailable.");
        }
        
        // Find chunk_id by pageNumber and chunkIndex
        const matchedSource = docSources.find(
          (s) => s.page_number === pageNumber && s.chunk_index === chunkIndex
        );

        if (!matchedSource) {
          throw new Error(`Could not locate chunk metadata for Page ${pageNumber}, Chunk ${chunkIndex}.`);
        }

        const details = await api.getChunkDetails(documentId, matchedSource.chunk_id);
        setChunkDetails(details);
      } catch (err) {
        setError(err.message || "Failed to load source chunk text.");
      } finally {
        setLoading(false);
      }
    }

    fetchDetails();
  }, [isOpen, documentId, pageNumber, chunkIndex, docSources]);

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-sm">
      <div className="w-full max-w-2xl rounded-2xl border border-slate-800 bg-slate-900 p-6 shadow-2xl animate-in fade-in zoom-in-95 duration-200">
        
        {/* Header */}
        <div className="flex items-center justify-between border-b border-slate-800 pb-4 mb-4">
          <div className="flex items-center gap-2">
            <span className="text-xl">📄</span>
            <h3 className="text-lg font-bold text-white">Document Source Viewer</h3>
          </div>
          <button
            onClick={onClose}
            className="rounded-lg p-1 text-slate-400 hover:bg-slate-800 hover:text-white transition"
          >
            ✕
          </button>
        </div>

        {/* Content */}
        {loading ? (
          <div className="flex flex-col items-center justify-center py-12 gap-3">
            <div className="h-8 w-8 animate-spin rounded-full border-2 border-primary-500 border-t-transparent" />
            <p className="text-sm text-slate-400">Retrieving source text from document...</p>
          </div>
        ) : error ? (
          <div className="rounded-lg border border-red-500/20 bg-red-500/5 p-4 text-center text-sm text-red-400">
            {error}
          </div>
        ) : chunkDetails ? (
          <div className="space-y-4">
            {/* Meta badges */}
            <div className="flex flex-wrap gap-2">
              <span className="rounded-full bg-slate-800 px-3 py-1 text-xs font-semibold text-slate-300">
                Page: <span className="text-white">{chunkDetails.page_number}</span>
              </span>
              <span className="rounded-full bg-slate-800 px-3 py-1 text-xs font-semibold text-slate-300">
                Chunk Index: <span className="text-white">{chunkDetails.chunk_index}</span>
              </span>
              {score !== undefined && (
                <span className="rounded-full bg-emerald-500/10 px-3 py-1 text-xs font-semibold text-emerald-400 border border-emerald-500/20">
                  Confidence Score: <span className="font-bold">{(score * 100).toFixed(1)}%</span>
                </span>
              )}
            </div>

            {/* Chunk Text Container */}
            <div>
              <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-2">Source Text</h4>
              <div className="rounded-xl border border-slate-800/80 bg-slate-950 p-4 max-h-[300px] overflow-y-auto scrollbar-thin">
                <p className="text-sm text-slate-200 leading-relaxed font-mono whitespace-pre-wrap">
                  {chunkDetails.chunk_text}
                </p>
              </div>
            </div>
          </div>
        ) : (
          <p className="text-center text-sm text-slate-400 py-6">No source details loaded.</p>
        )}

        {/* Footer */}
        <div className="flex justify-end border-t border-slate-800 pt-4 mt-6">
          <button onClick={onClose} className="btn-secondary px-5 py-2 text-sm">
            Close Viewer
          </button>
        </div>

      </div>
    </div>
  );
}

export default SourceViewer;
