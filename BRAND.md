# Dharma Kavach — Brand & Copy Guidelines

Dharma Kavach is a forensic, evidence-first investigative intelligence platform designed for anti-corruption researchers, investigative journalists, and legal teams. Every statement in the system is backed by immutable, cryptographic citations.

The brand voice must reflect this responsibility: **deterministic, rigorous, calm, and unambiguous**.

---

## 1. Tone Framework

| Surface | Tone | Core Rules |
|---|---|---|
| **Buttons & Action Triggers** | **Plain Speech** | Active imperative verbs. 1–3 words. No punctuation. No marketing buzzwords. |
| **Error Messages** | **Plain Speech** | State what happened, the cause (if known), and the specific next step. Never apologize. |
| **Empty States** | **Forensic Voice** | State what belongs in the view and provide the single action needed to populate it. |
| **Loading States** | **Forensic Voice** | Active continuous participle (`…ing…`) describing the exact analytical phase. |
| **Technical Metadata** | **Ledger Monospace** | Strict formatting for PAN, CIN, DIN, SHA-256 hashes, timestamps, and currency. |

---

## 2. Mechanics & Typography Rules

1. **Capitalization**:
   - **Title Case**: Page titles and modal headings (*"Forensic Wealth Reconciliation"*, *"Relational Knowledge Graph"*).
   - **Sentence case**: Buttons, form labels, table column headers, helper text, and notifications (*"Open dossier"*, *"Extract assertions"*, *"Citation coverage"*).
   - **All Caps**: Restricted to acronyms and regulatory identifiers: `PAN`, `CIN`, `DIN`, `SHA-256`, `API`, `URL`, `JSON`, `BFS`, `CSP`.
2. **Punctuation**:
   - **No exclamation marks** anywhere in the product UI.
   - **No trailing periods** on buttons, column titles, or short status badges.
   - **Complete sentences** must have a period for errors, tooltips, and empty-state guidance.
   - Use standard hyphens for compound modifiers (*"evidence-backed"*), en-dashes for ranges (*"2020–2024"*), and em-dashes for qualifying breaks (*"—"*).
3. **Currency & Numerics**:
   - Use the Indian Rupee symbol (`₹`).
   - Format large values with standard Indian unit conventions (*"₹12.00 Cr"* or *"₹45.00 Lakh"*).
   - Preserve raw integer paise/rupees in technical detail views.
   - Monospace font is reserved exclusively for numbers, hashes, timestamps, and identifiers.

---

## 3. Component Microcopy Standards

### A. Buttons & Controls
Always lead with a strong, unambiguous verb:

| Bad / Avoid | Good / Preferred | Context |
|---|---|---|
| *"Submit"* / *"OK"* | `"Open Dossier"` | Creating or entering an investigation |
| *"AI Extract"* / *"Magic Run"* | `"Extract Assertions"` | Deterministic claim extraction |
| *"Upload"* | `"Ingest Document"` | File and URL intake |
| *"Merge"* | `"Merge into [Target]"` | Entity deduplication |
| *"Download"* | `"Export Court Dossier"` | HTML/Print report generation |
| *"Refresh"* | `"Refresh Graph"` | Network topology reload |

### B. Error Messages
Follow the 3-part formula:
1. **What happened**
2. **Why** (if helpful)
3. **What to do next**

| Anti-Pattern | Dharma Kavach Standard |
|---|---|
| *"Error: Save failed."* | `"Could not open dossier. Check server connection and try again."` |
| *"Oops! Something went wrong."* | `"Extraction failed. Verify documents contain readable text and re-extract."` |
| *"Please enter a valid URL."* | `"Invalid URL. Enter an absolute HTTP or HTTPS address."` |
| *"Server error 500."* | `"API unreachable. Verify the FastAPI backend is running on port 8000."` |
| *"Upload failed."* | `"Upload failed. Verify file format (PDF, TXT, JSON) and size, then try again."` |

### C. Empty States
Every empty state must clearly explain what will appear once data is present, followed by the immediate call to action:

| Surface | Copy Standard |
|---|---|
| **Dossier Index** | *"No active investigative dossiers. Enter a title above to begin."* |
| **Evidence Tab** | *"No documents stored yet. Upload a PDF, text, or JSON file above."* |
| **Claims List** | *"No claims extracted yet. Ingest documents and click Extract Assertions."* |
| **Knowledge Graph** | *"No relational connections mapped yet. Run extraction to discover relationships."* |
| **Timeline** | *"No timeline events recorded yet. Run extraction on dated evidence to build the timeline."* |
| **Contradictions** | *"No contradictory assertions found across ingested documents."* |
| **Wealth Ledger** | *"Select an audit target above to reconcile declared assets with documented transactions."* |
| **Entity Resolution** | *"No pending duplicate candidate pairs detected."* |
| **Dossier Report** | *"Click Generate Report to compile and verify all evidence citations."* |

### D. Loading States
Use present continuous participles with an ellipsis (`…`):
- `"Loading investigation workspace…"`
- `"Ingesting document and computing SHA-256 hash…"`
- `"Extracting deterministic entities and assertions…"`
- `"Loading graph topology…"`
- `"Scanning for conflicting assertions…"`
- `"Computing forensic wealth ledger…"`
- `"Compiling report and verifying citations…"`

---

## 4. Lexicon & Terminology Guide

| Forbidden / Discouraged | Required Lexicon | Rationale |
|---|---|---|
| *"Project"* / *"Folder"* | **Investigation** / **Dossier** | Emphasizes legal/journalistic investigative context. |
| *"Fact"* (unverified) | **Assertion** / **Claim** | Nothing is fact until verified and grounded by evidence. |
| *"AI summary"* | **Deterministic extraction** | The engine executes regex and rule-based parsing without hallucination. |
| *"Proof"* | **Evidence span** / **Citation** | Grounded text spans cited with character offsets and document hashes. |
| *"Guilty"* / *"Fraud"* | **Unreconciled residual** / **Contradiction** | The software identifies structural discrepancies; investigators draw legal conclusions. |
| *"Please"* | *(Omit)* | Redundant in technical interfaces; clarity conveys respect. |
