import { useLayoutEffect, useRef, useState } from "react";

// Choix du template de prompt (Répondre, Expliquer, Résumer, Quiz).
// La liste vient de l'API : ajouter un template côté backend l'ajoute ici.
// Une « pastille » glisse sous le mode actif.
export default function ModeSelector({ prompts, value, onChange }) {
  const wrapRef = useRef(null);
  const [indicator, setIndicator] = useState(null);

  useLayoutEffect(() => {
    const measure = () => {
      const el = wrapRef.current?.querySelector('[aria-checked="true"]');
      if (el) setIndicator({ left: el.offsetLeft, width: el.offsetWidth });
    };
    measure();
    window.addEventListener("resize", measure);
    return () => window.removeEventListener("resize", measure);
  }, [value, prompts]);

  function onKeyDown(e) {
    // Flèches gauche/droite : navigation clavier entre les modes.
    if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
    const i = prompts.findIndex((p) => p.id === value);
    const next = prompts[(i + (e.key === "ArrowRight" ? 1 : -1) + prompts.length) % prompts.length];
    onChange(next.id);
    wrapRef.current?.querySelector(`[data-id="${next.id}"]`)?.focus();
  }

  return (
    <div className="modes" role="radiogroup" aria-label="Mode de réponse" ref={wrapRef} onKeyDown={onKeyDown}>
      {indicator && <span className="mode-indicator" style={{ left: indicator.left, width: indicator.width }} />}
      {prompts.map((p) => (
        <button
          key={p.id}
          data-id={p.id}
          role="radio"
          aria-checked={value === p.id}
          tabIndex={value === p.id ? 0 : -1}
          className={`mode ${value === p.id ? "on" : ""}`}
          onClick={() => onChange(p.id)}
          title={p.description}
        >
          <span className="mode-icon" aria-hidden="true">
            {p.icon}
          </span>
          <span className="mode-name">{p.name}</span>
        </button>
      ))}
    </div>
  );
}
