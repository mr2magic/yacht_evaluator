import { useEffect, useState } from "react";
import ChecklistView from "../checklist/ChecklistView";
import EvaluationView from "../evaluation/EvaluationView";
import { api, type Yacht, type YachtIn } from "../api";

const EMPTY: YachtIn = {
  name: "",
  make: null,
  model: null,
  year: null,
  asking_price: null,
  location: null,
  notes: null,
};

export default function YachtsPage() {
  const [yachts, setYachts] = useState<Yacht[]>([]);
  const [selected, setSelected] = useState<Yacht | null>(null);
  const [editing, setEditing] = useState(false);
  const [form, setForm] = useState<YachtIn>(EMPTY);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.yachts.list().then(setYachts).catch(console.error);
  }, []);

  function openNew() {
    setForm(EMPTY);
    setSelected(null);
    setEditing(true);
    setError(null);
  }

  function openEdit(y: Yacht) {
    setForm({
      name: y.name,
      make: y.make,
      model: y.model,
      year: y.year,
      asking_price: y.asking_price,
      location: y.location,
      notes: y.notes,
    });
    setSelected(y);
    setEditing(true);
    setError(null);
  }

  async function save() {
    setError(null);
    try {
      if (selected) {
        const updated = await api.yachts.update(selected.id, form);
        setYachts((prev) => prev.map((y) => (y.id === updated.id ? updated : y)));
        setSelected(updated);
      } else {
        const created = await api.yachts.create(form);
        setYachts((prev) => [created, ...prev]);
        setSelected(created);
      }
      setEditing(false);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Save failed");
    }
  }

  async function remove(yacht: Yacht) {
    if (!confirm(`Delete "${yacht.name}"?`)) return;
    await api.yachts.delete(yacht.id);
    setYachts((prev) => prev.filter((y) => y.id !== yacht.id));
    if (selected?.id === yacht.id) {
      setSelected(null);
      setEditing(false);
    }
  }

  const col = {
    padding: "0.6rem 0.8rem",
    borderRadius: 4,
    border: "1px solid #ccc",
    fontSize: 13,
    width: "100%",
  };

  return (
    <div style={{ display: "flex", height: "100%", overflow: "hidden" }}>
      {/* Sidebar list */}
      <div
        style={{
          width: 260,
          borderRight: "1px solid #dde",
          background: "#fff",
          display: "flex",
          flexDirection: "column",
          flexShrink: 0,
        }}
      >
        <div
          style={{
            padding: "1rem",
            borderBottom: "1px solid #eee",
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
          }}
        >
          <strong style={{ fontSize: 14 }}>Candidate Yachts</strong>
          <button onClick={openNew} style={{ ...btnStyle, background: "#1a2940", color: "#fff" }}>
            + Add
          </button>
        </div>
        <div style={{ flex: 1, overflowY: "auto" }}>
          {yachts.length === 0 && (
            <div style={{ padding: "1rem", color: "#888", fontSize: 13 }}>No yachts yet.</div>
          )}
          {yachts.map((y) => (
            <div
              key={y.id}
              onClick={() => {
                setSelected(y);
                setEditing(false);
              }}
              style={{
                padding: "0.7rem 1rem",
                cursor: "pointer",
                borderBottom: "1px solid #f0f0f0",
                background: selected?.id === y.id ? "#eaf2fb" : "transparent",
              }}
            >
              <div style={{ fontWeight: 600, fontSize: 13 }}>{y.name}</div>
              <div style={{ fontSize: 12, color: "#888" }}>
                {[y.make, y.model, y.year].filter(Boolean).join(" · ")}
                {y.asking_price ? ` · $${y.asking_price.toLocaleString()}` : ""}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Detail / Edit panel */}
      <div style={{ flex: 1, padding: "1.5rem", overflowY: "auto" }}>
        {!selected && !editing && (
          <div style={{ color: "#888", marginTop: "3rem", textAlign: "center", fontSize: 14 }}>
            Select a yacht or click + Add to get started.
          </div>
        )}

        {editing && (
          <div style={{ maxWidth: 520 }}>
            <h2 style={{ marginTop: 0 }}>{selected ? "Edit Yacht" : "New Yacht"}</h2>
            {error && (
              <div style={{ color: "#c0392b", marginBottom: "1rem", fontSize: 13 }}>{error}</div>
            )}
            <div style={{ display: "flex", flexDirection: "column", gap: "0.8rem" }}>
              <label style={labelStyle}>
                Name *
                <input
                  value={form.name}
                  onChange={(e) => setForm({ ...form, name: e.target.value })}
                  style={col}
                />
              </label>
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "0.8rem" }}>
                <label style={labelStyle}>
                  Make
                  <input
                    value={form.make ?? ""}
                    onChange={(e) => setForm({ ...form, make: e.target.value || null })}
                    style={col}
                  />
                </label>
                <label style={labelStyle}>
                  Model
                  <input
                    value={form.model ?? ""}
                    onChange={(e) => setForm({ ...form, model: e.target.value || null })}
                    style={col}
                  />
                </label>
                <label style={labelStyle}>
                  Year
                  <input
                    type="number"
                    value={form.year ?? ""}
                    onChange={(e) =>
                      setForm({ ...form, year: e.target.value ? Number(e.target.value) : null })
                    }
                    style={col}
                  />
                </label>
                <label style={labelStyle}>
                  Asking Price ($)
                  <input
                    type="number"
                    value={form.asking_price ?? ""}
                    onChange={(e) =>
                      setForm({
                        ...form,
                        asking_price: e.target.value ? Number(e.target.value) : null,
                      })
                    }
                    style={col}
                  />
                </label>
              </div>
              <label style={labelStyle}>
                Location
                <input
                  value={form.location ?? ""}
                  onChange={(e) => setForm({ ...form, location: e.target.value || null })}
                  style={col}
                />
              </label>
              <label style={labelStyle}>
                Notes
                <textarea
                  value={form.notes ?? ""}
                  onChange={(e) => setForm({ ...form, notes: e.target.value || null })}
                  rows={3}
                  style={{ ...col, resize: "vertical", fontFamily: "inherit" }}
                />
              </label>
            </div>
            <div style={{ marginTop: "1.2rem", display: "flex", gap: "0.5rem" }}>
              <button
                onClick={save}
                disabled={!form.name.trim()}
                style={{
                  ...btnStyle,
                  background: "#1a2940",
                  color: "#fff",
                  opacity: form.name.trim() ? 1 : 0.5,
                }}
              >
                Save
              </button>
              <button onClick={() => setEditing(false)} style={btnStyle}>
                Cancel
              </button>
            </div>
          </div>
        )}

        {selected && !editing && (
          <YachtDetail
            yacht={selected}
            onEdit={() => openEdit(selected)}
            onDelete={() => remove(selected)}
          />
        )}
      </div>
    </div>
  );
}

function YachtDetail({
  yacht,
  onEdit,
  onDelete,
}: {
  yacht: Yacht;
  onEdit: () => void;
  onDelete: () => void;
}) {
  const [tab, setTab] = useState<"details" | "checklist" | "evaluate">("details");

  return (
    <div style={{ maxWidth: 720 }}>
      {/* Header */}
      <div
        style={{
          display: "flex",
          alignItems: "flex-start",
          justifyContent: "space-between",
          marginBottom: "1rem",
        }}
      >
        <div>
          <h2 style={{ margin: "0 0 0.3rem" }}>{yacht.name}</h2>
          <div style={{ color: "#666", fontSize: 13 }}>
            {[yacht.make, yacht.model, yacht.year].filter(Boolean).join(" · ")}
            {yacht.location ? ` · ${yacht.location}` : ""}
          </div>
        </div>
        <div style={{ display: "flex", gap: "0.5rem" }}>
          <button onClick={onEdit} style={btnStyle}>
            Edit
          </button>
          <button
            onClick={onDelete}
            style={{ ...btnStyle, color: "#c0392b", borderColor: "#e8c4c0" }}
          >
            Delete
          </button>
        </div>
      </div>

      {/* Tabs */}
      <div
        style={{ display: "flex", gap: 0, borderBottom: "1px solid #dde", marginBottom: "1.5rem" }}
      >
        {(["details", "checklist", "evaluate"] as const).map((t) => (
          <button
            key={t}
            onClick={() => setTab(t)}
            style={{
              padding: "0.5rem 1.2rem",
              border: "none",
              borderBottom: tab === t ? "2px solid #1a2940" : "2px solid transparent",
              background: "transparent",
              cursor: "pointer",
              fontSize: 13,
              fontWeight: tab === t ? 600 : 400,
              color: tab === t ? "#1a2940" : "#888",
              textTransform: "capitalize",
            }}
          >
            {t}
          </button>
        ))}
      </div>

      {tab === "details" && (
        <div>
          {yacht.asking_price && (
            <div style={{ marginBottom: "1rem", fontSize: 20, fontWeight: 700, color: "#1a2940" }}>
              ${yacht.asking_price.toLocaleString()}
            </div>
          )}
          {yacht.notes && (
            <div
              style={{
                background: "#fff",
                padding: "1rem",
                borderRadius: 6,
                border: "1px solid #e0e4ea",
                fontSize: 13,
                lineHeight: 1.6,
                marginBottom: "1rem",
              }}
            >
              {yacht.notes}
            </div>
          )}
          <div style={{ fontSize: 12, color: "#aaa" }}>
            Added {new Date(yacht.created_at).toLocaleDateString()}
          </div>
        </div>
      )}

      {tab === "checklist" && <ChecklistView yachtId={yacht.id} />}
      {tab === "evaluate" && <EvaluationView yachtId={yacht.id} />}
    </div>
  );
}

const btnStyle: React.CSSProperties = {
  padding: "0.4rem 0.9rem",
  borderRadius: 4,
  border: "1px solid #ccc",
  background: "#fff",
  cursor: "pointer",
  fontSize: 13,
};

const labelStyle: React.CSSProperties = {
  display: "flex",
  flexDirection: "column",
  gap: "0.3rem",
  fontSize: 13,
  color: "#444",
};
