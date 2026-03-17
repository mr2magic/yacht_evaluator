import { useEffect, useState } from "react";
import { api, type Criterion, type Profile, type ProfileIn } from "../api";

const EMPTY_PROFILE: ProfileIn = { name: "", description: null, criteria: [] };
const EMPTY_CRITERION: Criterion = { name: "", description: null, weight: 1.0 };

export default function ProfilesPage() {
  const [profiles, setProfiles] = useState<Profile[]>([]);
  const [selected, setSelected] = useState<Profile | null>(null);
  const [editing, setEditing] = useState(false);
  const [form, setForm] = useState<ProfileIn>(EMPTY_PROFILE);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.profiles.list().then(setProfiles).catch(console.error);
  }, []);

  function openNew() {
    setForm(EMPTY_PROFILE);
    setSelected(null);
    setEditing(true);
    setError(null);
  }

  function openEdit(p: Profile) {
    setForm({
      name: p.name,
      description: p.description,
      criteria: p.criteria.map((c) => ({ ...c })),
    });
    setSelected(p);
    setEditing(true);
    setError(null);
  }

  async function save() {
    setError(null);
    try {
      if (selected) {
        const updated = await api.profiles.update(selected.id, form);
        setProfiles((prev) => prev.map((p) => (p.id === updated.id ? updated : p)));
        setSelected(updated);
      } else {
        const created = await api.profiles.create(form);
        setProfiles((prev) => [created, ...prev]);
        setSelected(created);
      }
      setEditing(false);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Save failed");
    }
  }

  async function remove(profile: Profile) {
    if (!confirm(`Delete "${profile.name}"?`)) return;
    await api.profiles.delete(profile.id);
    setProfiles((prev) => prev.filter((p) => p.id !== profile.id));
    if (selected?.id === profile.id) {
      setSelected(null);
      setEditing(false);
    }
  }

  function addCriterion() {
    setForm((f) => ({ ...f, criteria: [...f.criteria, { ...EMPTY_CRITERION }] }));
  }

  function updateCriterion(i: number, patch: Partial<Criterion>) {
    setForm((f) => ({
      ...f,
      criteria: f.criteria.map((c, idx) => (idx === i ? { ...c, ...patch } : c)),
    }));
  }

  function removeCriterion(i: number) {
    setForm((f) => ({ ...f, criteria: f.criteria.filter((_, idx) => idx !== i) }));
  }

  const inp: React.CSSProperties = {
    padding: "0.5rem 0.7rem",
    borderRadius: 4,
    border: "1px solid #ccc",
    fontSize: 13,
    width: "100%",
  };

  return (
    <div style={{ display: "flex", height: "100%", overflow: "hidden" }}>
      {/* Sidebar */}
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
          <strong style={{ fontSize: 14 }}>Use-Case Profiles</strong>
          <button onClick={openNew} style={{ ...btn, background: "#1a2940", color: "#fff" }}>
            + Add
          </button>
        </div>
        <div style={{ flex: 1, overflowY: "auto" }}>
          {profiles.length === 0 && (
            <div style={{ padding: "1rem", color: "#888", fontSize: 13 }}>No profiles yet.</div>
          )}
          {profiles.map((p) => (
            <div
              key={p.id}
              onClick={() => {
                setSelected(p);
                setEditing(false);
              }}
              style={{
                padding: "0.7rem 1rem",
                cursor: "pointer",
                borderBottom: "1px solid #f0f0f0",
                background: selected?.id === p.id ? "#eaf2fb" : "transparent",
              }}
            >
              <div style={{ fontWeight: 600, fontSize: 13 }}>{p.name}</div>
              <div style={{ fontSize: 12, color: "#888" }}>{p.criteria.length} criteria</div>
            </div>
          ))}
        </div>
      </div>

      {/* Detail / Edit panel */}
      <div style={{ flex: 1, padding: "1.5rem", overflowY: "auto" }}>
        {!selected && !editing && (
          <div style={{ color: "#888", marginTop: "3rem", textAlign: "center", fontSize: 14 }}>
            Select a profile or click + Add to create one.
          </div>
        )}

        {editing && (
          <div style={{ maxWidth: 580 }}>
            <h2 style={{ marginTop: 0 }}>{selected ? "Edit Profile" : "New Profile"}</h2>
            {error && (
              <div style={{ color: "#c0392b", marginBottom: "1rem", fontSize: 13 }}>{error}</div>
            )}

            <div
              style={{
                display: "flex",
                flexDirection: "column",
                gap: "0.8rem",
                marginBottom: "1.5rem",
              }}
            >
              <label style={lbl}>
                Name *
                <input
                  value={form.name}
                  onChange={(e) => setForm({ ...form, name: e.target.value })}
                  style={inp}
                />
              </label>
              <label style={lbl}>
                Description
                <textarea
                  value={form.description ?? ""}
                  onChange={(e) => setForm({ ...form, description: e.target.value || null })}
                  rows={2}
                  style={{ ...inp, resize: "vertical", fontFamily: "inherit" }}
                />
              </label>
            </div>

            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                marginBottom: "0.8rem",
              }}
            >
              <strong style={{ fontSize: 13 }}>Criteria</strong>
              <button onClick={addCriterion} style={btn}>
                + Add criterion
              </button>
            </div>

            {form.criteria.length === 0 && (
              <div style={{ color: "#aaa", fontSize: 13, marginBottom: "1rem" }}>
                No criteria yet — add some to weight the evaluation.
              </div>
            )}

            {form.criteria.map((c, i) => (
              <div
                key={i}
                style={{
                  background: "#f8fafc",
                  border: "1px solid #e0e4ea",
                  borderRadius: 6,
                  padding: "0.8rem",
                  marginBottom: "0.6rem",
                }}
              >
                <div
                  style={{
                    display: "grid",
                    gridTemplateColumns: "1fr 1fr auto",
                    gap: "0.6rem",
                    alignItems: "end",
                  }}
                >
                  <label style={lbl}>
                    Name
                    <input
                      value={c.name}
                      onChange={(e) => updateCriterion(i, { name: e.target.value })}
                      style={inp}
                    />
                  </label>
                  <label style={lbl}>
                    Weight (0–1)
                    <input
                      type="range"
                      min={0}
                      max={1}
                      step={0.05}
                      value={c.weight}
                      onChange={(e) => updateCriterion(i, { weight: Number(e.target.value) })}
                      style={{ width: "100%" }}
                    />
                    <span style={{ fontSize: 11, color: "#666" }}>{c.weight.toFixed(2)}</span>
                  </label>
                  <button
                    onClick={() => removeCriterion(i)}
                    style={{ ...btn, color: "#c0392b", alignSelf: "center" }}
                  >
                    ✕
                  </button>
                </div>
                <label style={{ ...lbl, marginTop: "0.5rem" }}>
                  Description
                  <input
                    value={c.description ?? ""}
                    onChange={(e) => updateCriterion(i, { description: e.target.value || null })}
                    style={inp}
                  />
                </label>
              </div>
            ))}

            <div style={{ marginTop: "1.2rem", display: "flex", gap: "0.5rem" }}>
              <button
                onClick={save}
                disabled={!form.name.trim()}
                style={{
                  ...btn,
                  background: "#1a2940",
                  color: "#fff",
                  opacity: form.name.trim() ? 1 : 0.5,
                }}
              >
                Save
              </button>
              <button onClick={() => setEditing(false)} style={btn}>
                Cancel
              </button>
            </div>
          </div>
        )}

        {selected && !editing && (
          <ProfileDetail
            profile={selected}
            onEdit={() => openEdit(selected)}
            onDelete={() => remove(selected)}
          />
        )}
      </div>
    </div>
  );
}

function ProfileDetail({
  profile,
  onEdit,
  onDelete,
}: {
  profile: Profile;
  onEdit: () => void;
  onDelete: () => void;
}) {
  const totalWeight = profile.criteria.reduce((s, c) => s + c.weight, 0);
  return (
    <div style={{ maxWidth: 580 }}>
      <div
        style={{
          display: "flex",
          alignItems: "flex-start",
          justifyContent: "space-between",
          marginBottom: "1.5rem",
        }}
      >
        <div>
          <h2 style={{ margin: "0 0 0.3rem" }}>{profile.name}</h2>
          {profile.description && (
            <div style={{ color: "#666", fontSize: 13 }}>{profile.description}</div>
          )}
        </div>
        <div style={{ display: "flex", gap: "0.5rem" }}>
          <button onClick={onEdit} style={btn}>
            Edit
          </button>
          <button onClick={onDelete} style={{ ...btn, color: "#c0392b", borderColor: "#e8c4c0" }}>
            Delete
          </button>
        </div>
      </div>

      {profile.criteria.length === 0 && (
        <div style={{ color: "#888", fontSize: 13 }}>No criteria defined.</div>
      )}

      {profile.criteria.map((c, i) => {
        const pct = totalWeight > 0 ? (c.weight / totalWeight) * 100 : 0;
        return (
          <div
            key={i}
            style={{
              marginBottom: "0.8rem",
              background: "#fff",
              border: "1px solid #e0e4ea",
              borderRadius: 6,
              padding: "0.8rem",
            }}
          >
            <div
              style={{ display: "flex", justifyContent: "space-between", marginBottom: "0.3rem" }}
            >
              <strong style={{ fontSize: 13 }}>{c.name}</strong>
              <span style={{ fontSize: 12, color: "#2d6a9f" }}>{pct.toFixed(0)}% of total</span>
            </div>
            <div
              style={{ height: 6, background: "#e8eef4", borderRadius: 3, marginBottom: "0.4rem" }}
            >
              <div
                style={{ height: "100%", width: `${pct}%`, background: "#2d6a9f", borderRadius: 3 }}
              />
            </div>
            {c.description && <div style={{ fontSize: 12, color: "#666" }}>{c.description}</div>}
          </div>
        );
      })}

      <div style={{ fontSize: 12, color: "#aaa", marginTop: "1rem" }}>
        Created {new Date(profile.created_at).toLocaleDateString()}
      </div>
    </div>
  );
}

const btn: React.CSSProperties = {
  padding: "0.4rem 0.9rem",
  borderRadius: 4,
  border: "1px solid #ccc",
  background: "#fff",
  cursor: "pointer",
  fontSize: 13,
};
const lbl: React.CSSProperties = {
  display: "flex",
  flexDirection: "column",
  gap: "0.3rem",
  fontSize: 13,
  color: "#444",
};
