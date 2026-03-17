import { useEffect, useRef, useState } from "react";
import { api, type Collection, type Document } from "../api";

const S = {
  page: { display: "flex", height: "100%", gap: 0 } as React.CSSProperties,
  sidebar: {
    width: 260,
    borderRight: "1px solid #dde3ec",
    display: "flex",
    flexDirection: "column" as const,
    background: "#fff",
  },
  sidebarHeader: {
    padding: "1rem",
    borderBottom: "1px solid #dde3ec",
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
  },
  colItem: (active: boolean): React.CSSProperties => ({
    padding: "0.65rem 1rem",
    cursor: "pointer",
    background: active ? "#eef3fb" : "transparent",
    borderLeft: active ? "3px solid #2d6ee8" : "3px solid transparent",
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
  }),
  main: { flex: 1, padding: "1.5rem", overflowY: "auto" as const },
  btn: (variant: "primary" | "ghost" | "danger" = "primary"): React.CSSProperties => ({
    padding: "0.4rem 0.9rem",
    borderRadius: 4,
    border: "none",
    cursor: "pointer",
    fontSize: 13,
    background:
      variant === "primary" ? "#2d6ee8" : variant === "danger" ? "#e83d2d" : "transparent",
    color: variant === "ghost" ? "#555" : "#fff",
  }),
  input: {
    padding: "0.4rem 0.6rem",
    borderRadius: 4,
    border: "1px solid #ccc",
    fontSize: 13,
    width: "100%",
    boxSizing: "border-box" as const,
  },
  badge: {
    background: "#e8eef8",
    color: "#2d6ee8",
    borderRadius: 10,
    padding: "1px 7px",
    fontSize: 11,
  },
  docRow: {
    display: "flex",
    alignItems: "center",
    justifyContent: "space-between",
    padding: "0.6rem 0.8rem",
    borderRadius: 6,
    background: "#f8f9fb",
    marginBottom: 6,
  },
  tag: (fmt: string): React.CSSProperties => ({
    background: fmtColor(fmt),
    color: "#fff",
    borderRadius: 4,
    padding: "1px 6px",
    fontSize: 11,
    marginRight: 8,
  }),
};

function fmtColor(fmt: string): string {
  const map: Record<string, string> = {
    pdf: "#e04c3a",
    epub: "#9b59b6",
    docx: "#2980b9",
    txt: "#7f8c8d",
    md: "#27ae60",
    html: "#e67e22",
  };
  return map[fmt] ?? "#95a5a6";
}

export default function CollectionsPage() {
  const [collections, setCollections] = useState<Collection[]>([]);
  const [selected, setSelected] = useState<Collection | null>(null);
  const [docs, setDocs] = useState<Document[]>([]);
  const [creating, setCreating] = useState(false);
  const [newName, setNewName] = useState("");
  const [newDesc, setNewDesc] = useState("");
  const [editingId, setEditingId] = useState<number | null>(null);
  const [editName, setEditName] = useState("");
  const [urlInput, setUrlInput] = useState("");
  const [ingesting, setIngesting] = useState(false);
  const [uploadProgress, setUploadProgress] = useState<{
    current: string;
    done: number;
    total: number;
    results: Array<{ name: string; ok: boolean; chunks?: number }>;
  } | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);

  const loadCollections = () => api.collections.list().then(setCollections).catch(console.error);

  const loadDocs = (colId: number) =>
    api.collections.documents(colId).then(setDocs).catch(console.error);

  useEffect(() => {
    loadCollections();
  }, []);

  useEffect(() => {
    if (selected) loadDocs(selected.id);
    else setDocs([]);
  }, [selected]);

  const handleCreate = async () => {
    if (!newName.trim()) return;
    await api.collections.create(newName.trim(), newDesc.trim() || undefined);
    setNewName("");
    setNewDesc("");
    setCreating(false);
    loadCollections();
  };

  const handleDelete = async (col: Collection) => {
    if (!confirm(`Delete "${col.name}" and all its documents?`)) return;
    await api.collections.delete(col.id);
    if (selected?.id === col.id) setSelected(null);
    loadCollections();
  };

  const handleRename = async (id: number) => {
    if (!editName.trim()) return;
    const updated = await api.collections.update(id, editName.trim());
    setCollections((prev) => prev.map((c) => (c.id === id ? updated : c)));
    if (selected?.id === id) setSelected(updated);
    setEditingId(null);
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    if (!selected || !e.target.files?.length) return;
    const files = Array.from(e.target.files);
    setIngesting(true);
    const results: Array<{ name: string; ok: boolean; chunks?: number }> = [];
    try {
      for (let i = 0; i < files.length; i++) {
        const file = files[i];
        setUploadProgress({ current: file.name, done: i, total: files.length, results: [...results] });
        try {
          const res = await api.ingest.file(file, selected.id);
          results.push({ name: file.name, ok: true, chunks: res?.chunk_count });
        } catch {
          results.push({ name: file.name, ok: false });
        }
        setUploadProgress({ current: file.name, done: i + 1, total: files.length, results: [...results] });
      }
      loadDocs(selected.id);
      loadCollections();
    } finally {
      setIngesting(false);
      if (fileRef.current) fileRef.current.value = "";
      // Keep results visible for 4 seconds then clear
      setTimeout(() => setUploadProgress(null), 4000);
    }
  };

  const handleUrlIngest = async () => {
    if (!selected || !urlInput.trim()) return;
    setIngesting(true);
    try {
      await api.ingest.url(urlInput.trim(), selected.id);
      setUrlInput("");
      loadDocs(selected.id);
      loadCollections();
    } finally {
      setIngesting(false);
    }
  };

  const handleRemoveDoc = async (docId: number) => {
    if (!selected) return;
    await api.collections.removeDocument(selected.id, docId);
    loadDocs(selected.id);
    loadCollections();
  };

  return (
    <div style={S.page}>
      {/* Sidebar */}
      <div style={S.sidebar}>
        <div style={S.sidebarHeader}>
          <strong style={{ fontSize: 14 }}>Collections</strong>
          <button style={S.btn("ghost")} onClick={() => setCreating(true)}>
            + New
          </button>
        </div>

        {creating && (
          <div style={{ padding: "0.75rem", borderBottom: "1px solid #dde3ec" }}>
            <input
              style={S.input}
              placeholder="Collection name"
              value={newName}
              onChange={(e) => setNewName(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleCreate()}
              autoFocus
            />
            <input
              style={{ ...S.input, marginTop: 6 }}
              placeholder="Description (optional)"
              value={newDesc}
              onChange={(e) => setNewDesc(e.target.value)}
            />
            <div style={{ display: "flex", gap: 6, marginTop: 8 }}>
              <button style={S.btn()} onClick={handleCreate}>
                Create
              </button>
              <button style={S.btn("ghost")} onClick={() => setCreating(false)}>
                Cancel
              </button>
            </div>
          </div>
        )}

        <div style={{ overflowY: "auto", flex: 1 }}>
          {collections.map((col) => (
            <div
              key={col.id}
              style={S.colItem(selected?.id === col.id)}
              onClick={() => setSelected(col)}
            >
              {editingId === col.id ? (
                <input
                  style={{ ...S.input, flex: 1 }}
                  value={editName}
                  onChange={(e) => setEditName(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter") handleRename(col.id);
                    if (e.key === "Escape") setEditingId(null);
                  }}
                  onClick={(e) => e.stopPropagation()}
                  autoFocus
                />
              ) : (
                <>
                  <span
                    style={{
                      fontSize: 13,
                      flex: 1,
                      overflow: "hidden",
                      textOverflow: "ellipsis",
                      whiteSpace: "nowrap",
                    }}
                  >
                    {col.name}
                  </span>
                  <span style={S.badge}>{col.document_count}</span>
                  <button
                    style={{ ...S.btn("ghost"), padding: "2px 6px", marginLeft: 4, fontSize: 11 }}
                    onClick={(e) => {
                      e.stopPropagation();
                      setEditingId(col.id);
                      setEditName(col.name);
                    }}
                    title="Rename"
                  >
                    ✎
                  </button>
                  <button
                    style={{ ...S.btn("ghost"), padding: "2px 6px", fontSize: 11 }}
                    onClick={(e) => {
                      e.stopPropagation();
                      handleDelete(col);
                    }}
                    title="Delete"
                  >
                    ✕
                  </button>
                </>
              )}
            </div>
          ))}
          {collections.length === 0 && !creating && (
            <p style={{ padding: "1rem", color: "#999", fontSize: 13 }}>No collections yet.</p>
          )}
        </div>
      </div>

      {/* Main */}
      <div style={S.main}>
        {!selected ? (
          <div style={{ color: "#999", marginTop: "3rem", textAlign: "center" }}>
            <p>Select a collection to view its documents.</p>
          </div>
        ) : (
          <>
            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "flex-start",
                marginBottom: "1.5rem",
              }}
            >
              <div>
                <h2 style={{ margin: 0 }}>{selected.name}</h2>
                {selected.description && (
                  <p style={{ margin: "4px 0 0", color: "#666", fontSize: 13 }}>
                    {selected.description}
                  </p>
                )}
              </div>
              <div style={{ display: "flex", gap: 8 }}>
                <input
                  ref={fileRef}
                  type="file"
                  multiple
                  style={{ display: "none" }}
                  accept=".pdf,.epub,.docx,.txt,.md"
                  onChange={handleFileUpload}
                />
                <button
                  style={S.btn()}
                  onClick={() => fileRef.current?.click()}
                  disabled={ingesting}
                >
                  {ingesting ? "Uploading…" : "Upload Files"}
                </button>
              </div>
            </div>

            {/* Upload progress panel */}
            {uploadProgress && (
              <div style={{
                marginBottom: "1.5rem",
                background: "#f8fafc",
                border: "1px solid #e0e6f0",
                borderRadius: 8,
                padding: "0.9rem 1rem",
              }}>
                <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 6, fontSize: 12, color: "#555" }}>
                  <span>
                    {ingesting
                      ? `Uploading: ${uploadProgress.current}`
                      : `Done — ${uploadProgress.results.filter(r => r.ok).length} of ${uploadProgress.total} succeeded`}
                  </span>
                  <span style={{ color: "#888" }}>{uploadProgress.done} / {uploadProgress.total}</span>
                </div>
                <div style={{ height: 6, background: "#e0e6f0", borderRadius: 3, marginBottom: 10 }}>
                  <div style={{
                    height: "100%",
                    width: `${(uploadProgress.done / uploadProgress.total) * 100}%`,
                    background: ingesting ? "#2d6ee8" : uploadProgress.results.every(r => r.ok) ? "#27ae60" : "#e67e22",
                    borderRadius: 3,
                    transition: "width 0.2s",
                  }} />
                </div>
                {uploadProgress.results.map((r, i) => (
                  <div key={i} style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 12, marginBottom: 3 }}>
                    <span style={{ color: r.ok ? "#27ae60" : "#c0392b", fontWeight: 700 }}>
                      {r.ok ? "✓" : "✗"}
                    </span>
                    <span style={{ color: "#444", flex: 1, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                      {r.name}
                    </span>
                    {r.ok && r.chunks !== undefined && (
                      <span style={{ color: "#888", flexShrink: 0 }}>{r.chunks} chunk{r.chunks !== 1 ? "s" : ""}</span>
                    )}
                    {!r.ok && <span style={{ color: "#c0392b", flexShrink: 0 }}>failed</span>}
                  </div>
                ))}
                {ingesting && (
                  <div style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 12, color: "#2d6ee8" }}>
                    <span>⋯</span>
                    <span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                      {uploadProgress.current}
                    </span>
                  </div>
                )}
              </div>
            )}

            {/* URL ingestion */}
            <div style={{ display: "flex", gap: 8, marginBottom: "1.5rem" }}>
              <input
                style={{ ...S.input, flex: 1 }}
                placeholder="Paste a URL to ingest (https://…)"
                value={urlInput}
                onChange={(e) => setUrlInput(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && handleUrlIngest()}
              />
              <button
                style={S.btn()}
                onClick={handleUrlIngest}
                disabled={ingesting || !urlInput.trim()}
              >
                Add URL
              </button>
            </div>

            {/* Document list */}
            {docs.length === 0 ? (
              <p style={{ color: "#999", fontSize: 13 }}>
                No documents yet. Upload a file or add a URL above.
              </p>
            ) : (
              docs.map((doc) => (
                <div key={doc.id} style={S.docRow}>
                  <div style={{ display: "flex", alignItems: "center", flex: 1, minWidth: 0 }}>
                    <span style={S.tag(doc.format)}>{doc.format.toUpperCase()}</span>
                    <span
                      style={{
                        fontSize: 13,
                        overflow: "hidden",
                        textOverflow: "ellipsis",
                        whiteSpace: "nowrap",
                      }}
                    >
                      {doc.title}
                    </span>
                  </div>
                  <div style={{ display: "flex", alignItems: "center", gap: 12, flexShrink: 0 }}>
                    <span style={{ fontSize: 11, color: "#999" }}>{doc.chunk_count} chunks</span>
                    <span style={{ fontSize: 11, color: "#999" }}>
                      {new Date(doc.ingested_at).toLocaleDateString()}
                    </span>
                    <button
                      style={{ ...S.btn("ghost"), padding: "2px 6px", fontSize: 11 }}
                      onClick={() => handleRemoveDoc(doc.id)}
                      title="Remove document"
                    >
                      ✕
                    </button>
                  </div>
                </div>
              ))
            )}
          </>
        )}
      </div>
    </div>
  );
}
