import { useEffect, useState } from "react";
import { useAuth } from "../context/AuthContext";
import api from "../services/api";

function Profile() {
  const { user } = useAuth();
  const [metrics, setMetrics] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    async function loadMetrics() {
      try {
        const stats = await api.getAnalyticsDashboard();
        setMetrics(stats);
      } catch (err) {
        setError(err.message || "Failed to load user profile statistics.");
      } finally {
        setLoading(false);
      }
    }
    loadMetrics();
  }, []);

  if (loading) {
    return (
      <div className="flex min-h-[60vh] items-center justify-center">
        <div className="flex flex-col items-center gap-3">
          <div className="h-10 w-10 animate-spin rounded-full border-2 border-primary-500 border-t-transparent" />
          <p className="text-sm text-slate-400">Loading user profile...</p>
        </div>
      </div>
    );
  }

  const accountCreated = user?.created_at
    ? new Date(user.created_at).toLocaleDateString(undefined, {
        year: "numeric",
        month: "long",
        day: "numeric",
      })
    : "Not available";

  return (
    <div className="mx-auto max-w-4xl px-4 py-8 sm:px-6 lg:px-8">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-white">My Profile</h1>
        <p className="mt-2 text-slate-400">
          Manage your account info and monitor your lifetime research usage statistics.
        </p>
      </div>

      <div className="grid gap-6 md:grid-cols-3">
        {/* User Card */}
        <div className="card md:col-span-1 flex flex-col items-center text-center p-6 bg-slate-900/50 border-slate-800">
          <div className="flex h-20 w-20 items-center justify-center rounded-full bg-gradient-to-br from-primary-500 to-accent-500 text-3xl font-bold text-white mb-4 shadow-lg shadow-primary-500/20">
            {user?.name ? user.name[0].toUpperCase() : "U"}
          </div>
          <h2 className="text-xl font-bold text-white mb-1">{user?.name}</h2>
          <span className="inline-flex rounded-full bg-primary-500/10 px-3 py-1 text-xs font-semibold capitalize text-primary-300 mb-6">
            {user?.role || "Student"}
          </span>

          <div className="w-full text-left space-y-4 text-sm border-t border-slate-800/80 pt-4">
            <div>
              <span className="text-slate-500 block text-xs uppercase tracking-wider font-semibold">Email Address</span>
              <span className="text-slate-200 font-medium break-all">{user?.email}</span>
            </div>
            <div>
              <span className="text-slate-500 block text-xs uppercase tracking-wider font-semibold">Account Created</span>
              <span className="text-slate-200 font-medium">{accountCreated}</span>
            </div>
          </div>
        </div>

        {/* Stats Column */}
        <div className="md:col-span-2 space-y-6">
          {error && (
            <div className="rounded-lg border border-red-500/30 bg-red-500/10 p-4 text-sm text-red-400">
              {error}
            </div>
          )}

          <div className="card bg-slate-900/30 border-slate-800">
            <h3 className="text-base font-bold text-white mb-6 flex items-center gap-2">
              📊 Research Usage & Activities
            </h3>
            
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="p-4 rounded-xl bg-slate-950 border border-slate-800/50 flex flex-col justify-between">
                <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider">Documents Uploaded</span>
                <span className="text-3xl font-bold text-primary-400 mt-2">{metrics?.documents || 0}</span>
              </div>

              <div className="p-4 rounded-xl bg-slate-950 border border-slate-800/50 flex flex-col justify-between">
                <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider">Questions Asked</span>
                <span className="text-3xl font-bold text-accent-400 mt-2">{metrics?.questions || 0}</span>
              </div>

              <div className="p-4 rounded-xl bg-slate-950 border border-slate-800/50 flex flex-col justify-between">
                <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider">Reports Generated</span>
                <span className="text-3xl font-bold text-emerald-400 mt-2">{metrics?.reports || 0}</span>
              </div>

              <div className="p-4 rounded-xl bg-slate-950 border border-slate-800/50 flex flex-col justify-between">
                <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider">PPT Slide decks</span>
                <span className="text-3xl font-bold text-purple-400 mt-2">{metrics?.ppts || 0}</span>
              </div>
            </div>

            <div className="mt-6 border-t border-slate-800/60 pt-4 flex flex-col sm:flex-row justify-between text-xs text-slate-500 gap-2">
              <span>Total Chunk Indexes: <strong className="text-slate-300">{metrics?.chunks || 0}</strong></span>
              <span>Total Agent Operations: <strong className="text-slate-300">{metrics?.agent_runs || 0}</strong></span>
            </div>
          </div>

          <div className="card bg-gradient-to-br from-primary-600/5 to-accent-600/5 border-primary-500/10">
            <h4 className="text-sm font-bold text-white mb-2">🎓 Account & Workspace Status</h4>
            <p className="text-xs text-slate-400 leading-relaxed">
              Your profile is verified. Your documents and FAISS semantic indices are private to your workspace. 
              No SaaS billing or external sharing options are configured, ensuring 100% secure operations.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}

export default Profile;
