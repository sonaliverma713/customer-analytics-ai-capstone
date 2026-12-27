
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np

CITIES=["Bengaluru","Delhi","Hyderabad","Mumbai"]

def chart_city_bar(tickets):
    d=tickets.dropna(subset=["resolution_hours"])
    d=d[d.city.isin(CITIES)]
    means=d.groupby("city")["resolution_hours"].mean().reindex(CITIES)
    fig,ax=plt.subplots(figsize=(8,5))
    ax.bar(means.index,means.values)
    ax.set_ylim(bottom=0)
    ax.set_title(f"Mean resolution time by metro city (overall {d.resolution_hours.mean():.1f} hours)")
    ax.set_ylabel("Mean resolution hours")
    ax.set_xlabel("City")
    return fig

def chart_resolution_hist(tickets):
    d=tickets["resolution_hours"].dropna()
    fig,ax=plt.subplots(figsize=(8,5))
    ax.hist(d,bins=25)
    ax.set_title(f"Distribution of closed-ticket resolution times (median {d.median():.1f} hours)")
    ax.set_xlabel("Resolution hours")
    ax.set_ylabel("Ticket count")
    return fig

def chart_corr_heatmap(features):
    numeric=features.select_dtypes(include="number")
    corr=numeric.corr()
    fig,ax=plt.subplots(figsize=(10,8))
    im=ax.imshow(corr,vmin=-1,vmax=1,cmap="coolwarm")
    ax.set_xticks(range(len(corr.columns)))
    ax.set_yticks(range(len(corr.columns)))
    ax.set_xticklabels(corr.columns,rotation=90)
    ax.set_yticklabels(corr.columns)
    ax.set_title(f"Subscriber feature correlations ({len(corr.columns)} numeric features)")
    fig.colorbar(im,ax=ax)
    fig.tight_layout()
    return fig
