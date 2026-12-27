# Customer Analytics & AI Care Desk

## Project Overview

This capstone project focuses on developing an end-to-end customer analytics and AI-powered customer care system using Python, SQL, Machine Learning and Retrieval-Augmented Generation (RAG).

The project aims to analyze customer data, predict customer churn and develop an intelligent customer care assistant.

## Project Components

### Part A – Data Ingestion and Cleaning
- Data ingestion from CSV files and mock APIs.
- Data validation and cleaning.
- Missing value handling and imputation.
- Data quality documentation.

### Part B – Relational Database
- SQLite database implementation.
- Creation of five relational tables.
- Primary and foreign key constraints.
- SQL queries and data reconciliation.

### Part C – Statistical Analysis
- Exploratory Data Analysis (EDA).
- Descriptive statistics and outlier detection.
- Central Limit Theorem.
- Hypothesis testing and confidence intervals.

### Part D – Machine Learning
- Customer churn prediction.
- Feature engineering and preprocessing.
- Machine learning model comparison.
- Cross-validation and threshold optimization.
- Model evaluation and leakage detection.

### Part E – RAG and AI Care Assistant
- Structured information extraction.
- Semantic search and document retrieval.
- Embedding-based similarity.
- AI guardrails and rate limiting.
- Streamlit application development.

## Technology Stack
- Python
- Pandas and NumPy
- Scikit-learn
- SciPy
- SQLite
- Google Colab
- GitHub
- Streamlit
- Sentence Transformers

## Project Structure
The repository is organized into five major project components, with separate notebooks, scripts, outputs and documentation.

## Project Objective
To develop a reproducible customer analytics pipeline that combines data engineering, statistical analysis, predictive modelling and AI-based customer support.

## Status
Completed

# Airtel Care and Retention Desk
## Customer Churn Prediction and Evidence-Grounded Care Assistant

### Project Overview

This project develops an end-to-end customer analytics and AI solution for Airtel Care. It combines data ingestion and cleaning, relational database engineering, statistical analysis, machine learning-based churn prediction, and a grounded AI assistant for customer-care information.

The project aims to:
- Improve data quality and reliability.
- Analyse customer support and service performance.
- Identify subscribers at risk of churn.
- Estimate the financial value of retention outreach.
- Extract structured information from customer-care content.
- Retrieve relevant evidence and provide grounded responses.
- Combine customer analytics with an interactive care assistant.

---

# Part A — Data Ingestion, Validation and Cleaning

### A-1. Three audit findings that could distort the churn model

Three important audit findings are missing tenure values, missing monthly charges, and billing mismatches. The audit identified 90 missing tenure values and 60 missing monthly charge values, which could distort customer-level patterns and introduce bias if handled incorrectly. In addition, 90 billing mismatches indicate that the recorded billed amount does not agree with tenure multiplied by monthly charges, potentially affecting revenue-related features. These issues were addressed through controlled imputation and mismatch flags rather than silently changing the original billing totals.

Other important findings included 30 exact duplicate rows, 20 remaining duplicate subscriber keys, 18 unparseable signup dates, and 7 unknown plan IDs.

### A-2. Imputation trade-off

I selected the **plan-level median** to impute missing `monthly_charges_inr` values because monthly charges differ across subscription plans. The measured MAE was approximately ₹50 for plan-level median imputation, compared with ₹186.90 for global median and ₹194.23 for global mean imputation.

Using global median instead would increase the average imputation error by approximately ₹136.90 per subscriber, while global mean would increase it by approximately ₹144.23 per subscriber. Plan-level median is therefore more suitable because it preserves differences in pricing across plans. A global median could be preferable if plan-level observations were too sparse or if all plans had very similar charge distributions.

### Part A — Data Quality Summary

The final cleaned datasets contain:

| Dataset | Clean rows |
|---|---:|
| Subscribers | 2,388 |
| Tickets | 3,568 |
| Monthly usage | 14,328 |

Additional cleaning results:

- 30 exact duplicate subscriber rows removed.
- 20 stale duplicate subscriber keys removed.
- 12 subscriber records rejected due to invalid plan references.
- 14 ticket records rejected due to orphan subscribers.
- 72 monthly usage records rejected due to orphan subscribers.
- 98 total rejected records.
- 96 tenure values imputed.
- 68 monthly charge values imputed.
- 25 support-call values imputed.
- 70 billing mismatches flagged.
- 18 invalid signup dates flagged.
- 331 churned subscribers retained in the cleaned dataset.
- 1,059 subscribers have autopay enabled.

The cleaning pipeline was executed twice, and both SHA-256 hashes matched, demonstrating reproducibility.

---

# Part B — Relational Database and SQL Analysis

### B-1. SQL, pandas and DuckDB trade-off

The project uses SQLite as the relational database layer, pandas for analytical transformations, and DuckDB for independent query reconciliation.

For a nightly workload involving approximately 100 million rows, I would prefer **DuckDB for analytical queries**, provided the data is available in a suitable analytical format and the workload is primarily read-heavy. DuckDB is designed for analytical processing and can execute complex aggregations and window operations efficiently. SQLite remains useful for lightweight transactional storage and enforcing relational constraints, while pandas is convenient for in-memory data manipulation but can become constrained by available memory.

The measured execution times for `q07` and `q08` were recorded in `outputs/engine_comparison.csv`:

| Query | SQLite time (seconds) | pandas time (seconds) | DuckDB time (seconds) |
|---|---:|---:|---:|
| q07 | [Insert measured SQLite value] | [Insert measured pandas value] | [Insert measured DuckDB value] |
| q08 | [Insert measured SQLite value] | [Insert measured pandas value] | [Insert measured DuckDB value] |

These measurements were obtained on a relatively small dataset, so they should not be treated as a benchmark for 100 million rows.

The `q05` set-operation results were:

- `UNION ALL`: 1,501 records.
- `UNION`: 1,261 distinct records.
- `INTERSECT`: 240 records.
- `BILLING ONLY`: 642 records.

`UNION ALL` preserves duplicate subscriber IDs, whereas `UNION` removes duplicates. `UNION ALL` is appropriate when every occurrence matters, while `UNION` is appropriate when the objective is to identify unique subscribers.

### B-2. Database constraints and the errors they prevented

The database constraints prevented the following invalid operations:

1. **Foreign key — unknown plan:** Prevented inserting a subscriber with plan ID `P99`, which does not exist in the plans table. Without this constraint, subscribers could reference invalid plans, causing incorrect plan-level reporting.

2. **Primary key — duplicate subscriber ID:** Prevented inserting another subscriber with ID `S0001`. Without the primary key, duplicate customer records could lead to incorrect subscriber counts and duplicated analytical results.

3. **Unique constraint — duplicate phone:** Prevented reusing an existing phone number. Without this constraint, multiple subscriber records could be associated with the same phone number, creating customer identity and communication problems.

4. **NOT NULL — missing subscriber name:** Prevented inserting a subscriber without a name. Without this constraint, incomplete customer records could enter the system and affect reporting and customer-care operations.

5. **Foreign key — unknown ticket subscriber:** Prevented inserting a ticket for subscriber `S9999`, which does not exist. Without this constraint, orphan tickets could not be reliably associated with customers.

The default-value test also confirmed that a subscriber inserted without explicit values received `country = India` and `support_calls_30d = 0`.

### Part B — Database and Query Results

The database contains five relational tables:

- `plans`
- `subscribers`
- `agents`
- `tickets`
- `monthly_usage`

The database row counts are:

| Table | Rows |
|---|---:|
| plans | 8 |
| subscribers | 2,388 |
| agents | 30 |
| tickets | 3,568 |
| monthly_usage | 14,328 |

All six SQL-to-analytical reconciliation checks matched. The SQL queries use filtering, joins, aggregation, set operations, CTEs, ranking functions, lag operations and rolling averages.

The feature table generated by `q09_features` contains 2,388 subscriber records and is used as the input to Part D.

---

# Part C — Statistical Evidence and Hypothesis Testing

### C-1. Hypothesis testing

All five hypothesis tests were conducted at a significance level of α = 0.05.

**T1 — One-sample t-test**

- H0: The population mean ticket resolution time is 24 hours.
- H1: The population mean ticket resolution time is different from 24 hours.
- Reason: A one-sample t-test is appropriate because one sample mean is compared with a fixed benchmark.
- Result: t = 7.30, p < 0.001.
- Decision: Reject H0.

The average resolution time is approximately 26.07 hours, which is significantly different from the 24-hour benchmark.

**T2 — Independent two-sample t-test**

- H0: Weekday and weekend tickets have equal mean resolution times.
- H1: Weekday and weekend tickets have different mean resolution times.
- Reason: An independent two-sample t-test is appropriate because weekday and weekend tickets are separate groups.
- Result: t = -1.34, p = 0.180.
- Decision: Fail to reject H0.

There is insufficient statistical evidence to conclude that average ticket resolution time differs between weekdays and weekends.

**T3 — Paired t-test**

- H0: The mean difference between hours before and after is zero.
- H1: The mean difference is not zero.
- Reason: A paired t-test is appropriate because the before-and-after measurements belong to the same 30 agents.
- Result: t = 4.82, p < 0.001.
- Decision: Reject H0.

There is a statistically significant difference between the before-and-after measurements for the agents.

**T4 — One-way ANOVA**

- H0: Mean ticket resolution times are equal across Bengaluru, Delhi, Hyderabad and Mumbai.
- H1: At least one city's mean resolution time is different.
- Reason: One-way ANOVA is appropriate because the means of four independent groups are being compared.
- Result: F = 12.38, between-groups df = 3, p < 0.000001.
- Decision: Reject H0.

Ticket resolution performance differs significantly across the four metro cities.

**T5 — Chi-square test of independence**

- H0: City and support channel are independent.
- H1: City and support channel are associated.
- Reason: A chi-square test of independence is appropriate because both variables are categorical.
- Result: χ² = 42.39, df = 6, p < 0.00001.
- Decision: Reject H0.

The support-channel distribution differs significantly across the four metro cities.

### C-2. Sample size and statistical trade-off

The simulation compared sample sizes of 40 and 160 tickets under two true population means.

| True mean | Sample size | Measured rejection rate |
|---|---:|---:|
| 24 hours | 40 | 0.0685 |
| 28 hours | 40 | 0.2600 |
| 24 hours | 160 | 0.0555 |
| 28 hours | 160 | 0.8915 |

When the true mean is 24 hours, the measured Type I error rate is 6.85% for a sample size of 40 and 5.55% for a sample size of 160.

When the true mean is 28 hours, the statistical power is 26% for 40 tickets and 89.15% for 160 tickets.

Increasing the sample size from 40 to 160 requires reviewing 120 additional tickets per study. However, this significantly improves the ability to detect a meaningful difference from the 24-hour benchmark.

### C-3. Chart interpretation

**1. City-wise Average Resolution Time — Bar Chart**

- Audience: Customer-care operations managers.
- Message: Hyderabad has the highest average resolution time at approximately 30.12 hours, compared with Bengaluru at 23.55 hours, Delhi at 25.84 hours and Mumbai at 25.83 hours.
- Justification: A bar chart is suitable for comparing average resolution times across multiple cities and identifying locations that require operational attention.

**2. Ticket Resolution Time Distribution — Histogram**

- Audience: Support managers and workforce-planning teams.
- Message: The mean resolution time is approximately 26.07 hours, while the median is 21.9 hours and skewness is approximately 2.06, indicating a positively skewed distribution.
- Justification: A histogram shows the distribution and spread of resolution times and helps identify unusually long-running tickets.

**3. Feature Correlation — Heatmap**

- Audience: Data analytics and machine-learning teams.
- Message: The heatmap visualises pairwise correlations among the numerical subscriber features, helping identify relationships and potentially redundant inputs.
- Justification: A heatmap is appropriate because it provides a compact visual representation of correlation strengths and directions. The correlation matrix is useful during feature analysis before model training.

### C-4. Outlier detection trade-off

I selected the **IQR 1.5 rule** for identifying unusually slow tickets for manual review.

| Outlier detection method | Tickets flagged |
|---|---:|
| IQR 1.0 | 254 |
| IQR 1.5 | 160 |
| IQR 3.0 | 34 |
| Z-score 3 | 64 |

The IQR 1.0 rule is more sensitive and flags 254 tickets, which increases manual review workload and may include moderately slow tickets.

The IQR 3.0 rule flags only 34 tickets. This reduces workload but may miss 126 tickets compared with the IQR 1.5 rule.

The IQR 1.5 rule provides a reasonable balance between identifying unusual resolution times and keeping the review workload manageable.

### Part C — Additional Statistical Findings

The descriptive analysis of closed tickets produced:

| Metric | Value |
|---|---:|
| Closed tickets | 3,492 |
| Mean resolution time | 26.07 hours |
| Median resolution time | 21.90 hours |
| Sample standard deviation | 16.71 |
| Population standard deviation | 16.70 |
| Skewness | 2.06 |
| First quartile | 14.90 |
| Third quartile | 32.90 |

The 95% confidence intervals for the four metro cities were:

| City | Sample size | Lower limit | Upper limit |
|---|---:|---:|---:|
| Bengaluru | 602 | 22.35 | 24.74 |
| Delhi | 651 | 24.49 | 27.20 |
| Hyderabad | 397 | 28.19 | 32.06 |
| Mumbai | 571 | 24.57 | 27.10 |

---

# Part D — Churn Prediction, Leakage Detection and Retention Strategy

### D-1. Model comparison and selection

Sixteen machine-learning models were evaluated using five-fold stratified cross-validation.

Logistic regression achieved the highest mean cross-validation ROC-AUC of approximately **0.879**, followed by gradient boosting with a learning rate of 0.1 at approximately **0.871**.

Logistic regression was selected as the primary model because it provides strong predictive performance while remaining relatively simple and interpretable. Its coefficients also help explain how the input features influence churn predictions.

### D-2. Data leakage analysis

The leakage analysis evaluated nine numerical candidate features and two potential leakage variables.

The following two variables were flagged:

| Feature | Single-feature ROC-AUC | Flagged |
|---|---:|---|
| retention_offer_declined | 0.923 | Yes |
| cancellation_reason | 1.000 | Yes |

These variables can reveal information that becomes available after a retention or cancellation event. Including them in a predictive model could make the model appear much more accurate than it would be in a real-world prediction scenario.

The clean logistic regression model achieved a test ROC-AUC of approximately 0.861, while the model containing leakage variables achieved 1.000.

The leakage variables were therefore excluded from all subsequent modelling tasks.

### D-3. Handling class imbalance

The dataset contains 2,388 subscribers, of whom 331 churned. This represents a churn rate of approximately 13.9%.

Three strategies were evaluated:

| Strategy | Accuracy | Precision | Recall | F1-score | ROC-AUC |
|---|---:|---:|---:|---:|---:|
| No correction | 0.8870 | 0.6765 | 0.3485 | 0.4600 | 0.8607 |
| Class-weight balanced | 0.7929 | 0.3759 | 0.7576 | 0.5025 | 0.8612 |
| SMOTE | 0.7887 | 0.3684 | 0.7424 | 0.4925 | 0.8581 |

Class-weight balancing achieved the highest F1-score and significantly improved recall compared with the uncorrected model.

The trade-off is lower precision, which means more non-churning subscribers may receive retention outreach. For a retention use case, improving recall can be valuable because failing to identify a customer who is about to churn may result in lost revenue.

SMOTE also improved recall but did not outperform class weighting in this experiment.

### D-4. Business threshold and customer risk segmentation

The outreach threshold was selected using the financial value of contacting a subscriber.

The business assumptions were:

- Contacting a subscriber costs ₹500.
- 35% of contacted churners are successfully retained.
- Each retained subscriber is worth ₹4,800.

The net-value formula is:

`Net Value = TP × 0.35 × ₹4,800 − (TP + FP) × ₹500`

The threshold of **0.30** generated the highest estimated net value of **₹27,660**.

The F1-optimal threshold was 0.20, which generated an estimated net value of ₹26,460. Therefore, the 0.30 threshold was selected because it maximised the estimated financial value rather than simply maximising the F1-score.

Out-of-fold churn predictions were then generated for all 2,388 subscribers, ensuring that each subscriber was scored by a model that had not been trained on that subscriber.

The out-of-fold ROC-AUC was approximately 0.873.

| Risk band | Subscribers | Actual churn rate |
|---|---:|---:|
| High | 351 | 56.41% |
| Medium | 267 | 19.10% |
| Low | 1,770 | 4.63% |

This segmentation gives the care team a practical way to prioritise retention activities. High-risk subscribers should receive priority attention, while medium-risk subscribers can be monitored and approached with appropriate retention offers.

---

# Part E — Grounded AI Care Assistant and Integration

### E-1. Structured extraction and output validation

The extraction workflow was designed to convert customer-care content into structured JSON records.

A strict JSON validation process was used to ensure that generated records followed the required output format. Invalid records were rejected rather than silently repaired.

The retry strategy was evaluated across three attempts:

| Attempt | Accepted records | Rejected records |
|---|---:|---:|
| Attempt 1 | 230 | 70 |
| Attempt 2 | 293 | 7 |
| Attempt 3 | 293 | 7 |

The prompt length increased with each attempt, as additional feedback was supplied to improve output compliance.

The final result contained **293 accepted records and 7 rejected records**. The accepted records achieved an agreement score of at least 0.99.

The cleaning process reduced the total text from 30,747 characters to 28,469 characters, representing a reduction of approximately 7.41%.

The workflow used strict JSON parsing without automatic repair. This is important because silently fixing malformed model output could introduce incorrect information into downstream analytics.

**Trade-off:** Strict validation may reject some records that could potentially be repaired, but it improves reliability and prevents malformed or ambiguous data from entering the system.

### E-2. Retrieval-Augmented Generation and retrieval evaluation

The retrieval component was developed to provide evidence-grounded responses from customer-care documents.

Two chunking strategies were evaluated:

- Article-based chunking generated 16 chunks.
- Window-based chunking generated 44 chunks.

A stable hash-based embedding and ranking approach was used to retrieve relevant content consistently without depending on an external embedding service.

A retrieval evaluation grid containing 24 rows was created to compare retrieval configurations. The selected configuration was recorded in `rag_choice.json`.

Prompt ablation was also performed to understand the effect of prompt instructions on the assistant's responses.

The retrieval workflow follows these steps:

1. Load the source care documents.
2. Split the content into chunks.
3. Generate deterministic hash-based embeddings.
4. Rank chunks according to query relevance.
5. Retrieve relevant evidence.
6. Pass the retrieved context to the response-generation stage.
7. Produce an answer grounded in the available content.

**Trade-off:** Smaller chunks can improve the precision of retrieved information but may lose surrounding context. Larger or overlapping windows preserve more context but can introduce irrelevant information and increase retrieval costs.

### E-3. Guardrails and input safety

The assistant includes input guardrails to prevent unsuitable or malformed user inputs from reaching the response-generation workflow.

The validation checks include:

- Empty input detection.
- Input-length restrictions.
- Keyword-based checks.
- Repeated-character detection.
- Rule-adherence checks.
- Rate limiting.

The rate limiter allows a maximum of 10 calls within 60 seconds.

These controls help protect the application against invalid inputs, repetitive requests and excessive usage.

**Trade-off:** Strict guardrails improve application reliability and reduce misuse, but overly restrictive validation can reject legitimate customer questions. Therefore, guardrail rules should balance safety with usability.

### E-4. Streamlit application and testing

A Streamlit application was developed to provide an interactive interface for the care assistant.

The application brings together the retrieval and response workflow in a user-friendly interface.

Streamlit AppTest was used to test the application programmatically. The purpose was to validate the interface and its behaviour without relying only on manual testing.

The application testing covers the basic interface workflow, input handling and expected application behaviour.

### E-5. Integration of customer extraction and churn analytics

The final integration combines the 293 accepted structured extraction records with the churn analytics developed in Part D.

This creates a combined customer-care workflow in which structured care information and subscriber churn risk can be considered together.

The churn model provides subscriber-level risk probabilities and risk bands, while the extraction and retrieval components provide structured information and relevant supporting evidence.

The integrated solution can support the following workflow:

1. Identify subscribers with elevated churn probabilities.
2. Retrieve relevant customer-care information.
3. Use structured extracted records as supporting information.
4. Present evidence-grounded responses through the care assistant.
5. Help care teams prioritise customer engagement and retention activities.

The assistant is intended to support care representatives rather than replace human decision-making. Its responses should remain grounded in retrieved information, and important customer-retention decisions should be reviewed by authorised staff.

---

# Trade-off Ledger

| Decision | Selected approach | Alternative considered | Reason for selection | Main trade-off |
|---|---|---|---|---|
| Missing monthly charges | Plan-level median | Global mean / global median | Lower measured MAE of approximately ₹50 | Requires sufficient observations within each plan |
| Duplicate records | Exact and stale-key deduplication | Keeping all rows | Prevents duplicate subscriber records | Some duplicate records are discarded |
| Database design | SQLite with relational constraints | Unconstrained flat files | Strong integrity and reproducible queries | Less suitable than analytical engines for very large analytical workloads |
| Analytical engine | DuckDB for large analytical workloads | SQLite / pandas | Better fit for analytical processing | Requires a suitable analytical data workflow |
| Slow-ticket detection | IQR 1.5 | IQR 1.0 / IQR 3.0 | Balanced review workload | Some borderline outliers may not be flagged |
| Churn model | Logistic regression | Gradient boosting and other models | Best measured mean cross-validation ROC-AUC | May not capture every nonlinear relationship |
| Leakage prevention | Exclude post-outcome leakage features | Include all available columns | Produces a more realistic predictive evaluation | Test AUC is lower but more trustworthy |
| Class imbalance | Class-weight balancing | No correction / SMOTE | Highest measured F1-score | Lower precision and more potential false-positive outreach |
| Outreach threshold | 0.30 | F1-optimal 0.20 | Highest estimated net financial value | Some additional churners may not be contacted |
| Structured extraction | Strict JSON validation | Automatic output repair | Prevents malformed records from entering the pipeline | A small number of records remain rejected |
| Retrieval | Selected chunking and hash-based ranking configuration | Alternative chunking configurations | Deterministic retrieval and reproducible evaluation | Chunk size affects precision and context |
| Application safety | Guardrails and rate limiting | Unrestricted input | Improves reliability and controls usage | Some legitimate inputs may be rejected |

---

# Final Decision Memo

## Subject: Recommended Customer Retention and Evidence-Grounded Care Solution

### Executive Summary

The project demonstrates how customer data engineering, statistical analysis, machine learning and generative AI can be combined to improve customer-care operations.

The data-cleaning pipeline produced reliable subscriber, ticket and monthly-usage datasets. Database constraints and SQL-to-pandas/DuckDB reconciliation checks established a consistent relational layer.

Statistical analysis identified significant differences in ticket resolution times across cities and showed that Hyderabad had the highest average resolution time among the four metro cities, at approximately 30.12 hours.

The churn analysis identified a meaningful group of subscribers at elevated risk. Logistic regression achieved a mean cross-validation ROC-AUC of approximately 0.879, and the leakage checks prevented post-outcome information from artificially inflating predictive performance.

The selected outreach threshold of 0.30 generated the highest estimated net value of ₹27,660 under the specified business assumptions. The out-of-fold risk segmentation also showed a clear separation between High-, Medium- and Low-risk subscribers.

The AI care assistant adds structured extraction, retrieval-grounded responses, validation and application guardrails to the analytical workflow.

### Key Findings

1. The cleaned subscriber dataset contains 2,388 records and 331 churned subscribers.
2. The cleaning process is reproducible, with matching SHA-256 hashes across repeated runs.
3. All six SQL reconciliation checks matched.
4. Average ticket resolution time is approximately 26.07 hours.
5. Hyderabad has the highest average resolution time among the four metro cities.
6. Logistic regression achieved a mean cross-validation ROC-AUC of approximately 0.879.
7. Two leakage features were identified and excluded from the final churn model.
8. Class weighting improved churn recall to approximately 0.758.
9. An outreach threshold of 0.30 maximised estimated net value at ₹27,660.
10. The extraction workflow produced 293 accepted structured records, with seven rejected records.
11. The retrieval and guardrail components provide a reproducible foundation for an evidence-grounded customer-care assistant.

### Recommendations

- Prioritise High-risk subscribers for retention outreach.
- Use the selected 0.30 probability threshold as the initial business operating point, subject to monitoring and validation on future data.
- Review the 160 tickets flagged by the IQR 1.5 rule to identify recurring operational problems.
- Investigate Hyderabad's higher average ticket resolution time.
- Continue monitoring false positives and missed churners as new customer data becomes available.
- Maintain strict validation of extracted JSON records.
- Keep the AI assistant grounded in retrieved evidence and retain human review for important customer-care decisions.

### Limitations

The churn model was evaluated on the available dataset and split. Its performance may change when applied to new customer populations or future periods.

The financial value estimate depends on the assumed outreach cost, retention success rate and value of a retained subscriber. These assumptions should be updated using actual business results.

The retrieval system uses deterministic hash-based embeddings rather than a trained semantic embedding model. Consequently, semantic retrieval quality may be limited compared with a more advanced embedding model.

The AI assistant is designed as a support tool and should not be treated as an independent authority for customer or financial decisions.

### Final Conclusion

The Airtel Care and Retention Desk project demonstrates an end-to-end approach to transforming raw customer data into actionable business insights.

By combining reliable data engineering, statistical evidence, leakage-aware churn prediction, financial threshold optimisation and an evidence-grounded AI assistant, the proposed solution can help customer-care teams identify at-risk subscribers, prioritise outreach and access relevant supporting information.

The recommended approach is to deploy the churn model and care assistant as decision-support tools, monitor their performance continuously, and refine the system using real operational feedback.

---

# Project Structure

```text
customer-analytics-ai-capstone/
│
├── part_a/
│   ├── data/
│   │   └── clean/
│   ├── outputs/
│   ├── part_a_ingest.py
│   ├── part_a_clean.py
│   └── schema_check.py
│
├── part_b/
│   ├── outputs/
│   ├── schema.sql
│   ├── build_db.py
│   ├── queries.sql
│   ├── run_queries.py
│   └── part_b_reconcile.py
│
├── part_c/
│   ├── outputs/
│   └── part_c_stats.py
│
├── part_d/
│   ├── outputs/
│   └── part_d_model.py
│
├── part_e/
│   ├── outputs/
│   └── [Part E implementation files]
│
├── tests/
│   └── test_charts.py
│
├── charts.py
├── pytest.ini
├── requirements.txt
├── .gitignore
└── README.md
```

# How to Run

Run the project from the repository root. The commands below assume that the implementation files are stored in their respective part folders.

```bash
# 1. Install dependencies
python -m pip install -r requirements.txt

# 2. Run Part A
python part_a/part_a_ingest.py
python part_a/schema_check.py
python part_a/part_a_clean.py

# 3. Run Part B
python part_b/build_db.py
python part_b/run_queries.py
python part_b/part_b_reconcile.py

# 4. Run Part C
python part_c/part_c_stats.py

# 5. Run chart tests
pytest -q tests/test_charts.py

# 6. Run Part D
python part_d/part_d_model.py

# 7. Run Part E
# Run the Part E extraction, retrieval, guardrail and application
# scripts using the filenames provided in the Part E implementation.
```

**Note:** The commands should match the actual file locations in the final repository. The Part E command names should be replaced with the actual script names if those scripts are stored separately.

# Reproducibility and Security

- Random seeds are fixed wherever specified in the assignment.
- Data-cleaning output is checked using SHA-256 hashes.
- Model preprocessing is fitted on training data only.
- SMOTE is applied only to scaled training data.
- Churn probabilities are generated using out-of-fold predictions.
- Leakage variables are excluded from the final churn model.
- API credentials are read from environment variables.
- No private API keys or `.env` files should be committed.
- Generated output files and evaluation reports are retained for reproducibility.
- No rendered chart images are committed; chart functions return matplotlib figures and are tested programmatically.

# Repository

GitHub: https://github.com/sonaliverma713/customer-analytics-ai-capstone
