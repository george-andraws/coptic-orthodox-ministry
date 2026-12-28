---
name: exact-scripture-speaker-ledger
description: Create and verify a byte-exact Scripture speaker ledger from Markdown block quotations. Use when Scripture quotation lines need speaker roles, offsets, coverage checks, and a machine-verifiable JSON artifact.
version: 1.0.0
license: CC-BY-4.0
---

# Exact Scripture Speaker Ledger

- Identify the Scripture blocks or exact source ranges before selecting lines. A blockquote marker alone does not distinguish Scripture from a Father's quotation, a callout or editorial prose. If the source does not identify its Scripture reliably, report the ambiguity before claiming complete coverage.
- Read those ranges as UTF-8 bytes. Select nonempty lines beginning with `>`; remove the marker, at most one following ASCII space and the physical line ending. Preserve all remaining bytes. Use zero-based, half-open UTF-8 offsets within the extracted line. Concatenated spans must reproduce the exact extracted bytes.
- Declare the allowed role IDs. Treat prophetic discourse as the prophet by default and reserve `narrative` for genuine third-person framing. Split explicit speaker transitions, including carrier formulas and embedded quotations; preserve uncertain boundaries as uncertainties. The textual speaker ledger does not decide casting or authorize a voice change.
- Record a stable relative source ID (not basename alone), 1-based Markdown line number, raw-source SHA-256, counts and verification results in one JSON artifact.
- Re-read all source files after generation and compare the ordered `(line_number, text)` list against the ledger. Verify permitted role IDs, exact concatenation, offset adjacency, and total coverage before reporting the artifact SHA-256.
- For cross-edition reading assembly, distinguish source verse labels from target content references; verify the actual target translation, not a generic numbering surrogate. Preserve indivisible multi-subject source verses once, label their correspondence composite or partial, and disclose unavoidable clause-order differences instead of inventing a one-to-one alignment.
- Validate requested endpoints against the adopted edition while preserving the original requested endpoint in the audit; never fabricate a tail from another edition's verse divisions. Count coverage from the complete source inventory so both unassigned and duplicate verses fail verification.
- When an electronic Scripture chapter itself has missing labels or merged clauses, inspect the publisher's separately hosted addition or canticle and an independent opened witness before repairing. Preserve exact source verse labels and wording, distinguish content-based target crosswalks from printed coordinates, and disclose reordered units. For Brenton Daniel, keep the adopted 5:30 / 6:29 boundary separate from witnesses using 5:31 / 6:28; the standalone Prayer of Azarias can supply Song wording absent from a continuous Daniel 3 page. Verify both the unrepaired source inventory and the repaired composite, and never certify a composite as a verbatim single-source chapter.

Keep the ledger source-neutral: do not include local absolute paths, account identifiers, or private repository metadata.

## Split passages

When splitting a guide across scenes or chapters, freeze the original hash first and compare both the ordered verse-ID/payload records and the exact concatenated nonempty blockquote payload bytes across successors. A heading ending in a lettered verse can conceal the next half-verse inside its Scripture block; relocate that continuation without duplicating it or inventing a second verse marker, and preserve the original intervening space explicitly.
