import { useEffect, useRef, useState } from "react";
import Message from "./Message.jsx";

const STEPS = ["Recherche dans vos documents", "Lecture des passages", "Rédaction de la réponse"];

// Indicateur d'attente : les étapes du RAG défilent pendant la génération.
function Thinking() {
  const [step, setStep] = useState(0);
  useEffect(() => {
    const id = setInterval(() => setStep((s) => Math.min(s + 1, STEPS.length - 1)), 1400);
    return () => clearInterval(id);
  }, []);
  return (
    <div className="msg assistant">
      <div className="avatar" aria-hidden="true" />
      <div className="thinking" role="status">
        <span className="orbit" aria-hidden="true" />
        <span className="shimmer">{STEPS[step]}…</span>
      </div>
    </div>
  );
}

// Zone de conversation : écran d'accueil, messages et indicateur de chargement.
export default function ChatWindow({ messages, loading, prompts, health, onPick }) {
  const endRef = useRef(null);

  // Défile automatiquement vers le dernier message.
  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages, loading]);

  if (messages.length === 0) {
    return (
      <section className="chat welcome">
        <p className="kicker">
          <span className="kicker-dot" /> Assistant universitaire · RAG
        </p>
        <h2 className="hero">
          Posez une question.
          <br />
          <em>Obtenez la page exacte.</em>
        </h2>
        <p className="lede">
          Academic Copilot cherche dans vos cours, rédige une réponse et cite chaque source : fichier, page, extrait.
        </p>
        {health && (
          <div className="stats">
            <span>
              <strong>{health.documents}</strong> documents
            </span>
            <span>
              <strong>{health.chunks}</strong> passages indexés
            </span>
            <span>
              <strong>{prompts.length}</strong> modes
            </span>
          </div>
        )}
        <div className="suggestions">
          {prompts.map((p, i) => (
            <button key={p.id} className="suggestion" style={{ "--i": i }} onClick={() => onPick(p)}>
              <span className="s-top">
                <span className="s-icon">{p.icon}</span>
                <span className="s-name">{p.name}</span>
                <span className="s-arrow" aria-hidden="true">
                  ↗
                </span>
              </span>
              <span className="s-text">{p.placeholder}</span>
            </button>
          ))}
        </div>
      </section>
    );
  }

  return (
    <section className="chat" aria-live="polite">
      <div className="thread">
        {messages.map((m, i) => (
          <Message key={i} message={m} />
        ))}
        {loading && <Thinking />}
        <div ref={endRef} />
      </div>
    </section>
  );
}
