# P43 — Package Note (Fiverr-ready)

**Gig title:** I will build your data dictionary and metadata catalogue — every table and column defined, owned, PII-flagged, with lineage

**What the client gets:** a complete catalogue of their warehouse or
database, not another report: every table, view and column extracted
from the database's own metadata (so it cannot drift from the real
schema); each column enriched with a plain-English business
definition, an accountable owner, a freshness/SLA, a sensitivity flag
(Internal / Confidential / PII) and its source system; an
undocumented-column report — columns nobody can explain, named plainly
as a fix list instead of hidden; a PII register showing exactly which
columns hold personal data (including report views that republish it);
a lineage map from source file to report, as data and as a diagram;
coverage numbers (definition %, owner %) as live Excel formulas that
move as gaps are fixed; and a run-book so their team can re-run the
catalogue after every schema change. Delivered as a GitHub repo they
can re-run themselves.

**Honest note (in the repo, stated plainly):** this is a sample
delivery on synthetic data — Attock Wholesale Mart, a fictional
wholesale business, 90 days, 753 sale lines, a 10-table + 3-view star
schema. The skill and the method are real, the business is not. The
sample proves the detection works: 106 columns catalogued, 101 defined
(95.3%), 99 with an owner (93.4%), 6 PII columns found, 20 lineage
edges documented — and 3 planted legacy fields (5 column instances)
flagged UNDOCUMENTED rather than papered over, because a catalogue
that claims 100% on day one is lying. Warehouse revenue in the sample
is PKR 19,693,357 and ties exactly across raw, fact and report view.

## Tiers (Hashir's band)

| Tier | Price | Delivery | Includes |
|---|---|---|---|
| Basic | $20 | 2 days | Catalogue of one database (up to ~15 tables): extracted inventory + column dictionary (definition, type, keys) as Excel workbook + CSV, with definition-coverage number |
| Standard | $65 | 4 days | Everything in Basic + owner and freshness/SLA per column, sensitivity/PII register, undocumented-column fix list, lineage map (data + diagram), 3-page PDF catalogue report, and data-quality checks as code |
| Premium | $140 | 6 days | Everything in Standard + a worked run on the client's own warehouse with the catalogue rebuilt from their schema, gap-fix workshop notes (what to define, drop or restrict first), the run-book (method.md + PDF) so their team can re-run it, and 1 revision round |

**What's NOT included:** building or redesigning the warehouse itself
(that is a separate modelling service); data profiling (null rates,
distinct counts, value ranges — a separate pack); access-control
changes in the client's systems (the PII register tells them what to
restrict; applying it is their IT step); cataloguing systems the
client cannot give read access to (each extra system is scoped
separately).

**Delivery time note:** counts from the day the client shares read
access (or a schema dump) plus one person who can answer "what does
this column mean?" for the undocumented list — not from order
placement. A catalogue with nobody to confirm definitions still ships,
with the unconfirmed columns flagged UNDOCUMENTED, exactly as the
sample shows.

**Proof this service works:** this repo's SAMPLE — 13 objects and 106
columns extracted live from SQLite metadata and independently
re-verified column by column; coverage 95.3% defined / 93.4% owned
with every gap named; 6 PII columns including one hiding in a report
view; 20 lineage edges; a workbook whose live formulas were
recalculated in LibreOffice with zero error values; and a full
verification suite passing.
