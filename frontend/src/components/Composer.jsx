import { useLayoutEffect, useRef, useState } from "react";
import { IconArrowUp, IconSearch } from "./Icons.jsx";

const MAX = 2000;

// Champ de saisie : Entrée = envoyer, Maj+Entrée = retour à la ligne.
// La zone de texte s'agrandit toute seule avec le contenu.
export default function Composer({ disabled, placeholder, mode, scope, onSend }) {
  const [text, setText] = useState("");
  const ref = useRef(null);

  useLayoutEffect(() => {
    const el = ref.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 220)}px`;
  }, [text]);

  function submit(e) {
    e?.preventDefault();
    const q = text.trim();
    if (!q || disabled) return;
    onSend(q);
    setText("");
  }

  return (
    <div className="composer-wrap">
      <form className="composer" onSubmit={submit}>
        <textarea
          ref={ref}
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => {
            // isComposing : ne pas envoyer pendant une saisie avec accents composés (IME).
            if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) submit(e);
          }}
          placeholder={placeholder}
          rows={1}
          maxLength={MAX}
          aria-label="Votre question"
        />
        <div className="composer-bar">
          {mode && (
            <span className="chip">
              {mode.icon} {mode.name}
            </span>
          )}
          <span className="chip subtle">
            <IconSearch width={14} height={14} /> {scope}
          </span>
          <span className="spacer" />
          {text.length > MAX * 0.8 && (
            <span className="counter">
              {text.length}/{MAX}
            </span>
          )}
          <button type="submit" className="send" disabled={disabled || !text.trim()} aria-label="Envoyer la question">
            <IconArrowUp />
          </button>
        </div>
      </form>
      <p className="composer-hint">
        <kbd>Entrée</kbd> pour envoyer · <kbd>Maj</kbd> + <kbd>Entrée</kbd> pour un retour à la ligne · Vérifiez
        toujours les sources citées.
      </p>
    </div>
  );
}
