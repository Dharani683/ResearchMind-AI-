import { Link } from "react-router-dom";

function Home() {
  return (
    <div className="page-container">
      <section className="py-16 text-center">
        <div className="mx-auto max-w-3xl">
          <span className="mb-4 inline-block rounded-full border border-primary-500/30 bg-primary-500/10 px-4 py-1.5 text-sm font-medium text-primary-300">
            AI-Powered Research Assistant
          </span>
          <h1 className="mb-6 text-4xl font-bold tracking-tight text-white sm:text-5xl lg:text-6xl">
            Research smarter with{" "}
            <span className="bg-gradient-to-r from-primary-400 to-accent-400 bg-clip-text text-transparent">
              ResearchMind AI
            </span>
          </h1>
          <p className="mb-10 text-lg text-slate-400 sm:text-xl">
            Upload papers, explore insights, and chat with your research library.
            Your intelligent companion for academic discovery.
          </p>
          <div className="flex flex-col items-center justify-center gap-4 sm:flex-row">
            <Link to="/upload" className="btn-primary">
              Upload Research
            </Link>
            <Link to="/chat" className="btn-secondary">
              Start Chatting
            </Link>
          </div>
        </div>
      </section>

      <section className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
        {[
          {
            title: "Smart Analysis",
            description:
              "Extract key findings and summaries from research papers automatically.",
            icon: "📊",
          },
          {
            title: "Interactive Chat",
            description:
              "Ask questions about your documents and get contextual AI responses.",
            icon: "💬",
          },
          {
            title: "Research Dashboard",
            description:
              "Organize and track all your research materials in one place.",
            icon: "📚",
          },
        ].map((feature) => (
          <div key={feature.title} className="card group hover:border-primary-500/40 transition">
            <span className="mb-4 block text-3xl">{feature.icon}</span>
            <h3 className="mb-2 text-lg font-semibold text-white">{feature.title}</h3>
            <p className="text-sm text-slate-400">{feature.description}</p>
          </div>
        ))}
      </section>
    </div>
  );
}

export default Home;
