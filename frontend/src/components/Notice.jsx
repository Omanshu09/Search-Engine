import React from "react";

export default function Notice({ title, children, actionLabel, onAction }) {
  return (
    <div className="notice" role="status">
      <p className="notice-title">{title}</p>
      {children && <p className="notice-body">{children}</p>}
      {actionLabel && (
        <button type="button" className="notice-action" onClick={onAction}>
          {actionLabel}
        </button>
      )}
    </div>
  );
}
