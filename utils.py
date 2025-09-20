
import pandas as pd, numpy as np
def safe_dataframe_from(candles):
    df = pd.DataFrame(candles)
    cols = ["time","open","high","low","close","volume"]
    for c in cols:
        if c not in df.columns: df[c] = np.nan
    df = df[cols].copy()
    for c in ["open","high","low","close","volume"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df.dropna().reset_index(drop=True)
    return df
