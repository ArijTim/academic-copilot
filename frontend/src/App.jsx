import { useCallback, useEffect, useState } from "react";
import { api } from "./api.js";
import Sidebar from "./components/Sidebar.jsx";
import ModeSelector from "./components/ModeSelector.jsx";
import ChatWindow from "./components/ChatWindow.jsx";
import Composer from "./components/Composer.jsx";
import { IconMenu, IconMoon, IconPlus, IconSun, IconX } from "./components/Icons.jsx";

// Thème clair / sombre : mémorisé dans le navigateur, sombre par défaut.
function useTheme() {
  const [theme, setTheme] = useState(() => localStorage.getItem("ac-theme") || "dark");
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem("ac-theme", theme);
  }, [theme]);
  return [theme, () => setTheme((t) => (t === "dark" ? "light" : "dark"))];
}

// App garde l'« état » global : documents, mode choisi, messages.
// Les composants enfants reçoivent ces données en « props ».
export default function App() {
  const [theme, toggleTheme] = useTheme();
  const [health, setHealth] = useState(null);
  const [prompts, setPrompts] = useState([]);
  const [mode, setMode] = useState("answer");
  const [documents, setDocuments] = useState([]);
  const [selectedDocs, setSelectedDocs] = useState([]); // vide = tous les documents
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [demoHidden, setDemoHidden] = useState(() => sessionStorage.getItem("ac-demo-hidden") === "1");

  function hideDemo() {
    sessionStorage.setItem("ac-demo-hidden", "1");
    setDemoHidden(true);
  }

  const refreshDocuments = useCallback(async () => {
    const [docs, h] = await Promise.all([api.documents(), api.health()]);
    setDocuments(docs);
    setHealth(h);
    setError("");
    // On retire de la sélection les documents qui n'existent plus.
    setSelectedDocs((sel) => sel.filter((id) => docs.some((d) => d.id === id)));
  }, []);

  // Au premier affichage : on charge les modes et les documents.
  useEffect(() => {
    api.prompts().then(setPrompts).catch((e) => setError(e.message));
    refreshDocuments().catch((e) => setError(e.message));
  }, [refreshDocuments]);

  async function ask(question) {
    const modeInfo = prompts.find((p) => p.id === mode);
    setMessages((m) => [...m, { role: "user", content: question, mode: modeInfo }]);
    setLoading(true);
    try {
      const res = await api.chat({ question, templateId: mode, documentIds: selectedDocs });
      setMessages((m) => [
        ...m,
        { role: "assistant", content: res.answer, sources: res.sources, demo: res.demo, mode: modeInfo },
      ]);
    } catch (e) {
      setMessages((m) => [...m, { role: "assistant", content: e.message, sources: [], failed: true }]);
    } finally {
      setLoading(false);
    }
  }

  const currentPrompt = prompts.find((p) => p.id === mode);
  const scope = selectedDocs.length
    ? `${selectedDocs.length} document${selectedDocs.length > 1 ? "s" : ""} sélectionné${selectedDocs.length > 1 ? "s" : ""}`
    : "Toute la bibliothèque";

  return (
    <div className={`layout ${sidebarOpen ? "sidebar-open" : ""}`}>
      <div className="aurora" aria-hidden="true">
        <span />
        <span />
        <span />
      </div>

      <Sidebar
        documents={documents}
        selected={selectedDocs}
        onSelect={setSelectedDocs}
        onChanged={refreshDocuments}
        health={health}
        onClose={() => setSidebarOpen(false)}
      />
      <button className="backdrop" aria-label="Fermer la bibliothèque" onClick={() => setSidebarOpen(false)} />

      <main className="main">
        <header className="topbar">
          <button className="icon-btn menu-btn" onClick={() => setSidebarOpen(true)} aria-label="Ouvrir la bibliothèque">
            <IconMenu />
          </button>
          <ModeSelector prompts={prompts} value={mode} onChange={setMode} />
          <div className="topbar-actions">
            {messages.length > 0 && (
              <button className="pill-btn" onClick={() => setMessages([])} disabled={loading}>
                <IconPlus width={16} height={16} /> <span>Nouvelle conversation</span>
              </button>
            )}
            <button
              className="icon-btn"
              onClick={toggleTheme}
              aria-label={theme === "dark" ? "Passer au thème clair" : "Passer au thème sombre"}
              title={theme === "dark" ? "Thème clair" : "Thème sombre"}
            >
              {theme === "dark" ? <IconSun /> : <IconMoon />}
            </button>
          </div>
        </header>

        {health?.demo_mode && !demoHidden && (
          <div className="banner demo" role="status">
            <span className="banner-tag">Mode démo</span>
            <span>
              Aucune clé Gemini : la recherche fonctionne, mais les réponses affichent les passages trouvés. Ajoutez une
              clé <strong>gratuite</strong> <code>GEMINI_API_KEY</code> dans <code>backend/.env</code>.
            </span>
            <button className="banner-close" onClick={hideDemo} aria-label="Masquer ce message">
              <IconX width={15} height={15} />
            </button>
          </div>
        )}
        {error && (
          <div className="banner error" role="alert">
            <span className="banner-tag">Erreur</span>
            <span>{error}</span>
          </div>
        )}

        <ChatWindow
          messages={messages}
          loading={loading}
          prompts={prompts}
          health={health}
          onPick={(p) => {
            setMode(p.id);
            ask(p.placeholder);
          }}
        />

        <Composer
          disabled={loading}
          placeholder={currentPrompt?.placeholder || "Posez votre question…"}
          mode={currentPrompt}
          scope={scope}
          onSend={ask}
        />
      </main>
    </div>
  );
}
