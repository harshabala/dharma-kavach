# B-SMILE case (news-only edition)

The first real test case for dharma-kavach (plan workstream 1). It turns the owner's citizen audit of Bengaluru's
B-SMILE elevated corridors (Rev. 2, 10 October 2026) into a public-document case with a hand-written answer key.

## What is here

- `documents/`: nine short excerpts from public news reports (Deccan Herald, The News Minute, Urban Acres, Asianet
  Newsable), 2023 to 2026. Each file names its source, date and URL. They are short quotations kept for testing; the
  full articles are at the URLs. Do not paste full articles in here.
- `answer_key.json`: 23 entities, 9 relationships, 9 amounts, 7 contradictions (4 genuine, 3 that a good tool should
  *not* raise as high severity), 2 entity-resolution cases, and a map from the audit's 16 red flags to the documents
  that support them. Every item quotes an exact passage, and `test_answer_key_quotes_are_exact_slices` checks this.
- `scoring.py`: runs ingest and extraction through the API and compares the result with the key.

## The contradictions it must find

| Id | Between | What |
|---|---|---|
| C1 | d05, d06 | "awarded tenders for nine projects" vs "had not issued letters of acceptance". The owner's audit made this same mistake in Rev. 1. |
| C2 | d06, d07 | Rs 3,198 crore vs ₹3,060.57 crore for the same nine projects |
| C3 | d04, d05 | PPP model vs EPC model (who pays) |
| C4 | d03, d04 | BSMILE expanded as "Smart Infrastructure" vs "Suburban Mobility Infrastructure" |

C5 to C7 are differences that should *not* be raised as high severity: eight tender documents covering nine flyovers,
rounding (₹18,204 vs ₹18,000 crore), and a 27 vs 28 km proposal.

## Running it

```bash
cd apps/api && uv run pytest tests/test_case_bsmile.py -q -s
```

`-s` prints the score. `test_bsmile_meets_targets` is a strict xfail until extraction meets the targets in
`scoring.TARGETS`. When it starts passing, pytest reports XPASS and fails: remove the marker then.

## Baseline, 2026-11-23

Everything is zero. Nine documents went in; the pattern extractor found 0 entities, 0 claims and 0 contradictions,
because its seven sentence patterns ("X is a director of Y", "X owns Y" and so on) never occur in real news. The
guard rail holds: 0 unverified spans. A self-test confirms that the scorer does count entities it is given, so the
zero is real.

## Second edition

Twelve of the audit's 16 flags rest on the project reports and tenders, which OpenCity hosts at data.opencity.in
behind a human-verification check. The owner can download them in a browser; add page-range excerpts (with page
numbers) as `documents/d10…`, and extend the key, especially for flags 4 to 15 (UHPFRC costs, copied DPR text,
round-number totals, land shares, traffic counts and toll terms).

## Care

These are risk indicators from public documents, not findings of wrongdoing against any person or firm. A shared
name is a link, not proof. Keep it that way in any output built on this case.
