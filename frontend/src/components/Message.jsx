import { useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { IconCheck, IconCopy } from "./Icons.jsx";

// Transforme les références « [2] » du texte en liens « #src-2 », pour les
// afficher en pastilles. On ne touche ni aux vrais liens Markdown « [texte](url) »,
// ni au code (« `arr[1]` » ou blocs ```), découpés à part et laissés intacts.
export function linkCitations(text) {
  return text
    .split(/(```[\s\S]*?(?:```|$)|`[^`\n]*`)/g)
    .map((part, i) => (i % 2 === 1 ? part : part.replace(/\[(\d+)\](?!\()/g, "[$1](#src-$1)")))
    .join("");
}

function CopyButton({ text }) {
  const [done, setDone] = useState(false);
  async function copy() {
    try {
      await navigator.clipboard.writeText(text);
      setDone(true);
      setTimeout(() => setDone(false), 1600);
    } catch {
      /* presse-papiers indisponible (page non sécurisée) : on ignore */
    }
  }
  return (
    <button className="tool-btn" onClick={copy} aria-label="Copier la réponse">
      {done ? <IconCheck width={15} height={15} /> : <IconCopy width={15} height={15} />}
      <span>{done ? "Copié" : "Copier"}</span>
    </button>
  );
}

export default function Message({ message }) {

  if (message.role === "user") {
    return (
      <div className="msg user">
        <div className="bubble">
          {message.mode && (
            <span className="msg-mode">
              {message.mode.icon} {message.mode.name}
            </span>
          )}
          <p>{message.content}</p>
        </div>
      </div>
    );
  }

  // n° de citation → source (fichier, page), affichée au survol de la pastille.
  const refs = new Map((message.sources || []).map((s) => [s.ref, s]));

  return (
    <div className={`msg assistant ${message.failed ? "failed" : ""}`}>
      <div className="avatar" aria-hidden="true" />
      <div className="msg-body">
        <div className="answer">
          {message.failed ? (
            <p>{message.content}</p>
          ) : (
            <ReactMarkdown
              remarkPlugins={[remarkGfm]}
              components={{
                // Un lien « #src-n » devient une pastille de citation.
                a({ href, children }) {
                  const n = Number(href?.startsWith("#src-") ? href.slice(5) : NaN);
                  const src = refs.get(n);
                  if (src) {
                    const where = src.page ? `${src.filename}, p. ${src.page}` : src.filename;
                    return (
                      <span className="cite" title={where} aria-label={`Source ${n} : ${where}`}>
                        {n}
                      </span>
                    );
                  }
                  return (
                    <a href={href} target="_blank" rel="noreferrer">
                      {children}
                    </a>
                  );
                },
              }}
            >
              {linkCitations(message.content)}
            </ReactMarkdown>
          )}
        </div>
        {!message.failed && (
          <div className="msg-tools">
            <CopyButton text={message.content} />
            {message.mode && (
              <span className="tool-tag">
                {message.mode.icon} {message.mode.name}
              </span>
            )}
            {message.demo && <span className="tool-tag demo">Mode démo</span>}
          </div>
        )}
      </div>
    </div>
  );
}
