import React from "react";

export default function SearchBar({ value, onChange, onSubmit, inputRef, compact = false }) {
  function handleSubmit(event) {
    event.preventDefault();
    onSubmit();
  }

  return (
    <form onSubmit={handleSubmit} className={compact ? "search-bar search-bar-compact" : "search-bar"} role="search">
      <label className="visually-hidden" htmlFor="search-input">
        Search
      </label>
      <input
        id="search-input"
        ref={inputRef}
        type="search"
        value={value}
        onChange={(event) => onChange(event.target.value)}
        placeholder="Search any topic"
        autoComplete="off"
        spellCheck="false"
        enterKeyHint="search"
      />
      <button type="submit" aria-label="Search">
        <svg width="20" height="20" viewBox="0 0 20 20" fill="none" aria-hidden="true">
          <circle cx="8.5" cy="8.5" r="5.5" stroke="currentColor" strokeWidth="1.8" />
          <path d="M13 13l4 4" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
        </svg>
      </button>
    </form>
  );
}
