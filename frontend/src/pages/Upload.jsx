function Upload() {
  return (
    <div className="page-container">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-white">Upload</h1>
        <p className="mt-2 text-slate-400">
          Upload research papers and documents to your library.
        </p>
      </div>

      <div className="card mx-auto max-w-2xl">
        <div className="flex flex-col items-center justify-center rounded-lg border-2 border-dashed border-slate-700 bg-slate-900/40 px-6 py-16 text-center">
          <span className="mb-4 text-4xl">📄</span>
          <h2 className="mb-2 text-lg font-semibold text-white">
            Drag & drop your files here
          </h2>
          <p className="mb-6 text-sm text-slate-400">
            PDF upload functionality will be available in a future phase.
          </p>
          <button
            type="button"
            disabled
            className="btn-primary cursor-not-allowed opacity-50"
          >
            Choose File
          </button>
        </div>
      </div>
    </div>
  );
}

export default Upload;
