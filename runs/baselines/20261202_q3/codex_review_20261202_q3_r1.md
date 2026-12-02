**R1 verdict: `ACCEPTED_WITH_LIMITS`** for commit `1110aa5e73a43c8f5c0437ea49bcae8e8ce3d370`. All four R0 corrections are present in the committed deliverables.

| Check | Verified result |
|---|---|
| Verifier | **7/7 PASS**, zero anomalies, exit `0`. |
| Fixed-timestamp rebuild | Exit `0` with `B20261202_FIXED_NOW=2026-12-02T20:30:00+08:00` and **0 dirty files**. |
| One-byte tamper | Changed one byte in a data value in `valuation_scenarios_20261202.csv`. V05 and V07 flagged the CSV and the verifier exited `1`. Restoring the original bytes returned **7/7 PASS**, exit `0`. |
| Commit scope | `git show --stat` listed **8 changed files**, all under `runs/baselines/20261202_q3/`. The detached worktree ended clean. |

- **双环传动 (`SZ:002472`)** — The health-check CSV, valuation scenario, and report describe Q3 deducted net profit as **+6.50% YoY growth**. The erroneous `转正` wording was removed.
- **金力永磁 (`SZ:300748`)** — The health-check CSV and report distinguish Q3 revenue growth of **+56.31%** from Q3 deducted net profit growth of **+45.35%**, versus **+58.93%** for 9M.
- **鼎智科技 (`BJ:920593`)** — The health-check CSV and report scope the P4 attribution to **9M revenue and cost growth**. The report states that the drivers of Q3 deducted net profit growth were not separately disclosed. The financial CSV’s `shares_note` cites the **consolidated balance sheet on P14**.
- **天准科技 (`SH:688003`)** — The report and health-check CSV explicitly label the **35.01亿元** in 9M new orders as tax-inclusive (`含税金额`).

**Limits.** The detached worktree contained no original PDFs. R1 checked the corrected wording and citations against the R0 record and committed data. The verifier’s PDF coverage check uses inventory records. Market prices, FX rates, and post-quarter notices were outside this re-audit. A separate one-byte change to the CSV header also returned `1`, via an uncaught `KeyError`.

No files were permanently modified. GitHub #53 and Doubao CLI were untouched.