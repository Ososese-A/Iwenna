import { useState } from "react";

/** A ready text with a button to copy it. */
export default function Message({ text, label = "Copy", children }) {
  const [copied, setCopied] = useState(false);

  async function copy() {
    await navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  }

  return (
    <div className="ready_text">
      <p>{text}</p>
      <div className="buttons">
        {children}
        <button type="button" onClick={copy}>
          {copied ? "Copied" : label}
        </button>
      </div>
    </div>
  );
}
