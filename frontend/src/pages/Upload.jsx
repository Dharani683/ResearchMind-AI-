import { useState } from "react";
import { useNavigate } from "react-router-dom";
import api from "../services/api";

function Upload() {
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [dragActive, setDragActive] = useState(false);
  const navigate = useNavigate();

  const handleDrag = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") {
      setDragActive(true);
    } else if (e.type === "dragleave") {
      setDragActive(false);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      validateAndSetFile(e.dataTransfer.files[0]);
    }
  };

  const handleFileChange = (e) => {
    if (e.target.files && e.target.files[0]) {
      validateAndSetFile(e.target.files[0]);
    }
  };

  const validateAndSetFile = (selectedFile) => {
    setError("");
    const isPDF = selectedFile.name.toLowerCase().endsWith(".pdf") || selectedFile.type === "application/pdf";
    if (!isPDF) {
      setError("Please select a PDF document only.");
      setFile(null);
      return;
    }
    setFile(selectedFile);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!file) {
      setError("Please select a file to upload.");
      return;
    }

    setError("");
    setLoading(true);

    const formData = new FormData();
    formData.append("file", file);

    try {
      const result = await api.uploadDocument(formData);
      navigate(`/documents/${result.document_id}`);
    } catch (err) {
      setError(err.message || "Failed to process PDF. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="page-container">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-white">Upload Documents</h1>
        <p className="mt-2 text-slate-400">
          Upload PDF documents to automatically parse pages, extract text, and segment them into character chunks.
        </p>
      </div>

      <div className="card mx-auto max-w-2xl">
        {error && (
          <div className="mb-6 rounded-lg border border-red-500/30 bg-red-500/10 px-4 py-3 text-sm text-red-400">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit}>
          <div
            onDragEnter={handleDrag}
            onDragOver={handleDrag}
            onDragLeave={handleDrag}
            onDrop={handleDrop}
            className={`flex flex-col items-center justify-center rounded-lg border-2 border-dashed px-6 py-16 text-center transition-colors
              ${dragActive ? "border-primary-500 bg-primary-500/5" : "border-slate-700 bg-slate-900/40"}
              ${loading ? "opacity-50 pointer-events-none" : ""}
            `}
          >
            <span className="mb-4 text-5xl">📄</span>
            {file ? (
              <div>
                <h3 className="text-lg font-semibold text-white mb-1">
                  Selected File
                </h3>
                <p className="text-sm text-primary-400 font-medium mb-6">
                  {file.name} ({(file.size / (1024 * 1024)).toFixed(2)} MB)
                </p>
              </div>
            ) : (
              <div>
                <h2 className="mb-2 text-lg font-semibold text-white">
                  Drag & drop your PDF here
                </h2>
                <p className="mb-6 text-sm text-slate-400">
                  Only PDF files are supported
                </p>
              </div>
            )}

            <div className="flex flex-col sm:flex-row items-center gap-4">
              <label className="btn-secondary cursor-pointer">
                <span>Choose File</span>
                <input
                  type="file"
                  accept="application/pdf,.pdf"
                  onChange={handleFileChange}
                  className="hidden"
                  disabled={loading}
                />
              </label>

              {file && (
                <button
                  type="submit"
                  disabled={loading}
                  className="btn-primary"
                >
                  {loading ? "Processing Document..." : "Upload & Analyze"}
                </button>
              )}
            </div>
          </div>
        </form>

        {loading && (
          <div className="mt-8 flex flex-col items-center gap-4 text-center">
            <div className="h-8 w-8 animate-spin rounded-full border-2 border-primary-500 border-t-transparent" />
            <div>
              <p className="text-sm font-semibold text-white">Parsing PDF & Generating Chunks</p>
              <p className="text-xs text-slate-400 mt-1 max-w-sm">
                We are extracting selectable text page by page and executing Recursive Character Text Chunking.
              </p>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export default Upload;
