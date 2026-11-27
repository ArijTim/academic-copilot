import { useRef, useState } from "react";
import { adminToken, api } from "../api.js";
import { IconLock, IconSearch, IconTrash, IconUpload, IconX } from "./Icons.jsx";

const EXT_LABEL = { pdf: "PDF", md: "MD", txt: "TXT" };

// La « bibliothèque » : import, liste, filtre et suppression des documents.
export default function Sidebar({ documents, selected, onSelect, onChanged, health, onClose }) {
  const inputRef = useRef(null);
  const [busy, setBusy] = useState("");
  const [toast, setToast] = useState(null); // { type: "ok" | "err", text }
  const [dragging, setDragging] = useState(false);
  const [query, setQuery] = useState("");
  const [token, setToken] = useState(adminToken.get());
  const [needToken, setNeedToken] = useState(false);

  const locked = health?.admin_required && !token;
  const showToken = health?.admin_required && (needToken || !token);

  function openPicker() {
    // Pas de nouvel import tant que le précédent n'est pas fini.
    if (!busy) inputRef.current?.click();
  }

  async function upload(files) {
    if (busy || !files.length) return;
    for (const file of files) {
      setBusy(`Indexation de ${file.name}…`);
      try {
        const doc = await api.uploadDocument(file);
        setToast({ type: "ok", text: `${doc.filename} · ${doc.pages} p. · ${doc.chunks} passages indexés` });
      } catch (e) {
        if (e.status === 401) setNeedToken(true);
        setToast({ type: "err", text: `${file.name} : ${e.message}` });
      }
    }
    setBusy("");
    await onChanged().catch(() => {});
  }

  async function remove(doc) {
    if (!window.confirm(`Supprimer « ${doc.filename} » de la bibliothèque ?`)) return;
    try {
      await api.deleteDocument(doc.id);
      await onChanged();
    } catch (e) {
      if (e.status === 401) setNeedToken(true);
      setToast({ type: "err", text: e.message });
    }
  }

  function saveToken(e) {
    e.preventDefault();
    adminToken.set(token.trim());
    setNeedToken(false);
    setToast({ type: "ok", text: "Code administrateur enregistré sur cet appareil." });
  }

  function toggle(id) {
    onSelect(selected.includes(id) ? selected.filter((x) => x !== id) : [...selected, id]);
  }

  const filtered = documents.filter((d) => d.filename.toLowerCase().includes(query.trim().toLowerCase()));
  const totalChunks = documents.reduce((n, d) => n + d.chunks, 0);

  return (
    <aside className="sidebar" aria-label="Bibliothèque de documents">
      <div className="brand">
        <div className="brand-mark" aria-hidden="true">
          <span />
        </div>
        <div className="brand-text">
          <h1>
            Academic <em>Copilot</em>
          </h1>
          <p>Vos cours, cités à la page près</p>
        </div>
        <button className="icon-btn close-btn" onClick={onClose} aria-label="Fermer la bibliothèque">
          <IconX />
        </button>
      </div>

      <div
        className={`dropzone ${dragging ? "dragging" : ""} ${busy ? "busy" : ""} ${locked ? "locked" : ""}`}
        onClick={openPicker}
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);
          upload([...e.dataTransfer.files]);
        }}
        role="button"
        tabIndex={0}
        aria-disabled={Boolean(busy)}
        onKeyDown={(e) => {
          if (e.key === "Enter" || e.key === " ") {
            e.preventDefault();
            openPicker();
          }
        }}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".pdf,.txt,.md"
          multiple
          hidden
          onChange={(e) => {
            upload([...e.target.files]);
            e.target.value = "";
          }}
        />
        {busy ? (
          <>
            <span className="drop-icon spinning" aria-hidden="true" />
            <span className="drop-title">{busy}</span>
            <span className="drop-sub">Découpage et calcul des embeddings</span>
            <span className="progress" />
          </>
        ) : (
          <>
            <span className="drop-icon">
              <IconUpload />
            </span>
            <span className="drop-title">Déposer un cours</span>
            <span className="drop-sub">PDF, TXT ou Markdown · glissez ou cliquez</span>
          </>
        )}
      </div>

      {showToken && (
        <form className="token-form" onSubmit={saveToken}>
          <IconLock width={16} height={16} />
          <input
            type="password"
            value={token}
            onChange={(e) => setToken(e.target.value)}
            placeholder="Code administrateur"
            aria-label="Code administrateur"
            autoComplete="current-password"
          />
          <button type="submit" disabled={!token.trim()}>
            OK
          </button>
        </form>
      )}

      {toast && (
        <p className={`toast ${toast.type}`} role="status">
          <span>{toast.text}</span>
          <button className="toast-close" onClick={() => setToast(null)} aria-label="Masquer">
            <IconX width={14} height={14} />
          </button>
        </p>
      )}

      <div className="shelf-head">
        <h2>Bibliothèque</h2>
        <span className="count">{documents.length}</span>
        {selected.length > 0 && (
          <button className="link-btn" onClick={() => onSelect([])}>
            Tout inclure
          </button>
        )}
      </div>

      {documents.length > 4 && (
        <label className="doc-search">
          <IconSearch width={16} height={16} />
          <input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Filtrer les documents" />
        </label>
      )}

      <p className="hint">
        {selected.length ? "La recherche se limite aux documents cochés." : "Cochez des documents pour cibler la recherche."}
      </p>

      <ul className="doc-list">
        {documents.length === 0 && <li className="empty">Aucun document pour l'instant.</li>}
        {documents.length > 0 && filtered.length === 0 && <li className="empty">Aucun résultat pour « {query} ».</li>}
        {filtered.map((doc, i) => {
          const ext = doc.filename.split(".").pop().toLowerCase();
          const on = selected.includes(doc.id);
          return (
            <li key={doc.id} className={`doc ${on ? "active" : ""}`} style={{ "--i": i }}>
              <label>
                <input type="checkbox" checked={on} onChange={() => toggle(doc.id)} />
                <span className={`badge ext-${ext}`}>{EXT_LABEL[ext] || ext.toUpperCase()}</span>
                <span className="doc-meta">
                  <span className="doc-name" title={doc.filename}>
                    {doc.filename}
                  </span>
                  <span className="doc-sub">
                    {doc.pages} p. · {doc.chunks} passages
                    {doc.origin === "sample" && <span className="tag">exemple</span>}
                  </span>
                </span>
              </label>
              <button className="icon-btn del" onClick={() => remove(doc)} aria-label={`Supprimer ${doc.filename}`}>
                <IconTrash width={16} height={16} />
              </button>
            </li>
          );
        })}
      </ul>

      <footer className="sidebar-foot">
        <span className={`dot ${health ? (health.demo_mode ? "demo" : "live") : "off"}`} />
        <span className="foot-label">
          {health ? (health.demo_mode ? "Mode démo" : `Gemini · ${health.chat_model}`) : "API hors ligne"}
        </span>
        {health && <span className="foot-stat">{totalChunks} passages</span>}
      </footer>
    </aside>
  );
}
