import React from "react";
import { MODES, MODE_ORDER } from "../modes.js";

export default function ModeTabs({ active, onPick }) {
  return (
    <div className="mode-tabs" role="group" aria-label="Search type">
      {MODE_ORDER.map((key) => (
        <button
          key={key}
          type="button"
          className={key === active ? "mode-tab mode-tab-active" : "mode-tab"}
          aria-pressed={key === active}
          onClick={() => onPick(key)}
        >
          {MODES[key].title}
        </button>
      ))}
    </div>
  );
}
