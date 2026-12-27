
import json
import numpy as np
import pandas as pd
from scipy import stats
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "part_c" / "outputs"
OUT.mkdir(parents=True, exist_ok=True)

tickets = pd.read_csv(ROOT / "part_a/data/clean/tickets.csv")
agents = pd.read_csv(ROOT / "data/agents.csv")

tickets["created_at"] = pd.to_datetime(tickets["created_at"])
closed = tickets[tickets["resolution_hours"].notna()].copy()
x = closed["resolution_hours"].astype(float)
values = x.to_numpy()
population_mean = x.mean()
population_sd = x.std(ddof=0)

# 1. Descriptive statistics
descriptives = {
    "n": len(x), "mean": x.mean(), "median": x.median(),
    "std_sample": x.std(ddof=1), "std_population": x.std(ddof=0),
    "skew": x.skew(), "q1": x.quantile(.25), "q3": x.quantile(.75)
}
pd.DataFrame(list(descriptives.items()), columns=["metric","value"]).to_csv(
    OUT / "descriptives.csv", index=False
)

q1, q3 = x.quantile(.25), x.quantile(.75)
iqr = q3-q1
outliers = [
    {"method":"IQR","parameter":k,"count":int((x > q3+k*iqr).sum())}
    for k in [1.0,1.5,3.0]
]
outliers.append({
    "method":"z_score","parameter":3,
    "count":int((np.abs((x-population_mean)/population_sd)>3).sum())
})
pd.DataFrame(outliers).to_csv(OUT/"outliers.csv",index=False)

# 2. Sampling comparison
def city_tvd(sample):
    a = sample["city"].value_counts(normalize=True)
    b = closed["city"].value_counts(normalize=True)
    return .5 * a.sub(b,fill_value=0).abs().sum()

samples = {
    "srs": closed.sample(400,random_state=7),
    "stratified": closed.groupby("city",group_keys=False).sample(
        frac=400/len(closed),random_state=7
    ),
    "convenience": closed.sort_values(["city","ticket_id"]).head(400)
}
sampling = []
for name,sample in samples.items():
    sampling.append({
        "method":name,"n":len(sample),
        "mean_error":abs(sample["resolution_hours"].mean()-population_mean),
        "city_tvd":city_tvd(sample)
    })
pd.DataFrame(sampling).to_csv(OUT/"sampling.csv",index=False)

rng=np.random.default_rng(42)
means=np.array([rng.choice(values,size=50,replace=True).mean() for _ in range(500)])
clt={
    "empirical_sd_of_means":float(means.std(ddof=1)),
    "theoretical_se":float(population_sd/np.sqrt(50)),
    "ratio":float(means.std(ddof=1)/(population_sd/np.sqrt(50))),
    "skew_of_means":float(pd.Series(means).skew()),
    "skew_of_population":float(x.skew())
}
(OUT/"clt.json").write_text(json.dumps(clt,indent=2))

# 3. Five hypothesis tests
results=[]

def add(test_id,description,statistic,df,p):
    results.append({
        "test_id":test_id,"description":description,
        "statistic":statistic,"df":df,"p_value":p,
        "decision":"reject_H0" if p<.05 else "fail_to_reject_H0"
    })

# T1: one-sample t-test
t1=(x.mean()-24)/(x.std(ddof=1)/np.sqrt(len(x)))
add("T1","One-sample mean resolution time equals 24 hours",
    t1,len(x)-1,2*stats.t.sf(abs(t1),len(x)-1))

# T2: weekday versus weekend
weekday=closed.loc[closed["created_at"].dt.dayofweek<5,"resolution_hours"].astype(float)
weekend=closed.loc[closed["created_at"].dt.dayofweek>=5,"resolution_hours"].astype(float)
t2=(weekday.mean()-weekend.mean())/np.sqrt(
    weekday.var(ddof=1)/len(weekday)+weekend.var(ddof=1)/len(weekend)
)
df2=len(weekday)+len(weekend)-2
add("T2","Weekday and weekend mean resolution times are equal",
    t2,df2,2*stats.t.sf(abs(t2),df2))

# T3: paired agent comparison
diff=agents["hours_before"].astype(float)-agents["hours_after"].astype(float)
t3=diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff)))
add("T3","Mean paired agent improvement is zero",
    t3,len(diff)-1,2*stats.t.sf(abs(t3),len(diff)-1))

# T4: one-way ANOVA
cities=["Bengaluru","Delhi","Hyderabad","Mumbai"]
groups=[closed.loc[closed.city==c,"resolution_hours"].astype(float) for c in cities]
f,p4=stats.f_oneway(*groups)
add("T4","Mean resolution time is equal across four metro cities",f,3,p4)

# T5: chi-square independence
metro=closed[closed.city.isin(cities)]
table=pd.crosstab(metro["city"],metro["channel"])
chi,p5,df5,_=stats.chi2_contingency(table)
add("T5","Channel mix is independent of city",chi,df5,p5)

pd.DataFrame(results).to_csv(OUT/"hypothesis_tests.csv",index=False)

# 4. Confidence intervals
cis=[]
for city in cities:
    v=closed.loc[closed.city==city,"resolution_hours"].astype(float)
    n=len(v); mean=v.mean()
    margin=stats.t.ppf(.975,n-1)*v.std(ddof=1)/np.sqrt(n)
    cis.append({"city":city,"n":n,"mean":mean,
                "ci_low":mean-margin,"ci_high":mean+margin})
pd.DataFrame(cis).to_csv(OUT/"confidence_intervals.csv",index=False)

# Simulated rejection rates
error=[]
for true_mean,n in [(24,40),(28,40),(24,160),(28,160)]:
    shifted=values+(true_mean-population_mean)
    rng=np.random.default_rng(11)
    critical=stats.t.ppf(.975,n-1)
    rejects=0
    for _ in range(2000):
        sample=rng.choice(shifted,size=n,replace=True)
        t=(sample.mean()-24)/(sample.std(ddof=1)/np.sqrt(n))
        rejects += abs(t)>critical
    error.append({"true_mean":true_mean,"sample_size":n,
                  "rejection_rate":rejects/2000})
pd.DataFrame(error).to_csv(OUT/"error_rates.csv",index=False)

print("PART C STATISTICS COMPLETED")
for f in sorted(OUT.glob("*")):
    print(f.name)
print("\nDescriptives:")
print(pd.DataFrame(list(descriptives.items()),columns=["metric","value"]))
print("\nHypothesis tests:")
print(pd.DataFrame(results))
print("\nConfidence intervals:")
print(pd.DataFrame(cis))
