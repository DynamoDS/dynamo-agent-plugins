#!/usr/bin/env python3
"""
Build docs/index.html from .claude-plugin/marketplace.json.
Run from the repository root.
"""

import json
import re
import yaml
from pathlib import Path

MARKETPLACE_NAME = "dynamo-agent-plugins"
GITHUB_REPO = "DynamoDS/dynamo-agent-plugins"

ICONS = {
    "dotnet": '<i class="fa-solid fa-code"></i>',
    "ux":     '<i class="fa-solid fa-pen-ruler"></i>',
}
DEFAULT_ICON = '<i class="fa-solid fa-puzzle-piece"></i>'

PLUGIN_CARD_TEMPLATE = """\
<div class="plugin-card" data-types="__DATA_TYPES__" data-keywords="__DATA_KEYWORDS__">
  <div class="plugin-card-body">
    <div class="plugin-icon">__PLUGIN_ICON__</div>
    <div class="plugin-name">__INSTALL_SLUG__</div>
    <div class="plugin-meta">
      <span class="plugin-version">v__PLUGIN_VERSION__</span>
      <div class="component-badges">__COMPONENT_BADGES__</div>
    </div>
    <p>__PLUGIN_DESC__</p>
    <div class="plugin-keywords">__PLUGIN_KEYWORDS__</div>
  </div>
  <div class="plugin-commands">
    <div class="card-tab-panel active" data-card-panel="claude">
      <div class="code-wrap">
        <div class="code-block">/plugin install __INSTALL_SLUG__@__MARKETPLACE_NAME__</div>
        <button class="copy-btn" aria-label="Copy"><i class="fa-regular fa-copy"></i></button>
      </div>
    </div>
    <div class="card-tab-panel" data-card-panel="copilot">
      <div class="code-wrap">
        <div class="code-block">copilot plugin install __INSTALL_SLUG__@__MARKETPLACE_NAME__</div>
        <button class="copy-btn" aria-label="Copy"><i class="fa-regular fa-copy"></i></button>
      </div>
    </div>
    <div class="card-tab-panel" data-card-panel="vscode">
      <p class="card-install-note">Install from the Extensions view using the <code>@agentPlugins</code> filter, or run <strong>Chat: Install Plugin From Source</strong> in the Command Palette.</p>
    </div>
    <div class="card-tab-panel" data-card-panel="cursor">
      <p class="card-install-note">Open the marketplace panel in Cursor and install from the DynamoDS marketplace. Requires Teams or Enterprise plan.</p>
    </div>
  </div>
</div>
"""

TEMPLATE = """\
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>DynamoDS Agent Plugins</title>
  <link rel="icon" type="image/png" href="images/logo_32.png" />
  <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.7.2/css/all.min.css" />
  <style>
    *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

    :root {
      --bg: #0d0d0d;
      --surface: #141414;
      --border: #222;
      --text: #e8e8e8;
      --muted: #888;
      --accent: #4c9bff;
      --accent-dim: rgba(76, 155, 255, 0.12);
      --badge-skills: #4c9bff;
      --badge-skills-bg: rgba(76, 155, 255, 0.1);
      --badge-agents: #a78bfa;
      --badge-agents-bg: rgba(167, 139, 250, 0.1);
      --badge-hooks: #fb923c;
      --badge-hooks-bg: rgba(251, 146, 60, 0.1);
      --badge-mcp: #34d399;
      --badge-mcp-bg: rgba(52, 211, 153, 0.1);
      --badge-lsp: #fbbf24;
      --badge-lsp-bg: rgba(251, 191, 36, 0.1);
      --font: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      --mono: "SF Mono", "Fira Code", "Cascadia Code", Menlo, monospace;
    }

    body {
      font-family: var(--font);
      background: var(--bg);
      color: var(--text);
      line-height: 1.6;
      min-height: 100vh;
    }

    nav {
      position: sticky;
      top: 0;
      z-index: 10;
      background: rgba(13, 13, 13, 0.85);
      backdrop-filter: blur(12px);
      border-bottom: 1px solid var(--border);
      padding: 0 2rem;
      display: flex;
      align-items: center;
      justify-content: space-between;
      height: 56px;
    }

    .nav-logo {
      display: flex;
      align-items: center;
      gap: 10px;
      text-decoration: none;
      color: var(--text);
      font-size: 0.9rem;
      font-weight: 500;
    }

    .nav-logo img { width: 24px; height: 24px; flex-shrink: 0; }
    .nav-logo span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

    nav a.gh-link {
      display: flex;
      align-items: center;
      gap: 6px;
      color: var(--muted);
      text-decoration: none;
      font-size: 0.85rem;
      transition: color 0.15s;
    }

    nav a.gh-link:hover { color: var(--text); }
    nav a.gh-link i { font-size: 18px; }

    .hero {
      max-width: 1400px;
      margin: 0 auto;
      padding: 28px 2rem 24px;
      text-align: center;
    }

    .hero img {
      width: 64px;
      height: 64px;
      margin-bottom: 16px;
      opacity: 0.95;
    }

    .hero h1 {
      font-size: clamp(1.5rem, 3vw, 2rem);
      font-weight: 600;
      letter-spacing: -0.02em;
      line-height: 1.2;
      margin-bottom: 20px;
    }

    .hero h1 span { color: var(--accent); }

    section {
      max-width: 1400px;
      margin: 0 auto;
      padding: 0 2rem 80px;
    }

    .section-label {
      font-size: 0.7rem;
      font-weight: 600;
      letter-spacing: 0.12em;
      text-transform: uppercase;
      color: var(--accent);
      margin-bottom: 10px;
    }

    .get-started-heading {
      font-size: 1.2rem;
      font-weight: 600;
      letter-spacing: -0.01em;
      margin-bottom: 8px;
    }

    .get-started-desc {
      color: var(--muted);
      font-size: 0.95rem;
      margin-bottom: 16px;
    }

    .code-block {
      background: #0a0a0a;
      border: 1px solid #1e1e1e;
      border-radius: 8px;
      padding: 12px 40px 12px 14px;
      font-family: var(--mono);
      font-size: 0.8rem;
      color: #cdd6f4;
      overflow-x: auto;
      white-space: pre;
    }

    .plugin-card .code-block {
      white-space: pre-wrap;
      word-break: break-all;
      overflow-x: hidden;
    }

    /* ── Toolbar ─────────────────────────────────── */

    .toolbar {
      display: flex;
      flex-direction: column;
      gap: 10px;
      margin-bottom: 20px;
    }

    .toolbar-row {
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }

    .toolbar-label {
      font-size: 0.68rem;
      font-weight: 600;
      letter-spacing: 0.1em;
      text-transform: uppercase;
      color: var(--muted);
      white-space: nowrap;
      min-width: 52px;
    }

    /* type filter buttons */
    .type-btn {
      display: inline-flex;
      align-items: center;
      gap: 5px;
      padding: 3px 10px;
      border-radius: 999px;
      font-size: 0.72rem;
      font-family: var(--mono);
      font-weight: 500;
      cursor: pointer;
      background: var(--surface);
      border: 1px solid var(--border);
      color: var(--muted);
      transition: all 0.15s;
    }
    .type-btn:hover { border-color: #444; color: var(--text); }
    .type-btn.active[data-type="skills"]  { color: var(--badge-skills); border-color: var(--badge-skills); background: var(--badge-skills-bg); }
    .type-btn.active[data-type="agents"]  { color: var(--badge-agents); border-color: var(--badge-agents); background: var(--badge-agents-bg); }
    .type-btn.active[data-type="hooks"]   { color: var(--badge-hooks);  border-color: var(--badge-hooks);  background: var(--badge-hooks-bg); }
    .type-btn.active[data-type="mcp"]     { color: var(--badge-mcp);    border-color: var(--badge-mcp);    background: var(--badge-mcp-bg); }
    .type-btn.active[data-type="lsp"]     { color: var(--badge-lsp);    border-color: var(--badge-lsp);    background: var(--badge-lsp-bg); }

    /* keyword tags */
    .plugin-tag {
      font-size: 0.7rem;
      font-family: var(--mono);
      color: var(--muted);
      background: #111;
      border: 1px solid #222;
      border-radius: 4px;
      padding: 2px 7px;
      cursor: pointer;
      transition: all 0.15s;
    }
    .plugin-tag:hover { color: var(--text); border-color: #444; }
    .plugin-tag.active { color: var(--accent); border-color: var(--accent); background: #0d1f2d; }

    .clear-btn {
      background: none;
      border: 1px solid #333;
      border-radius: 4px;
      color: var(--muted);
      cursor: pointer;
      padding: 2px 8px;
      font-size: 0.7rem;
      font-family: var(--mono);
      white-space: nowrap;
    }
    .clear-btn:hover { color: var(--text); border-color: #555; }

    #plugin-search {
      width: 100%;
      background: #0d0d0d;
      border: 1px solid #2a2a2a;
      border-radius: 8px;
      padding: 10px 14px;
      font-size: 0.875rem;
      color: var(--text);
      outline: none;
      font-family: var(--font);
      margin-bottom: 4px;
    }
    #plugin-search:focus { border-color: #444; }
    #plugin-search::placeholder { color: #555; }

    .results-count {
      font-size: 0.78rem;
      color: var(--muted);
      margin-bottom: 16px;
      font-family: var(--mono);
    }

    /* ── Plugin grid ─────────────────────────────── */

    .plugins-grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(min(420px, 100%), 1fr));
      gap: 16px;
    }

    .plugin-card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 24px;
      transition: border-color 0.15s;
      display: flex;
      flex-direction: column;
    }

    .plugin-card:hover { border-color: #333; }
    .plugin-card.hidden { display: none; }

    .plugin-card-body { flex: 1; }

    .plugin-icon {
      width: 38px;
      height: 38px;
      border-radius: 8px;
      background: var(--accent-dim);
      display: flex;
      align-items: center;
      justify-content: center;
      margin-bottom: 14px;
    }

    .plugin-icon i { font-size: 18px; color: var(--accent); }

    .plugin-meta {
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
      margin-bottom: 8px;
    }

    .component-badges {
      display: flex;
      gap: 5px;
      flex-wrap: wrap;
    }

    .component-badge {
      display: inline-flex;
      align-items: center;
      gap: 4px;
      padding: 2px 8px;
      border-radius: 999px;
      font-size: 0.68rem;
      font-family: var(--mono);
      font-weight: 500;
      border: 1px solid;
    }
    .component-badge.skills { color: var(--badge-skills); border-color: rgba(76,155,255,0.35); background: var(--badge-skills-bg); }
    .component-badge.agents { color: var(--badge-agents); border-color: rgba(167,139,250,0.35); background: var(--badge-agents-bg); }
    .component-badge.hooks  { color: var(--badge-hooks);  border-color: rgba(251,146,60,0.35);  background: var(--badge-hooks-bg); }
    .component-badge.mcp    { color: var(--badge-mcp);    border-color: rgba(52,211,153,0.35);   background: var(--badge-mcp-bg); }
    .component-badge.lsp    { color: var(--badge-lsp);    border-color: rgba(251,191,36,0.35);   background: var(--badge-lsp-bg); }

    .plugin-name {
      font-size: 0.8rem;
      font-family: var(--mono);
      color: var(--accent);
      margin-bottom: 6px;
    }

    .plugin-card h3 {
      font-size: 1rem;
      font-weight: 600;
      margin-bottom: 8px;
    }

    .plugin-version {
      font-size: 0.72rem;
      font-family: var(--mono);
      color: var(--muted);
    }

    .plugin-card p {
      font-size: 0.875rem;
      color: var(--muted);
      line-height: 1.55;
      margin-bottom: 12px;
    }

    .plugin-keywords {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      margin-bottom: 16px;
    }
    .plugin-keywords:empty { display: none; }

    .plugin-commands { display: flex; flex-direction: column; gap: 0; }

    /* ── No results ──────────────────────────────── */

    #no-results {
      display: none;
      text-align: center;
      padding: 64px 0;
      color: var(--muted);
    }
    #no-results i { font-size: 2rem; margin-bottom: 12px; opacity: 0.3; }
    #no-results p { font-size: 0.9rem; }

    hr { border: none; border-top: 1px solid var(--border); margin: 0 2rem; }

    footer {
      max-width: 1400px;
      margin: 0 auto;
      padding: 32px 2rem 48px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      flex-wrap: wrap;
      gap: 12px;
    }

    footer p { font-size: 0.82rem; color: var(--muted); }
    footer a { color: var(--muted); text-decoration: none; }
    footer a:hover { color: var(--text); }

    .code-wrap { position: relative; margin-bottom: 8px; }
    .code-wrap:last-child { margin-bottom: 0; }
    .copy-btn {
      position: absolute; top: 8px; right: 8px;
      background: transparent; border: 1px solid #2e2e2e;
      border-radius: 6px; padding: 4px 6px;
      cursor: pointer; color: var(--muted); transition: all 0.15s;
      line-height: 0;
    }
    .copy-btn:hover { color: var(--text); border-color: #444; }
    .copy-btn i { font-size: 13px; }
    .copy-btn.copied { color: #3fb950; border-color: #3fb950; }

    /* ── Setup tabs ──────────────────────────────── */

    .tab-bar {
      display: flex;
      gap: 4px;
      flex-wrap: wrap;
      margin-bottom: 16px;
    }

    .tab-btn {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 5px 14px;
      border-radius: 999px;
      font-size: 0.78rem;
      font-family: var(--mono);
      font-weight: 500;
      cursor: pointer;
      background: var(--surface);
      border: 1px solid var(--border);
      color: var(--muted);
      transition: all 0.15s;
    }
    .tab-btn:hover { border-color: #444; color: var(--text); }
    .tab-btn.active { color: var(--accent); border-color: var(--accent); background: var(--accent-dim); }

    .tab-panel { display: none; max-width: 560px; }
    .tab-panel.active { display: block; }

    .setup-step {
      font-size: 0.78rem;
      font-weight: 600;
      letter-spacing: 0.06em;
      text-transform: uppercase;
      color: var(--muted);
      margin: 14px 0 6px;
    }
    .setup-step:first-child { margin-top: 0; }

    .setup-note {
      font-size: 0.82rem;
      color: var(--muted);
      margin-top: 8px;
      line-height: 1.5;
    }

    .setup-list {
      font-size: 0.875rem;
      color: var(--muted);
      line-height: 1.7;
      padding-left: 1.4em;
      margin-top: 6px;
    }

    /* ── Card install tabs ───────────────────────── */

    .card-tab-panel { display: none; }
    .card-tab-panel.active { display: block; }

    .card-install-note {
      font-size: 0.78rem;
      color: var(--muted);
      line-height: 1.5;
    }
    .card-install-note code {
      font-family: var(--mono);
      font-size: 0.85em;
      color: var(--text);
    }

    @media (max-width: 600px) {
      .hero { padding: 32px 1.25rem 28px; }
      section { padding: 0 1.25rem 60px; }
      nav { padding: 0 1rem; gap: 8px; }
      footer { padding: 28px 1.25rem 40px; }
      hr { margin: 0 1.25rem; }
      .plugins-grid { grid-template-columns: 1fr; }
      .toolbar-row { gap: 6px; }
      .toolbar-label { min-width: unset; }
      .type-btn { font-size: 0.68rem; padding: 3px 8px; }
      .component-badge { font-size: 0.65rem; padding: 2px 6px; }
    }
  </style>
</head>
<body>

<nav>
  <a class="nav-logo" href="#">
    <img src="images/logo_32.png" alt="Dynamo" />
    <span>DynamoDS Agent Plugins</span>
  </a>
  <a class="gh-link" href="https://github.com/__GITHUB_REPO__" target="_blank" rel="noopener">
    <i class="fa-brands fa-github"></i>
    GitHub
  </a>
</nav>

<div class="hero">
  <img src="images/logo.png" alt="Dynamo logo" />
  <h1><span>DynamoDS</span> Agent Plugins</h1>
  <p style="color:var(--muted);font-size:0.95rem;max-width:560px;margin:0 auto;">
    A plugin marketplace for the DynamoDS organization, compatible with
    Claude Code, GitHub Copilot, VS Code, and Cursor.
  </p>
</div>

<hr />

<section style="padding-top: 32px;">
  <div style="margin-bottom: 24px;">
    <div class="tab-bar" id="setup-tabs">
      <button class="tab-btn active" data-tab="claude"><i class="fa-solid fa-terminal"></i> Claude Code</button>
      <button class="tab-btn" data-tab="copilot"><i class="fa-brands fa-github"></i> GitHub Copilot</button>
      <button class="tab-btn" data-tab="vscode"><i class="fa-solid fa-code"></i> VS Code</button>
      <button class="tab-btn" data-tab="cursor"><i class="fa-solid fa-arrow-pointer"></i> Cursor</button>
    </div>

    <div class="tab-panel active" id="tab-claude">
      <div class="setup-step">Add marketplace</div>
      <div class="code-wrap">
        <div class="code-block">/plugin marketplace add DynamoDS/__MARKETPLACE_NAME__</div>
        <button class="copy-btn" aria-label="Copy"><i class="fa-regular fa-copy"></i></button>
      </div>
      <p class="setup-note" style="margin-top:12px;"><a href="https://code.claude.com/docs/en/plugin-marketplaces" target="_blank" rel="noopener" style="color:var(--accent);">Plugin documentation ↗</a></p>
    </div>

    <div class="tab-panel" id="tab-copilot">
      <div class="setup-step">Add marketplace</div>
      <div class="code-wrap">
        <div class="code-block">copilot plugin marketplace add DynamoDS/__MARKETPLACE_NAME__</div>
        <button class="copy-btn" aria-label="Copy"><i class="fa-regular fa-copy"></i></button>
      </div>
      <p class="setup-note" style="margin-top:12px;"><a href="https://docs.github.com/en/copilot/concepts/agents/copilot-cli/about-cli-plugins" target="_blank" rel="noopener" style="color:var(--accent);">Plugin documentation ↗</a></p>
    </div>

    <div class="tab-panel" id="tab-vscode">
      <div class="setup-step">Option A — via marketplace setting</div>
      <p class="setup-note">Add to your VS Code <code style="font-family:var(--mono);font-size:0.8em;">settings.json</code>:</p>
      <div class="code-wrap" style="margin-top:8px;">
        <div class="code-block">"chat.plugins.marketplaces": [
  { "url": "https://github.com/DynamoDS/__MARKETPLACE_NAME__" }
]</div>
        <button class="copy-btn" aria-label="Copy"><i class="fa-regular fa-copy"></i></button>
      </div>
      <p class="setup-note">Then install from the Extensions view using the <code style="font-family:var(--mono);font-size:0.8em;">@agentPlugins</code> filter.</p>
      <div class="setup-step" style="margin-top:16px;">Option B — install directly from source</div>
      <p class="setup-note">Open the Command Palette and run <strong>Chat: Install Plugin From Source</strong>, then point it at this repository.</p>
      <p class="setup-note" style="margin-top:12px;"><a href="https://code.visualstudio.com/docs/copilot/customization/agent-plugins" target="_blank" rel="noopener" style="color:var(--accent);">Plugin documentation ↗</a></p>
    </div>

    <div class="tab-panel" id="tab-cursor">
      <p class="setup-note" style="margin-bottom:12px;">Requires a <strong>Teams or Enterprise</strong> plan. An admin sets up the team marketplace once.</p>
      <div class="setup-step">Admin setup (one-time)</div>
      <ol class="setup-list">
        <li>Go to <strong>Dashboard → Settings → Plugins</strong></li>
        <li>Under <strong>Team Marketplaces</strong>, click <strong>Import</strong></li>
        <li>Paste <code style="font-family:var(--mono);font-size:0.85em;">https://github.com/DynamoDS/__MARKETPLACE_NAME__</code> and continue</li>
        <li>Review the parsed plugins, set access groups if needed, then save</li>
      </ol>
      <div class="setup-step" style="margin-top:16px;">Developers</div>
      <p class="setup-note">Open the marketplace panel in Cursor and install plugins from the DynamoDS marketplace.</p>
      <p class="setup-note" style="margin-top:12px;"><a href="https://cursor.com/docs/plugins" target="_blank" rel="noopener" style="color:var(--accent);">Plugin documentation ↗</a></p>
    </div>
  </div>

  <div class="toolbar">
    <input id="plugin-search" type="search" placeholder="Search plugins…" autocomplete="off" />
    <div class="toolbar-row">
      <span class="toolbar-label">Type</span>
      <button class="type-btn" data-type="skills"><i class="fa-solid fa-wand-magic-sparkles"></i> Skills</button>
      <button class="type-btn" data-type="agents"><i class="fa-solid fa-robot"></i> Agents</button>
      <button class="type-btn" data-type="hooks"><i class="fa-solid fa-bolt"></i> Hooks</button>
      <button class="type-btn" data-type="mcp"><i class="fa-solid fa-server"></i> MCP</button>
      <button class="type-btn" data-type="lsp"><i class="fa-solid fa-code"></i> LSP</button>
    </div>
    <div class="toolbar-row">
      <span class="toolbar-label">Tags</span>
      <div id="keyword-tags" style="display:flex;flex-wrap:wrap;gap:6px;">__ALL_KEYWORDS__</div>
      <button id="filter-clear" class="clear-btn" style="display:none;">✕ clear</button>
    </div>
  </div>

  <div class="results-count" id="results-count"></div>

  <div class="plugins-grid" id="plugins-grid">
__PLUGIN_CARDS__
  </div>

  <div id="no-results">
    <i class="fa-solid fa-magnifying-glass"></i>
    <p>No plugins match your search.</p>
  </div>
</section>

<hr />

<footer>
  <p>Built by <a href="https://github.com/DynamoDS" target="_blank" rel="noopener">DynamoDS</a></p>
</footer>

<script>
const TOTAL = document.querySelectorAll('.plugin-card').length;

// ── copy buttons ──────────────────────────────────────────────────────────────
document.querySelectorAll('.copy-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    const text = btn.closest('.code-wrap').querySelector('.code-block').textContent.trim();
    navigator.clipboard.writeText(text).then(() => {
      btn.classList.add('copied');
      btn.innerHTML = '<i class="fa-solid fa-check"></i>';
      setTimeout(() => {
        btn.classList.remove('copied');
        btn.innerHTML = '<i class="fa-regular fa-copy"></i>';
      }, 2000);
    });
  });
});

// ── filter state ──────────────────────────────────────────────────────────────
const activeTypes    = new Set();
const activeKeywords = new Set();
let searchQuery = '';

const filterClear   = document.getElementById('filter-clear');
const searchInput   = document.getElementById('plugin-search');
const resultsCount  = document.getElementById('results-count');
const noResults     = document.getElementById('no-results');

function updateCards() {
  const q = searchQuery.toLowerCase();

  // sync keyword tag highlight
  document.querySelectorAll('#keyword-tags .plugin-tag').forEach(t =>
    t.classList.toggle('active', activeKeywords.has(t.textContent.trim()))
  );

  // sync type button highlight
  document.querySelectorAll('.type-btn').forEach(b =>
    b.classList.toggle('active', activeTypes.has(b.dataset.type))
  );

  let visible = 0;
  document.querySelectorAll('.plugin-card').forEach(card => {
    const types    = card.dataset.types.split(',').filter(Boolean);
    const keywords = card.dataset.keywords.split(',').filter(Boolean);
    const text     = card.textContent.toLowerCase();

    const matchesType    = activeTypes.size === 0    || types.some(t => activeTypes.has(t));
    const matchesKeyword = activeKeywords.size === 0 || keywords.some(k => activeKeywords.has(k));
    const matchesSearch  = q === '' || text.includes(q);
    const show = matchesType && matchesKeyword && matchesSearch;

    card.classList.toggle('hidden', !show);
    if (show) visible++;
  });

  const hasActiveFilter = activeTypes.size > 0 || activeKeywords.size > 0;
  filterClear.style.display = hasActiveFilter ? 'inline-block' : 'none';
  resultsCount.textContent = visible < TOTAL
    ? `Showing ${visible} of ${TOTAL} plugin${TOTAL !== 1 ? 's' : ''}`
    : `${TOTAL} plugin${TOTAL !== 1 ? 's' : ''}`;
  noResults.style.display = visible === 0 ? 'block' : 'none';
  document.getElementById('plugins-grid').style.display = visible === 0 ? 'none' : '';
}

// ── type buttons ──────────────────────────────────────────────────────────────
document.querySelectorAll('.type-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    const t = btn.dataset.type;
    activeTypes.has(t) ? activeTypes.delete(t) : activeTypes.add(t);
    updateCards();
  });
});

// ── keyword tags ──────────────────────────────────────────────────────────────
document.querySelectorAll('#keyword-tags .plugin-tag').forEach(tag => {
  tag.addEventListener('click', () => {
    const k = tag.textContent.trim();
    activeKeywords.has(k) ? activeKeywords.delete(k) : activeKeywords.add(k);
    updateCards();
  });
});

// ── clear button ──────────────────────────────────────────────────────────────
filterClear.addEventListener('click', () => {
  activeTypes.clear();
  activeKeywords.clear();
  updateCards();
});

// ── search ────────────────────────────────────────────────────────────────────
searchInput.addEventListener('input', () => { searchQuery = searchInput.value; updateCards(); });

// ── card install tabs (controlled by global tool tab) ─────────────────────────
function switchCardTabs(tool) {
  document.querySelectorAll('.plugin-card').forEach(card => {
    card.querySelectorAll('.card-tab-panel').forEach(p => p.classList.remove('active'));
    const panel = card.querySelector('[data-card-panel="' + tool + '"]');
    if (panel) panel.classList.add('active');
  });
}

// ── setup tabs ────────────────────────────────────────────────────────────────
document.querySelectorAll('#setup-tabs .tab-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('#setup-tabs .tab-btn').forEach(b => b.classList.remove('active'));
    document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
    btn.classList.add('active');
    document.getElementById('tab-' + btn.dataset.tab).classList.add('active');
    switchCardTabs(btn.dataset.tab);
  });
});

// ── init ──────────────────────────────────────────────────────────────────────
updateCards();
</script>
</body>
</html>
"""


# ── helpers ────────────────────────────────────────────────────────────────────

def read_frontmatter(md_path: Path) -> dict:
    try:
        text = md_path.read_text(encoding="utf-8")
        m = re.match(r"^---\n(.*?)\n---", text, re.DOTALL)
        return yaml.safe_load(m.group(1)) or {} if m else {}
    except OSError:
        return {}


def h1_title(md_path: Path) -> str | None:
    try:
        text = md_path.read_text(encoding="utf-8")
        m = re.search(r"^# (.+)", text, re.MULTILINE)
        return m.group(1).strip() if m else None
    except OSError:
        return None


def human_name(slug: str) -> str:
    return " ".join(p.capitalize() for p in slug.split("-"))


def pick_icon(name: str) -> str:
    name_lower = name.lower()
    for key in ICONS:
        if key in name_lower:
            return key
    return "default"


def discover_components(plugin_dir: Path) -> dict:
    """Auto-discover skills, agents, and hooks from a plugin directory."""
    skills = []
    if (plugin_dir / "skills").is_dir():
        for skill_dir in sorted((plugin_dir / "skills").iterdir()):
            skill_md = skill_dir / "SKILL.md"
            if skill_md.exists():
                fm = read_frontmatter(skill_md)
                skills.append(fm.get("name", skill_dir.name))

    agents = []
    if (plugin_dir / "agents").is_dir():
        for agent_md in sorted((plugin_dir / "agents").glob("*.md")):
            fm = read_frontmatter(agent_md)
            agents.append(fm.get("name", agent_md.stem))

    has_hooks = (plugin_dir / "hooks" / "hooks.json").exists()
    has_mcp   = (plugin_dir / ".mcp.json").exists()
    has_lsp   = (plugin_dir / ".lsp.json").exists()

    return {"skills": skills, "agents": agents, "has_hooks": has_hooks, "has_mcp": has_mcp, "has_lsp": has_lsp}


def component_badges_html(skill_slugs: list, agent_slugs: list, has_hooks: bool, has_mcp: bool, has_lsp: bool) -> str:
    badges = []
    if skill_slugs:
        badges.append('<span class="component-badge skills"><i class="fa-solid fa-wand-magic-sparkles"></i> Skills</span>')
    if agent_slugs:
        badges.append('<span class="component-badge agents"><i class="fa-solid fa-robot"></i> Agents</span>')
    if has_hooks:
        badges.append('<span class="component-badge hooks"><i class="fa-solid fa-bolt"></i> Hooks</span>')
    if has_mcp:
        badges.append('<span class="component-badge mcp"><i class="fa-solid fa-server"></i> MCP</span>')
    if has_lsp:
        badges.append('<span class="component-badge lsp"><i class="fa-solid fa-code"></i> LSP</span>')
    return "".join(badges)


def plugin_card(plugin: dict) -> str:
    icon = ICONS.get(plugin["icon_key"], DEFAULT_ICON)
    keywords_html = "".join(f'<span class="plugin-tag">{k}</span>' for k in plugin["keywords"])
    badges_html = component_badges_html(plugin["skill_slugs"], plugin["agent_slugs"], plugin["has_hooks"], plugin["has_mcp"], plugin["has_lsp"])

    types = []
    if plugin["skill_slugs"]: types.append("skills")
    if plugin["agent_slugs"]: types.append("agents")
    if plugin["has_hooks"]:   types.append("hooks")
    if plugin["has_mcp"]:     types.append("mcp")
    if plugin["has_lsp"]:     types.append("lsp")

    return (
        PLUGIN_CARD_TEMPLATE
        .replace("__DATA_TYPES__", ",".join(types))
        .replace("__DATA_KEYWORDS__", ",".join(plugin["keywords"]))
        .replace("__PLUGIN_ICON__", icon)
        .replace("__COMPONENT_BADGES__", badges_html)
        .replace("__INSTALL_SLUG__", plugin["install_slug"])
        .replace("__MARKETPLACE_NAME__", MARKETPLACE_NAME)
        .replace("__PLUGIN_TITLE__", plugin["title"])
        .replace("__PLUGIN_VERSION__", plugin["version"])
        .replace("__PLUGIN_DESC__", plugin["description"])
        .replace("__PLUGIN_KEYWORDS__", keywords_html)
    )


def build_html(plugins: list) -> str:
    plugin_cards_html = "\n".join(plugin_card(p) for p in plugins)
    seen = set()
    all_keywords = [k for p in plugins for k in p["keywords"] if not (k in seen or seen.add(k))]
    all_keywords_html = "".join(f'<span class="plugin-tag">{k}</span>' for k in all_keywords)
    return (
        TEMPLATE
        .replace("__GITHUB_REPO__", GITHUB_REPO)
        .replace("__MARKETPLACE_NAME__", MARKETPLACE_NAME)
        .replace("__ALL_KEYWORDS__", all_keywords_html)
        .replace("__PLUGIN_CARDS__", plugin_cards_html)
    )


# ── main ───────────────────────────────────────────────────────────────────────

manifest = json.loads(Path(".claude-plugin/marketplace.json").read_text(encoding="utf-8"))
plugins = []

for entry in manifest.get("plugins", []):
    install_slug = entry["name"]
    source = entry.get("source", "")

    # Only process local plugins (relative paths); skip external sources
    if not isinstance(source, str) or not source.startswith("./"):
        continue

    plugin_dir = Path(source)

    # Version from plugin.json
    plugin_json_path = plugin_dir / ".claude-plugin" / "plugin.json"
    try:
        plugin_json = json.loads(plugin_json_path.read_text(encoding="utf-8"))
        plugin_version = str(plugin_json.get("version", ""))
    except OSError:
        plugin_version = ""

    # Auto-discover components
    components = discover_components(plugin_dir)
    skill_slugs = components["skills"]
    agent_slugs = components["agents"]
    has_hooks   = components["has_hooks"]
    has_mcp     = components["has_mcp"]
    has_lsp     = components["has_lsp"]

    # Title: single skill h1 → agent name → human_name fallback
    title = None
    if len(skill_slugs) == 1:
        skill_md = plugin_dir / "skills" / skill_slugs[0] / "SKILL.md"
        title = h1_title(skill_md)
    elif len(agent_slugs) == 1:
        agent_md = next((plugin_dir / "agents").glob("*.md"), None)
        if agent_md:
            title = h1_title(agent_md)
    title = title or human_name(install_slug)

    plugins.append({
        "install_slug": install_slug,
        "title":        title,
        "description":  entry.get("description", ""),
        "version":      plugin_version,
        "keywords":     entry.get("keywords", []),
        "icon_key":     pick_icon(install_slug),
        "skill_slugs":  skill_slugs,
        "agent_slugs":  agent_slugs,
        "has_hooks":    has_hooks,
        "has_mcp":      has_mcp,
        "has_lsp":      has_lsp,
    })

out = Path("docs/index.html")
out.parent.mkdir(exist_ok=True)
out.write_text(build_html(plugins), encoding="utf-8")
print(f"Built {out} with {len(plugins)} plugin(s): {[p['install_slug'] for p in plugins]}")
