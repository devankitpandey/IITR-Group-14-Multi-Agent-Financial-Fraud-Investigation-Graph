# FraudShield AI — Data

> How raw datasets become clean, labelled, leakage-free training and evaluation data. Covers sources, the canonical schema, pre-processing, exploratory data analysis (EDA), feature engineering, splitting and the knowledge-base corpus for RAG.

---

## 1. Data Pipeline Overview

```mermaid
flowchart LR
    A[Raw datasets<br/>AMLworld · SAML-D · PaySim] --> B[1 · Load & map<br/>to canonical schema]
    B --> C[2 · Validate & clean]
    C --> D[3 · EDA]
    D --> E[4 · Sample by<br/>account neighbourhood]
    E --> F[5 · Inject scenarios<br/>+ look-alikes]
    F --> G[6 · Feature engineering<br/>tabular + graph]
    G --> H[7 · Entity + time split]
    H --> I[(Postgres / Parquet<br/>train · val · test)]
```

| Stage | Output | Location |
|---|---|---|
| Raw | Original files, untouched | `datasets/raw/<dataset>/` (git-ignored) |
| Interim | Canonical, cleaned Parquet + rejects + account labels | `datasets/interim/` |
| Processed | Features + labels + split flag | `datasets/processed/` and Postgres |
| Reports | EDA notebooks, data card, quality report | `notebooks/`, `docs/data/` |

Every run writes a manifest to `datasets/manifests/`: dataset name, file hash, row count, seed, config, code commit.
Stages Raw → Interim are implemented in `notebooks/00_data_init_preprocessing.ipynb`.

---

## 2. Data Sources

### 2.1 Transaction datasets

| Dataset | Role | Key columns (raw) | Label |
|---|---|---|---|
| **IBM AMLworld (HI-Small)** | Primary — training & evaluation | `Timestamp, From Bank, Account, To Bank, Account, Amount Received, Receiving Currency, Amount Paid, Payment Currency, Payment Format, Is Laundering` (note: **two** columns named `Account`) | `Is Laundering` + pattern file (`*_Patterns.txt`) |
| **SAML-D** | Typology diversity, false-positive tests | `Time, Date, Sender_account, Receiver_account, Amount, Payment_currency, Received_currency, Sender_bank_location, Receiver_bank_location, Payment_type, Is_laundering, Laundering_type` | `Is_laundering`, `Laundering_type` |
| **PaySim** | Transaction-only baseline | `step, type, amount, nameOrig, oldbalanceOrg, newbalanceOrig, nameDest, oldbalanceDest, newbalanceDest, isFraud, isFlaggedFraud` | `isFraud` |
| **AMLSim** | Custom scenarios, load tests | Generated accounts + transactions + alerts | Alert / SAR flags |

**Dataset quirks the loaders must handle**

| Dataset | Quirk | Handling |
|---|---|---|
| AMLworld | Duplicate `Account` header (Polars renames the 2nd to `Account_duplicated_0`, pandas to `Account.1`) | Pass explicit column names when reading |
| AMLworld | `Timestamp` is `YYYY/MM/DD HH:MM` (minute resolution, no timezone) | Parse with an explicit format |
| AMLworld | Bank IDs zero-padded in the pattern file (`012`) but not in the transaction file (`12`) | Strip leading zeros from bank IDs in both |
| AMLworld | `Bitcoin` appears as a currency (not ISO 4217) and as a payment format; amounts can be < 0.01 | Allow `BTC` explicitly; channel → `OTHER`; keep `amount` as float (see §3) |
| AMLworld | Not every laundering TX belongs to a pattern in `*_Patterns.txt` | Those keep `typology = null`; coverage is reported |
| SAML-D | No bank ID, only bank **location** | `src_bank`/`dst_bank` = location; accounts prefixed with `samld:` (see §3) |
| SAML-D | Date and time in separate columns; currencies as names (`UK pounds`, `Dirham`) | Combine into one timestamp; alias table → ISO codes |
| PaySim | No timestamp — `step` = hours since simulation start | `ts = PAYSIM_START_TS + step hours` (synthetic anchor date, configurable) |
| PaySim | No currency, no bank | Currency = INR (local mobile money, like a UPI wallet); banks null |
| PaySim | `isFlaggedFraud` and balance columns leak the label | Excluded at load time (see §5.5) |

### 2.2 Knowledge base (RAG)

FATF typology reports & red-flag indicators · FinCEN advisories · Egmont case studies · FIU-IND red-flag indicators & STR guidance · RBI KYC Master Direction · Wolfsberg guidance.

---

## 3. Canonical Schema

All datasets map to one schema so every downstream module works the same way.

| Column | Type | Description |
|---|---|---|
| `tx_id` | str | Unique ID. No source provides one → deterministic `blake2b` hash of the normalised key fields, prefixed per dataset (`aml_`, `saml_`, `pay_`); stable across runs and library versions |
| `ts` | timestamp (UTC) | Transaction time |
| `ts_local` | timestamp (IST) | Same instant in `Asia/Kolkata`; used for time-of-day features |
| `src_acct` | str | Sender account, namespaced to avoid collisions: AMLworld `<bank_id>:<account>`, SAML-D `samld:<account>`, PaySim `paysim:<account>` |
| `dst_acct` | str | Receiver account (same format) |
| `src_bank`, `dst_bank` | str \| null | Bank ID (AMLworld), bank location (SAML-D), null (PaySim) |
| `amount` | float64 | Amount **paid**, in source currency. Float, not `decimal(18,2)`: AMLworld BTC amounts below 0.01 would round to 0 |
| `currency` | str | ISO 4217 code, plus `BTC` as the only allowed non-ISO code |
| `amount_base` | decimal(18,2) | Amount converted to the base currency, **INR** (see Memory.md D-11) |
| `amount_received`, `currency_received` | float64 \| null, str \| null | Received side, where the source has it (for cross-currency checks) |
| `channel` | enum | `UPI, IMPS, NEFT, RTGS, CARD, WIRE, CASH, CHEQUE, ACH, OTHER` |
| `channel_raw` | str | Original payment type, kept for audit and for extending the channel map |
| `is_self` | bool | `src_acct == dst_acct` |
| `is_suspicious` | bool | Label |
| `typology` | str \| null | Pattern name (fan_out, cycle, pass_through…). For SAML-D also set on normal rows (look-alike type) |
| `scenario_id` | str \| null | Groups all TX of one injected/known pattern |
| `source_dataset` | str | `amlworld`, `samld`, `paysim`, `injected` |

```python
class CanonicalTx(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tx_id: str
    ts: datetime                      # UTC
    ts_local: datetime                # Asia/Kolkata
    src_acct: str
    dst_acct: str
    src_bank: str | None
    dst_bank: str | None
    amount: float = Field(gt=0)
    currency: str = Field(pattern=r"^[A-Z]{3}$")
    amount_base: float = Field(ge=0)  # INR, rounded to 2 dp
    amount_received: float | None
    currency_received: str | None
    channel: Channel
    channel_raw: str | None
    is_self: bool
    is_suspicious: bool
    typology: str | None = None
    scenario_id: str | None = None
    source_dataset: str
```

Row-by-row Pydantic validation is too slow for millions of rows: bulk checks are vectorised in Polars (§4.1) and
the model is applied to a random sample per dataset as a contract test.

**Mapping example (AMLworld):**

```python
COLS = ["timestamp", "from_bank", "from_account", "to_bank", "to_account", "amount_received",
        "receiving_currency", "amount_paid", "payment_currency", "payment_format", "is_laundering"]
raw = pl.read_csv(path, new_columns=COLS, infer_schema=False)   # explicit names: header has 2× "Account"

def norm_bank(c):                                               # "012" and "12" -> "12"
    s = pl.col(c).str.strip_chars().str.strip_chars_start("0")
    return pl.when(s == "").then(pl.lit("0")).otherwise(s)

df = raw.select(
    ts=pl.col("timestamp").str.strptime(pl.Datetime, "%Y/%m/%d %H:%M", strict=False),
    src_acct=pl.concat_str([norm_bank("from_bank"), pl.col("from_account")], separator=":"),
    dst_acct=pl.concat_str([norm_bank("to_bank"), pl.col("to_account")], separator=":"),
    amount=pl.col("amount_paid").cast(pl.Float64, strict=False),
    currency=pl.col("payment_currency").str.to_lowercase().replace_strict(CURRENCY_ALIASES, default=None),
    channel=pl.col("payment_format").str.to_lowercase().replace_strict(CHANNEL_MAP, default="OTHER"),
    is_suspicious=pl.col("is_laundering") == "1",
)
```

Unparseable values become `null` (`strict=False`) and are rejected with a reason in §4.1, never silently fixed.

---

## 4. Pre-processing

### 4.1 Validation (reject, don't silently fix)

| Check | Rule | Action |
|---|---|---|
| Schema | Required columns present, correct types | Fail the run |
| Nulls | No null in `ts, src_acct, dst_acct, amount, is_suspicious` | Move row to `rejects/` with reason |
| Amount | `> 0`, `amount_base` ≤ sanity cap (₹1 lakh crore) | Reject |
| Timestamp | Parseable, within dataset range | Reject |
| Currency | Maps (via alias table, e.g. `US Dollar` → `USD`) to a code in the FX table | Reject if unknown |
| Self-transfer | `src_acct == dst_acct` | Keep, flag `is_self` |
| Exact duplicates | Same `tx_id` (all key fields identical) | Drop, log count (incl. how many were suspicious) |
| Key duplicates | Same (src, dst, amount, ts) but other fields differ | **Keep** by default, log count — timestamps are minute-resolution, so genuine repeat payments are common. Dropping is a config option |

Each rejected row keeps the first failing reason. Reject rate (invalid rows; duplicates reported separately)
> 1% stops the pipeline for review. All datasets are validated before the gate is applied, so one run reports
every dataset's problems.

### 4.2 Cleaning & normalisation

- Timestamps: the source datasets have **no timezone**. Since FraudShield simulates Indian banks, naive
  timestamps are interpreted as **IST** wall-clock time → `ts_local` (IST) keeps the original clock time, and `ts`
  is that instant in UTC. This keeps hour-of-day features on the hours the data was generated with (interpreting
  them as UTC and converting would shift every hour by 5½ h)
- Currency → `amount_base` in **INR** using a fixed, versioned FX table (`FX_TO_INR`: 1 unit = x INR); PaySim has no currency and is treated as INR
- Channel names → canonical enum (`Reinvestment` → `OTHER`, `Credit Card` → `CARD`, `Bitcoin` → `OTHER`); unmapped values → `OTHER` and reported
- Account IDs → string, trimmed, namespaced (§3) to avoid collisions; AMLworld bank IDs stripped of leading zeros
- Sort by `ts`, then `tx_id` (stable order for time windows)

### 4.3 Labels

- AMLworld: parse `*_Patterns.txt` (`BEGIN LAUNDERING ATTEMPT - <TYPE>` … `END` blocks) → each block is one
  `scenario_id`, its header the `typology`. Pattern rows are mapped like transactions and joined on `tx_id`.
  Report coverage: share of laundering TX with a typology (not 100% — some laundering is not part of a pattern)
- SAML-D: use `Laundering_type`; normal typologies kept as look-alike labels
- Keep **account-level label**: account is suspicious if it took part (sender or receiver) in any suspicious TX
- Label fields live in a separate table/columns; never used as features

### 4.4 Privacy

- Public datasets are already anonymised; still run the same tokenisation path used in production so the code is tested
- No real customer data in dev or notebooks

---

## 5. Exploratory Data Analysis (EDA)

Run in `notebooks/01_eda_<dataset>.ipynb`; key findings copied to the data card.

### 5.1 Profile

| Question | How |
|---|---|
| Size & time span | Row count, unique accounts, min/max `ts` |
| Class balance | % suspicious TX and % suspicious accounts |
| Missing / invalid | Null %, reject reasons |
| Cardinality | Unique banks, currencies, channels |

```python
print(df.select(pl.len(), pl.col("src_acct").n_unique(), pl.col("ts").min(), pl.col("ts").max()))
print(df.group_by("is_suspicious").len().with_columns(pct=pl.col("len")/pl.col("len").sum()))
```

### 5.2 Distributions

- `amount_base`: histogram on **log scale**, by label — check structuring just below Indian reporting thresholds (e.g. ₹10 lakh)
- Amount round-number ratio (ends in 000) by label
- Transactions per account (heavy tail — check top 1%)
- Channel mix and currency mix by label
- Hour-of-day and day-of-week by label

### 5.3 Temporal behaviour

- Daily TX volume and suspicious rate over time (spot gaps or drift)
- Time between incoming and next outgoing TX per account (**dwell time**) — short dwell is a pass-through signal
- Burstiness: TX count per account per hour

### 5.4 Network structure

- In-degree / out-degree distribution (log-log)
- Fan-in / fan-out counts per account, by label
- Connected components size; share of suspicious TX inside largest component
- Count of cycles (≤ 5 hops) in a sample subgraph
- Typology breakdown: TX and accounts per pattern

```python
G = nx.from_pandas_edgelist(sample, "src_acct", "dst_acct", create_using=nx.DiGraph)
deg = pd.DataFrame({"in": dict(G.in_degree()), "out": dict(G.out_degree())})
```

### 5.5 Relationships & leakage checks

- Correlation of numeric features (drop near-duplicates, |r| > 0.95)
- Check any column that "knows" the label (e.g. `isFlaggedFraud` in PaySim, balance fields after fraud) → exclude
- Check **suspicious** accounts appearing in both train and test (must be zero after the split, §9). Normal accounts naturally appear in every time window — that is expected, not leakage

### 5.6 EDA outputs

- [ ] Data card (`docs/data/<dataset>_card.md`): source, licence, size, balance, known biases
- [ ] Top 10 findings that drive features
- [ ] List of excluded columns and why
- [ ] Chosen thresholds (pass-through window, structuring band)

---

## 6. Sampling

Full datasets are large; random row sampling breaks chains. Sample **by account neighbourhood**.

```python
seeds_pos = suspicious_accts.sample(n=300, seed=42)
seeds_neg = normal_accts.sample(n=700, seed=42)
keep = k_hop_neighbourhood(G, seeds_pos + seeds_neg, k=2, max_nodes=5000)
sample = df.filter(pl.col("src_acct").is_in(keep) & pl.col("dst_acct").is_in(keep))
```

| Use | Target size |
|---|---|
| Development / capstone | ~10k–50k TX, 500–2k accounts |
| Model training | Full HI-Small (time-split) |
| Load testing | AMLSim-generated, millions of TX |

Check after sampling: suspicious rate and typology mix stay close to the full dataset.

---

## 7. Scenario Injection

Adds controlled patterns with known ground truth for evaluation.

| Scenario | Rule | Parameters |
|---|---|---|
| **Rapid pass-through** | A→B→C→D, each hop forwards 85–99% within 1–24 h | hops 3–5, amount ₹2L–₹20L |
| **Circular flow** | A→B→C→A (or longer), returning 80–95% | length 3–5, span ≤ 7 days |
| **Spike** | Account sends/receives 5–20× its 30-day average | duration 1–3 days |
| **Look-alike: payroll** | One sender → many receivers, monthly, fixed amounts | Not suspicious |
| **Look-alike: marketplace payout** | Many in → one out (settlement) daily | Not suspicious |
| **Look-alike: refunds** | Reverse of a recent TX, same amount | Not suspicious |

```python
def inject_pass_through(rng, accounts, start_ts, hops=4, amount=980_000):
    path = rng.choice(accounts, hops + 1, replace=False)
    ts, amt, rows = start_ts, amount, []
    for a, b in zip(path, path[1:]):
        rows.append(tx(a, b, amt, ts, typology="pass_through"))
        ts += timedelta(hours=rng.uniform(1, 24)); amt *= rng.uniform(0.85, 0.99)
    return rows
```

- All injected TX share a `scenario_id`; `source_dataset = "injected"`
- Injected scenarios are created **separately for train and test** (different accounts, different time windows)

---

## 8. Feature Engineering

All features are computed **only from data before the transaction time** (point-in-time).

### 8.1 Transaction features

| Feature | Description |
|---|---|
| `log_amount` | log1p(amount_base) |
| `is_round` | Amount ends with 000 |
| `near_threshold` | Amount within 5% below a reporting threshold |
| `hour`, `dow`, `is_night` | Time-of-day / weekday |
| `channel`, `is_cross_border`, `is_cross_currency` | Categorical / flags |

### 8.2 Account behaviour (rolling windows: 1 h, 24 h, 7 d, 30 d)

| Feature | Description |
|---|---|
| `tx_count_w`, `amt_sum_w` | Count and sum sent/received |
| `amt_zscore_30d` | Amount vs account's 30-day mean/std |
| `new_counterparty` | First time sender → receiver |
| `new_cp_ratio_7d` | Share of new counterparties |
| `in_out_ratio_24h` | Outgoing ÷ incoming in 24 h |
| `dwell_time` | Time since last incoming TX |
| `account_age_days` | Days since first seen |

```python
feats = df.sort("ts").rolling(index_column="ts", period="24h", group_by="src_acct", closed="left").agg(
    tx_count_24h=pl.len(), amt_sum_24h=pl.col("amount_base").sum())
```
`closed="left"` excludes the current transaction → no leakage.

### 8.3 Graph features (from nightly job, as of previous day)

| Feature | Description |
|---|---|
| `in_degree_7d`, `out_degree_7d` | Unique counterparties |
| `pagerank` | Importance in the network |
| `community_id`, `community_risk` | Louvain community and its suspicious share (train labels only) |
| `pass_through_flag` | Part of a ≥ 3-hop forward chain in last 24 h |
| `in_cycle` | Part of a cycle ≤ 5 hops |
| `mule_score` | Combined graph risk score |

### 8.4 Encoding & scaling

- Categoricals: native LightGBM categorical handling
- No scaling needed for trees; standardise only for Isolation Forest
- Missing values (new accounts): leave as NaN for LightGBM; add `is_new_account` flag

---

## 9. Splitting

| Rule | Why |
|---|---|
| **Time-based**: train = first 70% of time, val = next 15%, test = last 15% | Mimics production; no future data in training |
| **Entity-disjoint (suspicious accounts)**: test scenarios whose accounts were suspicious in train are excluded from test evaluation; injected test scenarios use fresh accounts | Model must generalise, not memorise known bad accounts. Normal accounts may appear in all splits |
| Same split for all systems compared | Fair evaluation |
| Graph features for test computed only from data before test start | No leakage through the graph |
| Community risk uses train labels only | Avoid label leakage |

```python
t1, t2 = df["ts"].quantile(0.70), df["ts"].quantile(0.85)
df = df.with_columns(split=pl.when(pl.col("ts") < t1).then("train")
                            .when(pl.col("ts") < t2).then("val").otherwise("test"))
```

```python
train_bad = set(acct_labels(df.filter(split == "train")).filter("is_suspicious_acct")["acct"])
leaky = df.filter((pl.col("split") == "test") & pl.col("scenario_id").is_not_null()
                  & (pl.col("src_acct").is_in(train_bad) | pl.col("dst_acct").is_in(train_bad)))["scenario_id"].unique()
df = df.with_columns(eval_exclude=pl.col("scenario_id").is_in(leaky))   # kept for graph context, not scored
```

Post-split checks: label rate per split · overlap of suspicious accounts between train and scored test = 0 · typology coverage in each split · share of test scenarios excluded (report it; a high share means the split point should move).

---

## 10. Data Quality Monitoring

Same checks run on every new batch in production.

| Check | Threshold | Action |
|---|---|---|
| Row count vs expected | ± 30% | Alert |
| Reject rate | > 1% | Block batch |
| Null rate per column | > 0.5% | Alert |
| Feature drift (PSI) | > 0.2 | Alert, review model |
| Label rate change | > 2× | Alert |
| Duplicate `tx_id` | > 0 | Block batch |

Tools: Pydantic (row validation), Pandera or custom checks (frame-level), Evidently (drift).

---

## 11. Knowledge-Base Preparation (RAG)

| Step | Detail |
|---|---|
| Collect | Download public PDFs/HTML; record URL, publisher, year, licence in `datasets/kb/manifest.yaml` |
| Extract | PDF → text (PyMuPDF / `unstructured`); keep headings and page numbers |
| Clean | Remove headers/footers, page numbers, broken hyphenation |
| Chunk | By heading, 500–800 tokens, 100-token overlap |
| Metadata | `doc_id, section, page, source, year, typology_tags[]` |
| Embed | `bge-m3` → pgvector; build `tsvector` for keyword search |
| Test set | 50+ questions with the correct `doc_id#section` → measure Recall@5, MRR |

```yaml
# datasets/kb/manifest.yaml
- doc_id: fatf_pml_2018
  title: Professional Money Laundering
  publisher: FATF
  year: 2018
  url: https://www.fatf-gafi.org/...
  tags: [layering, pass_through, mule]
```

---

## 12. Folder Layout

```
datasets/
├── raw/            amlworld/  samld/  paysim/        # untouched, git-ignored
├── interim/        <dataset>_canonical.parquet  <dataset>_account_labels.parquet  rejects/
├── processed/      features_*.parquet  splits.parquet
├── scenarios/      injected_train.parquet  injected_test.parquet  config.yaml
├── kb/             manifest.yaml  docs/  chunks.parquet
└── manifests/      run_<timestamp>.json

src/fraudshield/data/
├── loaders/        amlworld.py  samld.py  paysim.py
├── canonical.py    validate.py  clean.py
├── sample.py       inject.py   split.py
└── features/       tx.py  account.py  graph.py

notebooks/          00_data_init_preprocessing.ipynb  01_eda_amlworld.ipynb  02_eda_samld.ipynb  03_feature_checks.ipynb
```

---

## 13. Checklist

- [ ] Raw files downloaded, hashes recorded
- [ ] Loaders map each dataset to canonical schema
- [ ] Validation + reject report generated
- [ ] EDA notebooks + data cards written
- [ ] Neighbourhood sample created; label rate verified
- [ ] Scenarios injected separately for train and test
- [ ] Features computed point-in-time; leakage checks pass
- [ ] Time + entity split created; suspicious-account overlap (train vs scored test) = 0
- [ ] KB chunked, embedded, retrieval test set built
- [ ] Manifest saved for the run
