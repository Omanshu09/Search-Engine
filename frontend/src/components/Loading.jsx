import React from "react";

export default function Loading({ label }) {
  return (
    <div className="loading" role="status">
      <p>{label}</p>
      <p className="loading-note">This can take up to half a minute, and longer if the server was asleep.</p>
      <div className="skeleton" aria-hidden="true">
        <span className="skeleton-line skeleton-title" />
        <span className="skeleton-line" />
        <span className="skeleton-line skeleton-short" />
        <span className="skeleton-line skeleton-title" />
        <span className="skeleton-line" />
        <span className="skeleton-line skeleton-short" />
      </div>
    </div>
  );
}
