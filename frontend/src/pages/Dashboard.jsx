import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import api from "../services/api";

function Dashboard() {
  const { user } = useAuth();
  const [documents, setDocuments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [actionLoadingId, setActionLoadingId] = useState(null);
  const [editingId, setEditingId] = useState(null);
  const [editName, setEditName] = useState("");
  const [notification, setNotification] = useState({ message: "", type: "" });

  useEffect(() => {
    fetchDocs();
  }, []);

  async function fetchDocs() {
    try {
      setLoading(true);
      const data = await api.getDocuments();
      setDocuments(data);
    } catch (err) {
      setError(err.message || "Failed to load documents.");
    } finally {
      setLoading(false);
    }
  }

  const showNotification = (message, type = "success") => {
    setNotification({ message, type });
    setTimeout(() => {
      setNotification({ message: "", type: "" });
    }, 4000);
  };

  const handleDownload = async (doc) => {
    try {
      setActionLoadingId(doc.id);
      await api.downloadOriginalPDF(doc.id, doc.file_name);
      showNotification("PDF download started successfully.");
    } catch (err) {
      showNotification(err.message || "Failed to download PDF.", "error");
    } finally {
      setActionLoadingId(null);
    }
  };

  const handleReindex = async (docId) => {
    try {
      setActionLoadingId(docId);
      await api.reindexDocument(docId);
      showNotification("Document re-indexing triggered successfully.");
      
      // Update local status to processing
      setDocuments((prev) =>
        prev.map((d) => (d.id === docId ? { ...d, status: "processing" } : d))
      );
      
      // Poll index status or refresh after 2 seconds
      setTimeout(async () => {
        const data = await api.getDocuments();
        setDocuments(data);
      }, 3000);

    } catch (err) {
      showNotification(err.message || "Failed to trigger reindexing.", "error");
    } finally {
      setActionLoadingId(null);
    }
  };

  const handleDelete = async (docId) => {
    if (!window.confirm("Are you sure you want to delete this document and all its indexed vector chunks? This action is permanent.")) {
      return;
    }
    try {
      setActionLoadingId(docId);
      await api.deleteDocument(docId);
      setDocuments((prev) => prev.filter((d) => d.id !== docId));
      showNotification("Document successfully deleted.");
    } catch (err) {
      showNotification(err.message || "Failed to delete document.", "error");
    } finally {
      setActionLoadingId(null);
    }
  };

  const handleStartRename = (doc) => {
    setEditingId(doc.id);
    setEditName(doc.file_name);
  };

  const handleSaveRename = async (docId) => {
    if (!editName.trim()) {
      showNotification("File name cannot be empty.", "error");
      return;
    }
    try {
      setActionLoadingId(docId);
      await api.renameDocument(docId, editName.trim());
      setDocuments((prev) =>
        prev.map((d) => (d.id === docId ? { ...d, file_name: editName.trim() } : d))
      );
      setEditingId(null);
      showNotification("Document renamed successfully.");
    } catch (err) {
      showNotification(err.message || "Failed to rename document.", "error");
    } finally {
      setActionLoadingId(null);
    }
  };

  const totalDocuments = documents.length;
  const totalPages = documents.reduce((acc, doc) => acc + (doc.pages_processed || 0), 0);
  const totalChunks = documents.reduce((acc, doc) => acc + (doc.chunks_created || 0), 0);

  const stats = [
    { label: "Total Documents", value: loading ? "..." : String(totalDocuments), color: "text-primary-400" },
    { label: "Total Pages Processed", value: loading ? "..." : String(totalPages), color: "text-accent-400" },
    { label: "Total Chunks Created", value: loading ? "..." : String(totalChunks), color: "text-emerald-400" },
  ];

  return (
    <div className="page-container">
      {/* Toast Notification */}
      {notification.message && (
        <div className={`fixed bottom-5 right-5 z-50 rounded-lg px-4 py-3 shadow-lg transition-all duration-300 border text-sm ${
          notification.type === "error" 
            ? "bg-red-950/90 border-red-500/50 text-red-200" 
            : "bg-emerald-950/90 border-emerald-500/50 text-emerald-200"
        }`}>
          {notification.message}
        </div>
      )}

      <div className="mb-8 flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold text-white">
            Welcome, {user?.name || "Researcher"}
          </h1>
          <p className="mt-2 text-slate-400">
            Your personal research dashboard
          </p>
        </div>
        <div>
          <Link to="/upload" className="btn-primary inline-flex items-center gap-2">
            <span>&uarr;</span> Upload PDF
          </Link>
        </div>
      </div>

      <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3 mb-8">
        {stats.map((stat) => (
          <div key={stat.label} className="card">
            <p className="text-sm text-slate-400">{stat.label}</p>
            <p className={`mt-2 text-3xl font-bold ${stat.color}`}>{stat.value}</p>
          </div>
        ))}
      </div>

      <div className="card">
        <h2 className="mb-6 text-xl font-bold text-white">Your Document Library</h2>
        
        {loading ? (
          <div className="flex items-center justify-center py-12">
            <div className="h-8 w-8 animate-spin rounded-full border-2 border-primary-500 border-t-transparent" />
          </div>
        ) : error ? (
          <p className="text-sm text-red-400 py-6">{error}</p>
        ) : documents.length === 0 ? (
          <div className="text-center py-12">
            <p className="text-slate-400 mb-4">No documents uploaded yet.</p>
            <Link to="/upload" className="btn-secondary inline-block">
              Upload your first PDF
            </Link>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm text-slate-300">
              <thead className="border-b border-slate-800 text-xs font-semibold uppercase text-slate-400">
                <tr>
                  <th className="py-3 px-4">File Name</th>
                  <th className="py-3 px-4">Upload Date</th>
                  <th className="py-3 px-4">Pages</th>
                  <th className="py-3 px-4">Chunks</th>
                  <th className="py-3 px-4">Status</th>
                  <th className="py-3 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/50">
                {documents.map((doc) => (
                  <tr key={doc.id} className="hover:bg-slate-800/20 transition-colors">
                    <td className="py-4 px-4 font-medium text-white max-w-[250px]">
                      {editingId === doc.id ? (
                        <div className="flex items-center gap-2">
                          <input
                            type="text"
                            value={editName}
                            onChange={(e) => setEditName(e.target.value)}
                            className="bg-slate-950 border border-slate-800 rounded px-2 py-1 text-xs text-white focus:outline-none focus:border-primary-500 w-full"
                          />
                          <button
                            onClick={() => handleSaveRename(doc.id)}
                            className="text-xs bg-primary-600 hover:bg-primary-500 text-white rounded px-2 py-1"
                            disabled={actionLoadingId === doc.id}
                          >
                            Save
                          </button>
                          <button
                            onClick={() => setEditingId(null)}
                            className="text-xs bg-slate-800 hover:bg-slate-700 text-slate-300 rounded px-2 py-1"
                          >
                            Cancel
                          </button>
                        </div>
                      ) : (
                        <div className="flex items-center gap-2 group">
                          <span className="truncate block font-semibold text-slate-200">
                            {doc.file_name}
                          </span>
                          <button
                            onClick={() => handleStartRename(doc)}
                            className="opacity-0 group-hover:opacity-100 text-xs text-slate-400 hover:text-white transition-opacity px-1.5 py-0.5 rounded bg-slate-800/60"
                            title="Rename document"
                          >
                            ✏️
                          </button>
                        </div>
                      )}
                    </td>
                    <td className="py-4 px-4 text-slate-400">
                      {new Date(doc.created_at).toLocaleDateString()}
                    </td>
                    <td className="py-4 px-4">{doc.pages_processed}</td>
                    <td className="py-4 px-4">{doc.chunks_created}</td>
                    <td className="py-4 px-4">
                      <span className={`inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium capitalize
                        ${doc.status === "completed" ? "bg-emerald-500/10 text-emerald-400" : ""}
                        ${doc.status === "processing" ? "bg-amber-500/10 text-amber-400 animate-pulse" : ""}
                        ${doc.status === "pending" ? "bg-blue-500/10 text-blue-400" : ""}
                        ${doc.status === "failed" ? "bg-red-500/10 text-red-400" : ""}
                      `}>
                        {doc.status}
                      </span>
                    </td>
                    <td className="py-4 px-4 text-right">
                      <div className="flex items-center justify-end gap-2 flex-wrap">
                        <Link
                          to={`/documents/${doc.id}`}
                          className="text-xs bg-slate-800/80 hover:bg-slate-700 text-slate-200 rounded px-2.5 py-1.5 font-medium transition"
                        >
                          View Details
                        </Link>
                        <button
                          onClick={() => handleDownload(doc)}
                          className="text-xs bg-slate-800/80 hover:bg-slate-700 text-slate-200 rounded px-2.5 py-1.5 font-medium transition"
                          disabled={actionLoadingId === doc.id}
                          title="Download original PDF file"
                        >
                          📥 Down
                        </button>
                        <button
                          onClick={() => handleReindex(doc.id)}
                          className="text-xs bg-primary-950/40 hover:bg-primary-900/60 text-primary-300 border border-primary-500/30 rounded px-2.5 py-1.5 font-medium transition"
                          disabled={actionLoadingId === doc.id || doc.status === "processing"}
                          title="Re-run text extraction & FAISS indexing"
                        >
                          🔄 Reindex
                        </button>
                        <button
                          onClick={() => handleDelete(doc.id)}
                          className="text-xs bg-red-950/40 hover:bg-red-900/60 text-red-400 border border-red-500/30 rounded px-2.5 py-1.5 font-medium transition"
                          disabled={actionLoadingId === doc.id}
                          title="Delete permanently"
                        >
                          🗑️ Del
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}

export default Dashboard;
