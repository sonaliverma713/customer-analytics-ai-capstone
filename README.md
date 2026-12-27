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
