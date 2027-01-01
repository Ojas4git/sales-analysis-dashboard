"""Sales analysis: loading, profitability, customer scoring and forecasting."""
import warnings

import numpy as np
import pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing

DATA = "Sample - Superstore.csv"
TEXT = ["Order ID", "Customer Name", "Segment", "State", "Region", "Category", "Sub-Category", "Product Name"]
NUMBERS = ["Sales", "Quantity", "Discount", "Profit"]
REQUIRED = ["Order Date"] + TEXT + NUMBERS


def prepare(df):
    """Clean a Superstore-style table. Raises ValueError if it cannot be used."""
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError("Missing columns: " + ", ".join(missing))
    out = df[REQUIRED].copy()
    out["Order Date"] = pd.to_datetime(out["Order Date"], format="mixed", errors="coerce")
    out[NUMBERS] = out[NUMBERS].apply(pd.to_numeric, errors="coerce").replace([np.inf, -np.inf], np.nan)
    out = out.dropna(subset=["Order Date"] + NUMBERS)
    out = out[out["Discount"].between(0, 0.99)]
    if out.empty:
        raise ValueError("No rows with a valid date and numbers.")
    out[TEXT] = out[TEXT].fillna("Unknown").astype(str)
    out["Year"] = out["Order Date"].dt.year
    return out


def load():
    return prepare(pd.read_csv(DATA, encoding="latin1"))


def simulate(df, end=2026, growth=0.06, seed=42):
    """Add made-up years after the real data, up to `end`.

    Each new month draws whole orders, with replacement, from the same calendar month of earlier
    years. The number of orders grows by `growth` a year from the last real year. Prices, discounts
    and margins are copied unchanged. Rows added here are marked Simulated.
    """
    real = df.assign(Simulated=False)
    last = int(df["Year"].max())
    if end <= last:
        return real
    rng = np.random.default_rng(seed)
    orders = df.groupby("Order ID")["Order Date"].first()
    rows = df.groupby("Order ID").indices
    parts = [real]
    for year in range(last + 1, end + 1):
        for month in range(1, 13):
            pool = orders[orders.dt.month == month]
            base = int(((pool.dt.year == last)).sum())
            count = int(round(base * (1 + growth) ** (year - last)))
            if not count:
                continue
            picked = pool.index[rng.integers(0, len(pool), count)]
            positions = [rows[order] for order in picked]
            new = df.iloc[np.concatenate(positions)].copy()
            sizes = [len(p) for p in positions]
            new["Order ID"] = np.repeat([f"SIM-{year}-{month:02d}-{n:05d}" for n in range(count)], sizes)
            days = np.minimum(new["Order Date"].dt.day, pd.Timestamp(year, month, 1).days_in_month)
            new["Order Date"] = pd.to_datetime({"year": year, "month": month, "day": days})
            new["Year"] = year
            new["Simulated"] = True
            parts.append(new)
    return pd.concat(parts, ignore_index=True)


def discount_bands(df):
    bands = pd.cut(df["Discount"], [-0.001, 0, 0.1, 0.2, 0.3, 0.5, 1],
                   labels=["None", "1-10%", "11-20%", "21-30%", "31-50%", "Over 50%"])
    out = df.groupby(bands, observed=True)[["Sales", "Profit"]].sum()
    out["Margin"] = out["Profit"] / out["Sales"]
    return out


def discount_cap(df, cap, kept=1.0):
    """Restate sales and profit with discounts limited to `cap`.

    `kept` is the share of affected order lines that would still be bought at the higher price.
    Returns (sales, profit). This is arithmetic on past orders, not a demand forecast.
    """
    over = df["Discount"] > cap + 1e-9
    price = df["Sales"] / (1 - df["Discount"])
    cost = df["Sales"] - df["Profit"]
    new_sales = price[over] * (1 - cap)
    sales = df.loc[~over, "Sales"].sum() + kept * new_sales.sum()
    profit = df.loc[~over, "Profit"].sum() + kept * (new_sales - cost[over]).sum()
    return float(sales), float(profit)


def rfm(df):
    """Score customers on recency, frequency and money spent (1 is low, 5 is high)."""
    latest = df["Order Date"].max()
    table = df.groupby("Customer Name").agg(Last=("Order Date", "max"), Orders=("Order ID", "nunique"),
                                            Sales=("Sales", "sum"), Profit=("Profit", "sum"))
    table["Days since order"] = (latest - table["Last"]).dt.days
    score = lambda s: np.ceil(s.rank(method="average", pct=True) * 5).astype(int)
    r = 6 - score(table["Days since order"])
    f, m = score(table["Orders"]), score(table["Sales"])
    value = (f + m) / 2
    table["Group"] = np.select(
        [(r >= 4) & (value >= 4), (r <= 2) & (value >= 3.5), value >= 3.5, (r >= 4), (r <= 2)],
        ["Champions", "At risk", "Loyal", "Recent", "Lapsing"], default="Regular")
    return table.drop(columns="Last").sort_values("Sales", ascending=False)


def monthly(df):
    return df.set_index("Order Date")["Sales"].resample("MS").sum()


def seasonal_naive(series, steps):
    return np.resize(series.to_numpy()[-12:], steps)


def holt_winters(series, steps):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        model = ExponentialSmoothing(series, trend="add", damped_trend=True, seasonal="add",
                                     seasonal_periods=12, initialization_method="estimated").fit()
    return model.forecast(steps).to_numpy()


METHODS = {"Holt-Winters": holt_winters, "Same month last year": seasonal_naive}


def forecast(series, steps=12):
    """Pick the method with the lower error on the last 12 months, then forecast ahead.

    Needs at least 36 months of data.
    """
    if len(series) < 36:
        raise ValueError("Forecasting needs at least 36 months of data.")
    train, test = series[:-12], series[-12:]
    scores, errors = {}, {}
    for name, method in METHODS.items():
        errors[name] = test.to_numpy() - method(train, 12)
        scores[name] = float(np.abs(errors[name]).sum() / test.sum())
    best = min(scores, key=scores.get)
    future = pd.date_range(series.index[-1] + pd.offsets.MonthBegin(), periods=steps, freq="MS")
    values = np.maximum(METHODS[best](series, steps), 0)
    spread = 1.28 * float(np.sqrt(np.mean(errors[best] ** 2)))  # rough 80% band
    out = pd.DataFrame({"Forecast": values, "Low": np.maximum(values - spread, 0), "High": values + spread},
                       index=future)
    return out, best, scores
