import { searchWeb, searchEvidence, synthesize } from "./api.js";

export const MODES = {
  web: {
    key: "web",
    title: "Web search",
    blurb: "Everything the open web returns, unfiltered.",
    loading: "Searching the web.",
    run: searchWeb,
  },
  evidence: {
    key: "evidence",
    title: "Evidence search",
    blurb: "10 results from trusted sources such as Wikipedia, Microsoft, Google and Adobe, each with the passage that matched.",
    loading: "Checking trusted sources and reading their pages.",
    run: searchEvidence,
  },
  llm: {
    key: "llm",
    title: "LLM synthesis",
    blurb: "A short written answer built from the top 3 trusted sources, with citations.",
    loading: "Reading the top sources and writing an answer.",
    run: synthesize,
  },
};

export const MODE_ORDER = ["web", "evidence", "llm"];
