import React from "react";
import SourceList from "./SourceList.jsx";

const CITATION_PATTERN = /(\[\d+(?:\s*,\s*\d+)*\])/;

function renderParagraph(text, sourceCount) {
  const parts = text.split(CITATION_PATTERN);
  return parts.map((part, index) => {
    if (!CITATION_PATTERN.test(part)) {
      return CITATION_PATTERN.test(parts[index + 1] || "") ? part.trimEnd() : part;
    }
    const numbers = part
      .slice(1, -1)
      .split(",")
      .map((value) => Number(value.trim()))
      .filter((value) => value >= 1 && value <= sourceCount);
    return numbers.map((number) => (
      <a key={`${index}-${number}`} className="cite" href={`#source-${number}`} aria-label={`Source ${number}`}>
        {number}
      </a>
    ));
  });
}

export default function ResearchAnswer({ data }) {
  const paragraphs = data.answer.split(/\n{2,}/).filter((paragraph) => paragraph.trim());

  return (
    <section className="answer" aria-label="Synthesized answer">
      <p className="results-summary">
        <span>Answer for “{data.question}”</span>
        {data.took_ms != null && <span className="results-time">{(data.took_ms / 1000).toFixed(1)} s</span>}
      </p>
      {!data.llm_used && (
        <p className="answer-note">
          The language model wasn’t available, so this shows the key passages from the sources instead of a written answer.
        </p>
      )}
      <div className="answer-text">
        {paragraphs.map((paragraph, index) => (
          <p key={index}>{renderParagraph(paragraph, data.sources.length)}</p>
        ))}
      </div>
      <h2 className="answer-sources-title">Sources used</h2>
      <SourceList sources={data.sources} />
    </section>
  );
}
