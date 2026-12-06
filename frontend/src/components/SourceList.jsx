import React from "react";

export default function SourceList({ sources = [] }) {
  if (sources.length === 0) return null;
  return (
    <ol className="source-list">
      {sources.map((source, index) => (
        <li key={source.id} id={`source-${index + 1}`}>
          <a href={source.url} target="_blank" rel="noreferrer">
            {source.title}
          </a>
          <span className="source-domain">{source.domain}</span>
        </li>
      ))}
    </ol>
  );
}
