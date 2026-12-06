import React from "react";

export default function ResultCard({ result, evidence }) {
  return (
    <article className="result-card">
      <div className="result-source">
        {evidence && <span className="result-label">{result.source_label}</span>}
        {evidence && <span className="result-type">{result.source_type}</span>}
        <span className="result-domain">{result.source_domain}</span>
      </div>
      <h3>
        <a href={result.url} target="_blank" rel="noreferrer">
          {result.title}
        </a>
      </h3>
      {result.snippet &&
        (evidence ? (
          <blockquote className="result-passage">{result.snippet}</blockquote>
        ) : (
          <p className="result-snippet">{result.snippet}</p>
        ))}
    </article>
  );
}
