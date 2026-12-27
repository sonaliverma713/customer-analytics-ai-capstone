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

Project implementation in progress.



## Part B — Relational Layer and SQL Answers

### B-1. Engine trade-off and set operations

For the measured dataset, pandas was the fastest for both q07 and q08, taking 0.000092 and 0.000119 seconds respectively. SQLite took 0.013330 seconds for q07 and 0.054805 seconds for q08, while DuckDB took 0.057529 and 0.044110 seconds.

For a nightly job involving 100 million rows, I would prefer DuckDB because it is designed for analytical workloads and can execute large-scale queries efficiently. However, these timings were measured on a small dataset and do not prove performance at 100 million rows. A representative-scale benchmark would be necessary.

In q05, UNION ALL returned 1,501 records, while UNION returned 1,261 distinct records. UNION ALL retains duplicates and is appropriate when every occurrence matters. UNION removes duplicates and is appropriate when unique subscriber IDs are required.

### B-2. Database constraint tests

1. **fk_unknown_plan:** Prevented a subscriber from referencing a nonexistent plan (P99). Without this constraint, invalid plan information could be stored.
2. **pk_duplicate:** Prevented duplicate subscriber ID S0001. Without it, conflicting records could exist for the same subscriber.
3. **unique_phone:** Prevented reuse of an existing phone number, avoiding ambiguous phone-based identification.
4. **not_null_name:** Prevented insertion of a subscriber without a name, ensuring essential customer information is present.
5. **fk_unknown_subscriber:** Prevented a ticket from referencing nonexistent subscriber S9999, avoiding orphan ticket records.



## Part A — Data Cleaning and Quality Audit

### A-1. Three most impactful data-quality findings

The audit identified 30 exact duplicate rows and 20 additional duplicate-key rows, which could cause the same subscriber to be counted more than once and distort churn statistics. Another major finding was 90 billing-total mismatches, which could introduce incorrect financial information and misleading relationships between monthly charges and churn. The raw data also contained 13 distinct contract values, although only three valid contract categories were expected, creating inconsistent categorical information. If left untreated, these issues could reduce the reliability of the churn model and lead to misleading predictions.

### A-2. Imputation strategy trade-off

I selected plan-median imputation for missing monthly charges because subscribers within the same plan are more likely to have similar charges. In the experiment, plan-median imputation achieved an MAE of ₹50.00, compared with ₹186.90 for global-median and ₹194.23 for global-mean imputation. Choosing global median instead would have increased the average absolute error by ₹136.90 per subscriber, while global mean would have increased it by ₹144.23. Global-median imputation could be more suitable when the plan ID is unavailable or a plan has too few reliable records to calculate a meaningful plan-specific median.

## Part C — Statistical Evidence

### C-1. Hypothesis Testing

**T1 — One-sample t-test**
- H0: Mean ticket resolution time is 24 hours.
- H1: Mean ticket resolution time is different from 24 hours.
- A one-sample t-test is appropriate because one sample mean is compared against a fixed benchmark.
- Result: t = 7.30, p < 0.001. Reject H0.
- Business interpretation: Average resolution time is approximately 26.07 hours, significantly different from the 24-hour target.

**T2 — Independent two-sample t-test**
- H0: Weekday and weekend tickets have equal mean resolution times.
- H1: Their mean resolution times are different.
- An independent two-sample t-test is appropriate because weekday and weekend tickets are two independent groups.
- Result: t = -1.34, p = 0.180. Fail to reject H0.
- Business interpretation: There is insufficient evidence of a difference in average resolution time between weekdays and weekends.

**T3 — Paired t-test**
- H0: The mean before-and-after resolution time difference is zero.
- H1: The mean difference is not zero.
- A paired t-test is appropriate because the observations are matched for the same 30 agents.
- Result: t = 4.82, p < 0.001. Reject H0.
- Business interpretation: There is a statistically significant change in resolution time between the before and after measurements.

**T4 — One-way ANOVA**
- H0: Mean resolution times are equal across Bengaluru, Delhi, Hyderabad and Mumbai.
- H1: At least one city's mean is different.
- One-way ANOVA is appropriate because four independent city groups are being compared.
- Result: F = 12.38, df = 3, p < 0.000001. Reject H0.
- Business interpretation: Ticket resolution performance differs significantly across the four cities.

**T5 — Chi-square test of independence**
- H0: Ticket channel and city are independent.
- H1: Ticket channel and city are associated.
- A chi-square test is appropriate because both variables are categorical.
- Result: Chi-square = 42.39, df = 6, p < 0.00001. Reject H0.
- Business interpretation: The distribution of support channels differs significantly across the four cities.

### C-2. Sample Size and Statistical Trade-off

| True mean | Sample size | Rejection rate |
|---|---:|---:|
| 24 hours | 40 | 0.0685 |
| 28 hours | 40 | 0.2600 |
| 24 hours | 160 | 0.0555 |
| 28 hours | 160 | 0.8915 |

At the null mean of 24 hours, the measured Type I error rates are 6.85% for 40 observations and 5.55% for 160 observations.

When the true mean is 28 hours, statistical power increases from 26% to 89.15% when the sample size increases from 40 to 160.

This requires reviewing 120 additional tickets per study. The additional workload substantially improves the ability to detect a meaningful difference from the 24-hour target.

### C-3. Chart Interpretation

**1. City-wise Average Resolution Time — Bar Chart**

- Audience: Care operations managers.
- Message: Hyderabad has the highest average resolution time at approximately 30.12 hours, compared with Bengaluru (23.55), Delhi (25.84) and Mumbai (25.83).
- Justification: A bar chart makes it easy to compare average resolution times across cities and identify locations requiring attention.

**2. Distribution of Ticket Resolution Time — Histogram**

- Audience: Support managers and workforce planning teams.
- Message: Mean resolution time is approximately 26.07 hours, while the median is 21.9 hours and skewness is approximately 2.06, indicating a positively skewed distribution.
- Justification: A histogram shows the distribution and spread of resolution times and helps identify unusually long-running tickets.

**3. Feature Correlation — Heatmap**

- Audience: Data analytics and machine learning teams.
- Message: The correlation heatmap highlights relationships between numerical subscriber features and helps identify potentially redundant variables.
- Justification: A heatmap provides a compact visual representation of pairwise correlations.

### C-4. Outlier Detection Trade-off

I would select the IQR 1.5 rule for identifying unusually slow tickets for manual review.

| Rule | Tickets flagged |
|---|---:|
| IQR 1.0 | 254 |
| IQR 1.5 | 160 |
| IQR 3.0 | 34 |
| Z-score 3 | 64 |

The IQR 1.0 rule flags 254 tickets, increasing manual review workload and potentially including moderately slow tickets.

The IQR 3.0 rule flags only 34 tickets, reducing workload but potentially missing 126 tickets compared with the IQR 1.5 rule.

The IQR 1.5 rule flags 160 tickets and provides a reasonable balance between identifying unusually slow tickets and keeping the review workload manageable.

## Part D — Churn Model, Leakage Check and Outreach Threshold

### D-1. Model Performance

Logistic regression achieved the highest mean cross-validation ROC-AUC of approximately 0.879 among the 16 evaluated models. Gradient boosting with a learning rate of 0.1 achieved approximately 0.871.

Logistic regression provides a good balance between predictive performance, simplicity and interpretability, making it a suitable baseline model for churn prediction.

### D-2. Data Leakage Analysis

The leakage scan identified two features with strong relationships to the churn target:

- `retention_offer_declined`: AUC = 0.923
- `cancellation_reason`: AUC = 1.000

These variables contain information that may only become available after a retention or cancellation event. Including them would result in misleadingly high predictive performance.

The clean logistic regression achieved a test ROC-AUC of 0.861, whereas the model containing leakage features achieved 1.000. Therefore, the leakage features were excluded from subsequent model training.

### D-3. Class Imbalance

The dataset contains 2,388 subscribers, including 331 churners, representing a churn rate of approximately 13.9%.

Three approaches were evaluated:

| Strategy | Accuracy | Precision | Recall | F1 | ROC-AUC |
|---|---:|---:|---:|---:|---:|
| No correction | 0.8870 | 0.6765 | 0.3485 | 0.4600 | 0.8607 |
| Class-weight balanced | 0.7929 | 0.3759 | 0.7576 | 0.5025 | 0.8612 |
| SMOTE | 0.7887 | 0.3684 | 0.7424 | 0.4925 | 0.8581 |

Class weighting achieved the highest F1-score and improved churn detection compared with the uncorrected model. However, it also reduced precision, meaning more non-churning subscribers may be contacted.

### D-4. Outreach Threshold Selection

The business value calculation is:

Net value = TP × 0.35 × ₹4,800 − (TP + FP) × ₹500.

The threshold of 0.30 produced the maximum estimated net value of ₹27,660.

Although the F1-optimal threshold was 0.20, its estimated net value was ₹26,460. Therefore, 0.30 was selected because it maximized business value under the given cost assumptions.

### D-5. Subscriber Risk Segmentation

Out-of-fold predictions were generated for all 2,388 subscribers to avoid scoring a subscriber with a model trained on that same subscriber.

The out-of-fold ROC-AUC was approximately 0.873.

| Risk band | Subscribers | Actual churn rate |
|---|---:|---:|
| High | 351 | 56.41% |
| Medium | 267 | 19.10% |
| Low | 1,770 | 4.63% |

The High-risk group has a substantially higher observed churn rate than the Low-risk group. This segmentation can help the care team prioritize retention outreach and allocate resources effectively.


# Part E – Airtel Care and Retention Desk

This part builds and evaluates a grounded customer-care assistant and a churn-aware ticket prioritization system.

## E-1. Validated Ticket Extraction

Implemented structured ticket extraction using a shared JSON contract, strict parsing, validation and retry feedback.

- 300 tickets evaluated.
- 293 accepted and 7 rejected with two attempts.
- Mean attempts: 1.2333.
- Prompt cleaning reduced characters from 30,747 to 28,469 (7.41%).
- Issue-type agreement: 100%.

Outputs: `part_e/outputs/extraction_tradeoff.csv`, `extraction_results.csv`, `prompt_cleaning.json`, `extraction_quality.json`.

## E-2. Grounded Retrieval

Implemented article-based and window-based retrieval using hash embeddings and similarity thresholds.

- Evaluated 24 retrieval configurations over 40 questions.
- Selected article retrieval with k=3 and threshold=0.30.
- Article hit-at-1: 0.70.
- Window hit-at-1: 0.7333.
- The six-rule prompt reduced hallucinations and injection compliance to zero in the evaluated tests.

Outputs: `rag_grid.csv`, `rag_choice.json`, `prompt_ablation.csv`.

## E-3. Guard Rails

Implemented input validation for empty messages, long inputs, blocked instruction-injection phrases and repeated characters.

- Guard tests passed: 14/14.
- Implemented a rate limiter allowing up to 10 calls in a 60-second window.

Outputs: `guard_results.csv`, `rate_limit_results.csv`.

## E-4. Care Console

Built an offline Streamlit care console integrating input guards, grounded retrieval, response status messages and session-based question history.

- Automated application tests passed: 5/5.
- No external API key or hosted model is required.

Application: `part_e/app.py`.

## E-5. Churn-Aware Priority Queue

Combined validated ticket extraction with subscriber churn predictions to generate urgency-only and risk-aware priority queues.

Key results:

| Metric | Result |
|---|---:|
| Base churn rate | 13.86% |
| Urgency-only distinct subscribers | 25 |
| Urgency-only churn rate | 12.00% |
| Risk-aware distinct subscribers | 23 |
| Risk-aware churn rate | 60.87% |
| Risk-aware lift | 4.39x |
| Low-risk tickets in urgency-only queue | 16 |

The measured low-risk ticket count is 16, while the supplied acceptance target was 17. The actual result is retained without manually changing the data.

Outputs: `priority_queue.csv`, `queue_evaluation.json`.

## Limitations and Risks

- The project uses synthetic data, so results may differ from real customer behaviour.
- The mock language model is a stand-in and does not represent production LLM performance.
- Hash embeddings are a lightweight stand-in for semantic embedding models and may not capture nuanced meaning.


---

## GitHub Repository

**Project Source Code and Documentation:**

[ AIRTEL CARE AND RETENTION DESK – GitHub Repository ](https://github.com/sonaliverma713/customer-analytics-ai-capstone)

