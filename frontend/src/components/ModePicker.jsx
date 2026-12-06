import React from "react";
import { MODES } from "../modes.js";

export default function ModePicker({ onPick }) {
  return (
    <div className="mode-picker">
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
  );
}
