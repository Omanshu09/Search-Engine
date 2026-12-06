import React from "react";
import ResultCard from "./ResultCard.jsx";

function formatSeconds(milliseconds) {
  return `${(milliseconds / 1000).toFixed(1)} s`;
}

export default function SearchResults({ data, evidence }) {
  const results = data.results || [];
  const summary = evidence
    ? `${results.length} trusted ${results.length === 1 ? "source" : "sources"} for “${data.query}”`
    : `Web results for “${data.query}”`;

  return (
    <section className="results" aria-label="Search results">
      <p className="results-summary">
        <span>{summary}</span>
        {data.took_ms != null && <span className="results-time">{formatSeconds(data.took_ms)}</span>}
      </p>
      {evidence && (
        <p className="results-help">
          Only sources on a trusted list appear here. Each result quotes the passage that matched your search.
        </p>
      )}
      <div className="results-list">
        {results.map((result) => (
          <ResultCard key={result.id} result={result} evidence={evidence} />
        ))}
      </div>
    </section>
  );
}
