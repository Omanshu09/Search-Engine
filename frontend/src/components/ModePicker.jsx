import React from "react";
import { MODES } from "../modes.js";

const STEPS = new Map([
  ["ArrowRight", 1],
  ["ArrowDown", 1],
  ["ArrowLeft", -1],
  ["ArrowUp", -1],
]);

export default function ModePicker({ onPick, containerRef }) {
  function handleKeyDown(event) {
    const step = STEPS.get(event.key);
    if (step === undefined) return;
    const cards = Array.from(containerRef.current.querySelectorAll(".mode-card"));
    const index = cards.indexOf(document.activeElement);
    if (index === -1) return;
    event.preventDefault();
    cards[(index + step + cards.length) % cards.length].focus();
  }

  return (
    <div className="mode-section">
      <p className="mode-prompt">
        <span>Select a search type</span>
        <svg width="18" height="18" viewBox="0 0 18 18" fill="none" aria-hidden="true">
          <path d="M9 3v11M4 9.5l5 5 5-5" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </p>
      <div className="mode-picker" ref={containerRef} role="group" aria-label="Search type" onKeyDown={handleKeyDown}>
        <button type="button" className="mode-card mode-card-quiet" onClick={() => onPick("web")}>
          <span className="mode-title">{MODES.web.title}</span>
          <span className="mode-blurb">{MODES.web.blurb}</span>
        </button>
        <button type="button" className="mode-card mode-card-featured" onClick={() => onPick("evidence")}>
          <span className="mode-title">{MODES.evidence.title}</span>
          <span className="mode-blurb">{MODES.evidence.blurb}</span>
          <span className="mode-action">Search with evidence</span>
        </button>
        <button type="button" className="mode-card mode-card-quiet" onClick={() => onPick("llm")}>
          <span className="mode-title">{MODES.llm.title}</span>
          <span className="mode-blurb">{MODES.llm.blurb}</span>
        </button>
      </div>
    </div>
  );
}
