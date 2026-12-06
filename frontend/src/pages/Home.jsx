import React, { useEffect, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import SearchBar from "../components/SearchBar.jsx";
import ModePicker from "../components/ModePicker.jsx";
import ModeTabs from "../components/ModeTabs.jsx";
import SearchResults from "../components/SearchResults.jsx";
import ResearchAnswer from "../components/ResearchAnswer.jsx";
import Loading from "../components/Loading.jsx";
import Notice from "../components/Notice.jsx";
import { MODES, MODE_ORDER } from "../modes.js";

const IDLE = { key: "", status: "idle", data: null, error: "" };

export default function Home() {
  const [params, setParams] = useSearchParams();
  const query = params.get("q") || "";
  const requestedMode = params.get("mode");
  const mode = MODE_ORDER.includes(requestedMode) ? requestedMode : "evidence";

  const [draft, setDraft] = useState(query);
  const [hint, setHint] = useState("");
  const [attempt, setAttempt] = useState(0);
  const [state, setState] = useState(IDLE);
  const inputRef = useRef(null);
  const pickerRef = useRef(null);
  const requestKey = `${mode}|${query}|${attempt}`;

  useEffect(() => {
    setDraft(query);
  }, [query]);

  useEffect(() => {
    if (!query) {
      setState(IDLE);
      return undefined;
    }
    const controller = new AbortController();
    setState({ key: requestKey, status: "loading", data: null, error: "" });
    MODES[mode]
      .run(query, controller.signal)
      .then((data) => setState({ key: requestKey, status: "done", data, error: "" }))
      .catch((error) => {
        if (error.name === "AbortError") return;
        setState({ key: requestKey, status: "error", data: null, error: error.message });
      });
    return () => controller.abort();
  }, [query, mode, attempt]);

  function submit(nextMode) {
    const trimmed = draft.trim();
    if (!trimmed) {
      setHint("Type something to search for first.");
      inputRef.current?.focus();
      return;
    }
    setHint("");
    if (trimmed === query && nextMode === mode) {
      setAttempt((value) => value + 1);
      return;
    }
    setParams({ q: trimmed, mode: nextMode });
  }

  function handleDraftChange(value) {
    setDraft(value);
    if (hint) setHint("");
  }

  function goHome() {
    setDraft("");
    setHint("");
    setParams({});
  }

  const searching = Boolean(query);
  const current = state.key === requestKey ? state : { ...IDLE, status: "loading" };

  return (
    <div className={searching ? "page page-results" : "page page-landing"}>
      <header className="topbar">
        <a
          className="wordmark"
          href="/"
          onClick={(event) => {
            event.preventDefault();
            goHome();
          }}
        >
          Atlas
        </a>
        {searching && (
          <SearchBar
            compact
            value={draft}
            onChange={handleDraftChange}
            onSubmit={() => submit(mode)}
            inputRef={inputRef}
          />
        )}
      </header>

      {!searching && (
        <main className="landing">
          <h1>Research with sources you can check</h1>
          <p className="landing-lead">Search the open web, or search only the sources worth citing.</p>
          <SearchBar
            value={draft}
            onChange={handleDraftChange}
            onSubmit={() => submit("evidence")}
            onArrowDown={() => pickerRef.current?.querySelector(".mode-card-featured")?.focus()}
            inputRef={inputRef}
          />
          <p className="hint" role="status">
            {hint}
          </p>
          <ModePicker onPick={submit} containerRef={pickerRef} />
        </main>
      )}

      {searching && (
        <main className="results-page" aria-busy={current.status === "loading"}>
          <ModeTabs active={mode} onPick={submit} />
          <p className="hint" role="status">
            {hint}
          </p>
          {current.status === "loading" && <Loading label={MODES[mode].loading} />}
          {current.status === "error" && (
            <Notice title="That search didn’t finish" actionLabel="Try again" onAction={() => setAttempt((v) => v + 1)}>
              {current.error}
            </Notice>
          )}
          {current.status === "done" && mode === "llm" && current.data.sources.length > 0 && (
            <ResearchAnswer data={current.data} />
          )}
          {current.status === "done" && mode === "llm" && current.data.sources.length === 0 && (
            <Notice title="No trusted sources matched" actionLabel="Try Evidence search" onAction={() => submit("evidence")}>
              There wasn’t enough evidence to write an answer for “{query}”. Try different words.
            </Notice>
          )}
          {current.status === "done" && mode !== "llm" && current.data.results.length > 0 && (
            <SearchResults data={current.data} evidence={mode === "evidence"} />
          )}
          {current.status === "done" && mode !== "llm" && current.data.results.length === 0 && (
            <Notice
              title={mode === "evidence" ? "No trusted sources matched" : "No web results found"}
              actionLabel={mode === "evidence" ? "Try Web search" : undefined}
              onAction={() => submit("web")}
            >
              Nothing came back for “{query}”. Try different words.
            </Notice>
          )}
        </main>
      )}
    </div>
  );
}
