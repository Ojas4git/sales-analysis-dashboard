import html

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from sales import REQUIRED, discount_bands, discount_cap, forecast, load, monthly, prepare, rfm, simulate

st.set_page_config(page_title="SalesPulse · Sales Analytics", page_icon="📊", layout="wide")

ORANGE, SKY, GREEN, ROSE, VIOLET, GRID = "#FB923C", "#38BDF8", "#4ADE80", "#FB7185", "#A78BFA", "rgba(215,220,245,.12)"
STATES = dict(zip(
    ("Alabama,Alaska,Arizona,Arkansas,California,Colorado,Connecticut,Delaware,District of Columbia,Florida,Georgia,"
     "Hawaii,Idaho,Illinois,Indiana,Iowa,Kansas,Kentucky,Louisiana,Maine,Maryland,Massachusetts,Michigan,Minnesota,"
     "Mississippi,Missouri,Montana,Nebraska,Nevada,New Hampshire,New Jersey,New Mexico,New York,North Carolina,"
     "North Dakota,Ohio,Oklahoma,Oregon,Pennsylvania,Rhode Island,South Carolina,South Dakota,Tennessee,Texas,Utah,"
     "Vermont,Virginia,Washington,West Virginia,Wisconsin,Wyoming").split(","),
    ("AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH "
     "OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY").split()))

st.markdown("""
<style>
[data-testid="stAppViewContainer"] {background:
  radial-gradient(circle at 8% 0%, rgba(251,146,60,.20), transparent 36%),
  radial-gradient(circle at 92% 8%, rgba(56,189,248,.18), transparent 36%),
  #0A0C14;}
[data-testid="stHeader"] {background: transparent;}
.block-container {max-width: 1250px; padding-top: 3rem;}
.pill {display: inline-block; padding: .3rem .9rem; border-radius: 99px; font-size: .78rem; color: #FED7AA;
       border: 1px solid rgba(251,146,60,.5); background: rgba(251,146,60,.10);}
.hero h1 {font-size: clamp(2.1rem, 5.5vw, 3.5rem); line-height: 1.12; margin: .8rem 0 .3rem; color: #fff;}
.hero h1 .grad {font-style: normal; background: linear-gradient(90deg, #FB923C, #38BDF8);
                -webkit-background-clip: text; -webkit-text-fill-color: transparent;}
.hero p {color: #AFB3C9; max-width: 640px;}
.cards {display: flex; flex-wrap: wrap; gap: .8rem; margin: .6rem 0 1.1rem;}
.card {flex: 1 1 180px; border: 1px solid rgba(215,220,245,.15); border-radius: 16px; padding: 1rem 1.1rem;
       background: rgba(22,25,39,.9); transition: transform .2s;}
.card:hover {transform: translateY(-4px);}
.card .label {color: #AFB3C9; font-size: .76rem; text-transform: uppercase; letter-spacing: .06em;}
.card .value {font-size: 1.75rem; font-weight: 800; color: var(--c); line-height: 1.3;}
.card .note {color: #AFB3C9; font-size: .82rem;}
.footer {text-align: center; color: #868BA5; font-size: .82rem; padding-top: 2.5rem;}
.footer a {color: #FDBA74;}
</style>
""", unsafe_allow_html=True)


@st.cache_data
def sample():
    return load()


@st.cache_data(show_spinner="Building the simulated years...")
def extended(growth):
    return simulate(load(), end=2026, growth=growth)


def cards(items):
    st.markdown('<div class="cards">' + "".join(
        f'<div class="card" style="--c:{c}"><div class="label">{html.escape(a)}</div>'
        f'<div class="value">{html.escape(b)}</div><div class="note">{html.escape(n)}</div></div>'
        for a, b, n, c in items) + "</div>", unsafe_allow_html=True)


def style(fig, height=360):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=30, b=10), paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", font=dict(color="#F1F2F8"), legend=dict(orientation="h", y=1.15))
    fig.update_xaxes(gridcolor=GRID, zeroline=False)
    fig.update_yaxes(gridcolor=GRID, zeroline=False)
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


def bars(series, height=360):
    """Horizontal bars, green for gains and red for losses."""
    fig = go.Figure(go.Bar(x=series.values, y=[s if len(s) <= 38 else s[:37] + "…" for s in series.index],
                           orientation="h", marker_color=[GREEN if v >= 0 else ROSE for v in series.values]))
    style(fig, height)


def money(value):
    sign, value = ("-" if value < 0 else ""), abs(value)
    if value >= 1e6:
        return f"{sign}${value / 1e6:.2f}M"
    return f"{sign}${value / 1e3:.1f}K" if value >= 1e3 else f"{sign}${value:,.0f}"


with st.sidebar:
    st.header("🗂️ Data")
    upload = st.file_uploader("Use your own sales (CSV)", type="csv",
                              help="Needs these columns: " + ", ".join(REQUIRED))
    mode = st.radio("Sample data", ["Extended to 2026 (simulated)", "Original 2014–2017"],
                    disabled=upload is not None)
    simulated = mode.startswith("Extended") and upload is None
    if simulated:
        growth = st.slider("Assumed yearly order growth (%)", -5, 15, 6,
                           help="Used only to create the simulated years.") / 100
        data = extended(growth)
    else:
        data = sample()
    if upload:
        try:
            data = prepare(pd.read_csv(upload, encoding="latin1"))
        except (ValueError, pd.errors.ParserError) as error:
            st.error(f"Could not use this file. {error}")
    st.header("🔍 Filters")
    years = st.multiselect("Year", sorted(data["Year"].unique()))
    chosen = {c: st.multiselect(c, sorted(data[c].unique())) for c in ["Region", "Segment", "Category"]}

scope = data  # everything except the year filter, for year-on-year figures and forecasting
for column, values in chosen.items():
    if values:
        scope = scope[scope[column].isin(values)]
view = scope[scope["Year"].isin(years)] if years else scope

period = ("2014–2017 sample + 2018–2026 simulated" if simulated
          else f"{data['Year'].min()}–{data['Year'].max()}")

st.markdown(f"""
<div class="hero">
  <div class="pill">● {len(data):,} order lines · {period}</div>
  <h1>Where the <em class="grad">profit</em> really comes from</h1>
  <p>Sales, margins, discounts, customers and a 12-month forecast in one place.</p>
</div>
""", unsafe_allow_html=True)

if simulated:
    st.info("**2018 to 2026 are simulated** from the ordering patterns of the 2014–2017 sample, with "
            f"{growth:.0%} yearly order growth. They are not real sales. Choose **Original 2014–2017** "
            "in the sidebar to see the sample data alone.")

if view.empty:
    st.warning("No orders match these filters.")
    st.stop()

current = int(view["Year"].max())
this_year, last_year = scope[scope["Year"] == current], scope[scope["Year"] == current - 1]


def change(column):
    before = last_year[column].sum()
    if before <= 0:
        return "no earlier year to compare"
    return f"{current}: {this_year[column].sum() / before - 1:+.1%} on {current - 1}"


sales, profit = view["Sales"].sum(), view["Profit"].sum()
cards([("Sales", money(sales), change("Sales"), ORANGE),
       ("Profit", money(profit), change("Profit"), GREEN if profit >= 0 else ROSE),
       ("Profit margin", f"{profit / sales:.1%}" if sales else "-", "profit ÷ sales", SKY),
       ("Orders", f"{view['Order ID'].nunique():,}",
        f"average {money(sales / view['Order ID'].nunique())}", VIOLET)])

tabs = st.tabs(["📈 Overview", "🏷️ Discounts", "🗺️ Geography", "📦 Products", "👥 Customers", "🔮 Forecast",
                "🗃️ Data"])

with tabs[0]:
    trend = view.set_index("Order Date")[["Sales", "Profit"]].resample("MS").sum()
    if years:
        trend = trend[trend.index.year.isin(years)]
    fig = go.Figure([go.Scatter(x=trend.index, y=trend["Sales"], name="Sales", fill="tozeroy",
                                line=dict(color=ORANGE, width=3)),
                     go.Scatter(x=trend.index, y=trend["Profit"], name="Profit", line=dict(color=GREEN, width=3))])
    st.subheader("Monthly sales and profit")
    if simulated and len(trend) and trend.index.max().year >= 2018:
        fig.add_vrect(x0=max(trend.index.min(), pd.Timestamp("2018-01-01")), x1=trend.index.max(),
                      fillcolor="rgba(167,139,250,.10)", line_width=0, annotation_text="Simulated",
                      annotation_position="top left")
    style(fig, 380)
    left, right = st.columns(2)
    with left:
        st.subheader("Profit by sub-category")
        bars(view.groupby("Sub-Category")["Profit"].sum().sort_values(), 480)
    with right:
        st.subheader("Sales by category and region")
        grid = view.pivot_table(index="Category", columns="Region", values="Sales", aggfunc="sum", fill_value=0)
        style(go.Figure(go.Heatmap(z=grid.values, x=grid.columns, y=grid.index, colorscale="YlOrRd",
                                   texttemplate="%{z:,.0f}")), 480)

with tabs[1]:
    bands = discount_bands(view)
    st.subheader("Profit margin by discount level")
    fig = go.Figure(go.Bar(x=bands.index.astype(str), y=bands["Margin"] * 100,
                           marker_color=[GREEN if v >= 0 else ROSE for v in bands["Margin"]],
                           text=[f"{v:.0%}" for v in bands["Margin"]], textposition="auto"))
    fig.update_yaxes(title="Margin (%)")
    style(fig)
    st.subheader("What if discounts had been capped?")
    a, b = st.columns(2)
    cap = a.slider("Largest discount allowed (%)", 0, 50, 20, 5) / 100
    kept = b.slider("Affected order lines that would still sell (%)", 0, 100, 60, 5) / 100
    new_sales, new_profit = discount_cap(view, cap, kept)
    cards([("Profit with cap", money(new_profit), f"change {money(new_profit - profit)}",
            GREEN if new_profit >= profit else ROSE),
           ("Sales with cap", money(new_sales), f"change {money(new_sales - sales)}", ORANGE),
           ("Lines affected", f"{(view['Discount'] > cap + 1e-9).sum():,}", f"of {len(view):,}", SKY)])
    st.caption("Arithmetic on past orders. The share of lines that would still sell is your assumption, "
               "not something this data can tell you.")

with tabs[2]:
    states = view.groupby("State")[["Sales", "Profit"]].sum()
    measure = st.radio("Show", ["Profit", "Sales"], horizontal=True)
    known = states[states.index.isin(STATES)]
    if len(known):
        colours = dict(colorscale="RdYlGn", zmid=0) if measure == "Profit" else dict(colorscale="YlOrRd")
        fig = go.Figure(go.Choropleth(locations=[STATES[s] for s in known.index], z=known[measure],
                                      locationmode="USA-states", text=known.index, **colours))
        fig.update_layout(geo=dict(scope="usa", bgcolor="rgba(0,0,0,0)"))
        style(fig, 460)
    else:
        st.info("The map covers US states only.")
    left, right = st.columns(2)
    with left:
        st.subheader(f"Top 10 states by {measure.lower()}")
        bars(states[measure].nlargest(10).iloc[::-1])
    with right:
        st.subheader("Loss-making states")
        losses = states.loc[states["Profit"] < 0, "Profit"].nsmallest(10).iloc[::-1]
        bars(losses) if len(losses) else st.success("No state makes a loss with these filters.")

with tabs[3]:
    products = view.groupby("Product Name")[["Sales", "Profit"]].sum()
    ranked = products["Sales"].sort_values(ascending=False)
    top80 = int((ranked.cumsum() < ranked.sum() * 0.8).sum()) + 1
    cards([("Products", f"{len(products):,}", "sold in this view", SKY),
           ("Make 80% of sales", f"{top80 / len(products):.0%}", f"{top80:,} products", ORANGE),
           ("Lose money", f"{(products['Profit'] < 0).sum():,}", "products", ROSE)])
    left, right = st.columns(2)
    with left:
        st.subheader("Most profitable")
        bars(products["Profit"].nlargest(10).iloc[::-1], 420)
    with right:
        st.subheader("Least profitable")
        bars(products["Profit"].nsmallest(10).iloc[::-1], 420)

with tabs[4]:
    customers = rfm(view)
    groups = customers["Group"].value_counts()
    st.subheader("Customer groups (recency, frequency, spend)")
    bars(groups.iloc[::-1], 320)
    pick = st.selectbox("Show group", groups.index)
    table = customers[customers["Group"] == pick].drop(columns="Group").reset_index()
    st.dataframe(table, width="stretch", hide_index=True, height=340,
                 column_config={c: st.column_config.NumberColumn(format="$%.0f") for c in ["Sales", "Profit"]})
    st.download_button(f"⬇️ Download {pick} list", table.to_csv(index=False), "customers.csv", "text/csv")

with tabs[5]:
    series = monthly(scope)
    try:
        ahead, best, scores = forecast(series)
    except ValueError as error:
        st.info(str(error))
    else:
        cards([("Next 12 months", money(ahead["Forecast"].sum()),
                f"{ahead.index[0]:%b %Y} to {ahead.index[-1]:%b %Y}", ORANGE),
               ("Method chosen", best, "lower error on the last 12 months", SKY),
               ("Test error", f"{scores[best]:.1%}", "of sales, month by month", VIOLET)])
        fig = go.Figure([
            go.Scatter(x=series.index, y=series.values, name="Actual", line=dict(color=SKY, width=2)),
            go.Scatter(x=ahead.index, y=ahead["High"], mode="lines", line=dict(width=0), showlegend=False, hoverinfo="skip"),
            go.Scatter(x=ahead.index, y=ahead["Low"], mode="lines", fill="tonexty", fillcolor="rgba(251,146,60,.2)",
                       line=dict(width=0), name="Rough 80% band"),
            go.Scatter(x=ahead.index, y=ahead["Forecast"], mode="lines", name="Forecast", line=dict(color=ORANGE, width=3))])
        style(fig, 420)
        st.caption("Uses the region, segment and category filters, not the year filter. The method was chosen on "
                   "the same 12 months used to report its error, so real error may be higher.")

with tabs[6]:
    st.dataframe(view.drop(columns="Year"), width="stretch", hide_index=True, height=440)
    st.download_button("⬇️ Download filtered data", view.to_csv(index=False), "sales.csv", "text/csv")

st.markdown('<div class="footer">Built by <b>Ojas Savkar</b> · '
            '<a href="https://github.com/Ojas4git/sales-analysis-dashboard">Source on GitHub</a><br>'
            'Data: Superstore, a fictional sample dataset (2014–2017). Later years are simulated.</div>', unsafe_allow_html=True)
