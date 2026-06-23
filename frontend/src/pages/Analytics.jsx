import { useEffect, useState } from "react";
import api from "../services/api";

function Analytics() {
  const [metrics, setMetrics] = useState(null);
  const [timeline, setTimeline] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    async function loadAnalytics() {
      try {
        const stats = await api.getAnalyticsDashboard();
        setMetrics(stats);
        
        const logs = await api.getActivityTimeline();
        setTimeline(logs);
      } catch (err) {
        setError(err.message || "Failed to load system analytics.");
      } finally {
        setLoading(false);
      }
    }
    loadAnalytics();
  }, []);

  if (loading) {
    return (
      <div className="flex min-h-[60vh] items-center justify-center">
        <div className="flex flex-col items-center gap-3">
          <div className="h-10 w-10 animate-spin rounded-full border-2 border-primary-500 border-t-transparent" />
          <p className="text-sm text-slate-400">Loading system metrics...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="page-container max-w-5xl mx-auto">
        <div className="rounded-lg border border-red-500/30 bg-red-500/10 p-6 text-center text-sm text-red-400">
          {error}
        </div>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      {/* Header */}
      <div className="mb-6">
        <h1 className="text-3xl font-bold text-white">System Analytics & Monitoring</h1>
        <p className="mt-2 text-slate-400">
          Monitor your research operations, token usage estimates, and document indexing metrics in real-time.
        </p>
      </div>

      {/* Cards Grid */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4 mb-8">
        <div className="card">
          <span className="text-xs font-semibold text-slate-500 uppercase block mb-1">Total Users</span>
          <p className="text-3xl font-bold text-white">{metrics?.users || 1}</p>
        </div>
        <div className="card">
          <span className="text-xs font-semibold text-slate-500 uppercase block mb-1">Documents Indexed</span>
          <p className="text-3xl font-bold text-primary-400">{metrics?.documents || 0}</p>
        </div>
        <div className="card">
          <span className="text-xs font-semibold text-slate-500 uppercase block mb-1">RAG Questions Asked</span>
          <p className="text-3xl font-bold text-accent-400">{metrics?.questions || 0}</p>
        </div>
        <div className="card">
          <span className="text-xs font-semibold text-slate-500 uppercase block mb-1">Reports & Slide decks</span>
          <p className="text-3xl font-bold text-emerald-400">{metrics?.outputs || 0}</p>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        {/* Left Column: Metrics and activity distribution */}
        <div className="lg:col-span-1 space-y-6">
          <div className="card">
            <h3 className="text-sm font-bold text-white uppercase tracking-wider mb-4">Operations Metrics</h3>
            <div className="space-y-3 text-sm">
              <div className="flex justify-between border-b border-slate-800 pb-2">
                <span className="text-slate-400">Total Document Chunks</span>
                <span className="text-slate-200 font-bold">{metrics?.chunks || 0}</span>
              </div>
              <div className="flex justify-between border-b border-slate-800 pb-2">
                <span className="text-slate-400">Agent Runs Executed</span>
                <span className="text-slate-200 font-bold">{metrics?.agent_runs || 0}</span>
              </div>
              <div className="flex justify-between border-b border-slate-800 pb-2">
                <span className="text-slate-400">PDF Reports Generated</span>
                <span className="text-slate-200 font-bold">{metrics?.reports || 0}</span>
              </div>
              <div className="flex justify-between pb-1">
                <span className="text-slate-400">PPT slide decks created</span>
                <span className="text-slate-200 font-bold">{metrics?.ppts || 0}</span>
              </div>
            </div>
          </div>

          <div className="card bg-gradient-to-br from-primary-600/10 to-accent-600/10 border-primary-500/20">
            <h3 className="text-sm font-bold text-white mb-2">💡 Research Insights</h3>
            <p className="text-xs text-slate-300 leading-relaxed">
              Every document upload generates semantic embeddings mapped in a local FAISS index. Multi-agent runs coordinate LangGraph workflows.
            </p>
          </div>
        </div>

        {/* Right Column: Recent Activity Logs Timeline */}
        <div className="lg:col-span-2">
          <div className="card h-full flex flex-col">
            <h3 className="text-sm font-bold text-white uppercase tracking-wider mb-4">User Activity Timeline</h3>
            
            {timeline.length === 0 ? (
              <p className="text-sm text-slate-500 py-6 text-center">No recent activities logged.</p>
            ) : (
              <div className="flex-1 overflow-y-auto max-h-[450px] space-y-4 pr-1 scrollbar-thin">
                {timeline.map((log) => (
                  <div key={log.id} className="flex gap-3 text-xs border-b border-slate-800/60 pb-3">
                    <span className="text-base select-none">
                      {log.activity_type === "upload" ? "📤" : 
                       log.activity_type === "ask" ? "💬" :
                       log.activity_type === "delete" ? "🗑" :
                       log.activity_type === "reindex" ? "🔄" : "⚙"}
                    </span>
                    <div className="flex-1">
                      <p className="font-semibold text-slate-200">
                        {log.activity_type === "upload" ? `Uploaded PDF: ${log.metadata?.file_name || "New Document"}` : 
                         log.activity_type === "ask" ? `Asked Question: "${log.metadata?.question || "RAG Prompt"}"` :
                         log.activity_type === "delete" ? `Deleted Document Reference` :
                         log.activity_type === "reindex" ? `Re-indexed Vector Database` : `Activity: ${log.activity_type}`}
                      </p>
                      <span className="text-[10px] text-slate-500">
                        {new Date(log.created_at).toLocaleString()}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

export default Analytics;
