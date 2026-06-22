function Dashboard() {
  return (
    <div className="page-container">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-white">Dashboard</h1>
        <p className="mt-2 text-slate-400">
          Overview of your research library and recent activity.
        </p>
      </div>

      <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
        {[
          { label: "Total Documents", value: "0", color: "text-primary-400" },
          { label: "Chat Sessions", value: "0", color: "text-accent-400" },
          { label: "Recent Uploads", value: "0", color: "text-emerald-400" },
        ].map((stat) => (
          <div key={stat.label} className="card">
            <p className="text-sm text-slate-400">{stat.label}</p>
            <p className={`mt-2 text-3xl font-bold ${stat.color}`}>{stat.value}</p>
          </div>
        ))}
      </div>

      <div className="card mt-8">
        <h2 className="mb-4 text-lg font-semibold text-white">Recent Activity</h2>
        <p className="text-sm text-slate-500">
          No activity yet. Upload your first research paper to get started.
        </p>
      </div>
    </div>
  );
}

export default Dashboard;
