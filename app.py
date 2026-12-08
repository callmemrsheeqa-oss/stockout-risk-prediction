from pathlib import Path
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Portfolio Risk & VaR Simulator", layout="wide")
st.markdown("""
<style>
.risk-heading {
    position: relative; overflow: hidden; isolation: isolate;
    padding: clamp(1.2rem, 4vw, 2.8rem); margin-bottom: 1.3rem;
    border-radius: 18px; background: linear-gradient(110deg, #0b192d, #103748);
    border-bottom: 3px solid #48d9bd; color: white;
}
.risk-heading small { color: #81e2d2; letter-spacing: .12em; font-weight: 650; }
.risk-heading h1 { color: white; font-size: clamp(1.7rem, 4vw, 3rem); max-width: 20ch; }
.risk-heading::after {
    content: ""; position: absolute; inset: 0; z-index: -1;
    background: repeating-linear-gradient(115deg, transparent 0 20px, #79e7cb17 21px 22px);
    mask-image: linear-gradient(90deg, transparent 25%, black);
    animation: risk-enter 1.4s ease-out both;
}
@keyframes risk-enter { from { transform: translateX(6%); opacity: 0; } }
@media (prefers-reduced-motion: reduce) { .risk-heading::after { animation: none; } }
</style>
<header class="risk-heading"><small>PSX &nbsp; / &nbsp; STOCHASTIC CALCULUS</small>
<h1>Portfolio Risk and Value-at-Risk Simulator</h1></header>
""", unsafe_allow_html=True)

@st.cache_data
def load_returns(source):
    return pd.read_csv(source, index_col=0, parse_dates=True)

data_path = Path(__file__).resolve().parent / "returns.csv"
if data_path.exists():
    all_returns = load_returns(data_path)
else:
    uploaded = st.file_uploader("Upload the original returns.csv dataset", type=["csv"])
    if uploaded is None:
        st.info("Upload returns.csv from your Portfolio Risk Simulator project to begin.")
        st.stop()
    all_returns = load_returns(uploaded)


all_stocks = list(all_returns.columns)
sector_map = {
    "Banking": ["HBL", "MCB", "UBL"],
    "Cement": ["LUCK"],
    "Fertilizer": ["EFERT", "FFC"],
    "Oil & Gas": ["OGDC"],
    "Power": ["HUBC"],
    "Technology": ["SYS"],
}
presets = {name: [s for s in tickers if s in all_stocks]
           for name, tickers in sector_map.items()}
presets = {name: tickers for name, tickers in presets.items() if tickers}
presets["All stocks"] = all_stocks
presets["Custom"] = []

st.sidebar.header("Common simulation settings")
default_investment = st.sidebar.number_input("Default investment (PKR)", min_value=1000,
                                             value=1_000_000, step=10000)
conf = st.sidebar.slider("Confidence level", 0.90, 0.99, 0.95, 0.01)
horizon = st.sidebar.slider("Horizon (days)", 1, 30, 1)
n_sims = st.sidebar.select_slider("Simulations", options=[10000, 50000, 100000, 500000], value=100000)
seed = st.sidebar.number_input("Random seed", min_value=0, value=42, step=1)
st.sidebar.caption(f"{len(all_stocks)} stocks available in the historical dataset.")

if "portfolio_configs" not in st.session_state:
    initial = [p for p in ["Banking", "Cement", "All stocks"] if p in presets]
    st.session_state.portfolio_configs = [
        {"id": i, "preset": p} for i, p in enumerate(initial)]
    st.session_state.next_portfolio_id = len(initial)

st.subheader("Portfolio studio")
st.caption("Create sector or custom portfolios, change their stocks, capital and relative weights, "
           "then compare them under the same simulation settings. One-stock portfolios are allowed.")
add_col, btn_col = st.columns([3, 1])
with add_col:
    new_preset = st.selectbox("New portfolio type", list(presets), key="add_portfolio_preset")
with btn_col:
    st.write("")
    st.write("")
    if st.button("＋ Add portfolio", use_container_width=True):
        pid = st.session_state.next_portfolio_id
        st.session_state.next_portfolio_id += 1
        st.session_state.portfolio_configs.append({"id": pid, "preset": new_preset})
        st.rerun()

configured = []
for config in st.session_state.portfolio_configs:
    pid, preset = config["id"], config["preset"]
    default_stocks = presets.get(preset, [])
    default_name = preset if preset != "Custom" else f"Custom {pid + 1}"
    with st.expander(f"Portfolio {pid + 1} · {preset}", expanded=False):
        a, b = st.columns([3, 2])
        name = a.text_input("Portfolio name", value=default_name, key=f"name_{pid}").strip()
        name = name or f"Portfolio {pid + 1}"
        capital = b.number_input("Investment (PKR)", min_value=1000,
                                 value=int(default_investment), step=10000, key=f"capital_{pid}")
        selected = st.multiselect("Stocks", all_stocks, default=default_stocks, key=f"stocks_{pid}")
        equal = st.checkbox("Equal weights", value=True, key=f"equal_{pid}")
        raw = []
        if selected:
            if equal:
                raw = [1.0] * len(selected)
            else:
                cols = st.columns(min(len(selected), 3))
                for i, stock in enumerate(selected):
                    raw.append(cols[i % len(cols)].slider(stock, 0, 100, 100 // len(selected),
                                                          key=f"weight_{pid}_{stock}"))
            if sum(raw) > 0:
                w = np.asarray(raw, dtype=float) / sum(raw)
                st.caption("Normalized allocation: " + " · ".join(
                    f"{s} {v:.1%}" for s, v in zip(selected, w)))
                configured.append({"id": pid, "name": name, "label": f"{name} · #{pid + 1}",
                                   "stocks": selected, "weights": w, "investment": capital})
            else:
                st.warning("At least one weight must be positive.")
        else:
            st.info("Choose at least one stock to include this portfolio in the comparison.")
        if st.button("Remove portfolio", key=f"remove_{pid}"):
            st.session_state.portfolio_configs = [
                c for c in st.session_state.portfolio_configs if c["id"] != pid]
            st.rerun()

if not configured:
    st.info("Add and configure at least one portfolio to begin.")
    st.stop()

# A shared date window and jointly simulated correlated stock returns ensure fair comparisons.
universe = [s for s in all_stocks if any(s in p["stocks"] for p in configured)]
common = (all_returns[universe].apply(pd.to_numeric, errors="coerce")
          .replace([np.inf, -np.inf], np.nan).dropna())
if len(common) < 2:
    st.error("Insufficient common historical observations. Select other stocks.")
    st.stop()

@st.cache_data(max_entries=2, show_spinner=False)
def simulate_market(returns, horizon, n_sims, seed):
    mu = returns.mean().to_numpy()
    cov = returns.cov().to_numpy()
    # PSD square root works for singular covariance and single-stock portfolios too.
    eigvals, eigvecs = np.linalg.eigh(cov)
    root = eigvecs * np.sqrt(np.maximum(eigvals, 0.0))
    rng = np.random.default_rng(int(seed))
    z = rng.standard_normal((int(n_sims), len(mu)))
    return horizon * mu + np.sqrt(horizon) * (z @ root.T), mu, cov

market, mu_all, cov_all = simulate_market(common, horizon, n_sims, seed)
rows, results = [], {}
alpha = 1 - conf
for p in configured:
    vector = np.zeros(len(universe))
    for s, w in zip(p["stocks"], p["weights"]):
        vector[universe.index(s)] = w
    port = market @ vector
    mean = float(vector @ mu_all)
    vol = float(np.sqrt(max(0.0, vector @ cov_all @ vector)))
    var = float(-np.percentile(port, alpha * 100))
    es = float(-port[port <= -var].mean())
    historical = float(-np.percentile(common.to_numpy() @ vector, alpha * 100) * np.sqrt(horizon))
    result = dict(p, vector=vector, mean=mean, vol=vol, var=var, es=es, historical=historical)
    results[p["id"]] = result
    rows.append({"Portfolio": p["label"], "Stocks": ", ".join(p["stocks"]),
                 "Investment (PKR)": p["investment"], "Annual return (%)": mean * 252 * 100,
                 "Annual volatility (%)": vol * np.sqrt(252) * 100,
                 "VaR (%)": var * 100, "VaR (PKR)": var * p["investment"],
                 "ES (%)": es * 100, "ES (PKR)": es * p["investment"],
                 "Historical VaR (%)": historical * 100})
comparison = pd.DataFrame(rows)
st.subheader("Side-by-side portfolio comparison")
st.caption(f"{len(rows)} portfolios · {len(common):,} shared historical observations · "
           f"{horizon}-day horizon · {conf:.0%} confidence · {n_sims:,} joint scenarios. "
           "Compare percentage risk if investments differ.")
st.dataframe(comparison.round(3), use_container_width=True, hide_index=True)
st.download_button("Download comparison CSV", comparison.to_csv(index=False).encode("utf-8"),
                   file_name="portfolio_comparison.csv", mime="text/csv")

left, right = st.columns(2)
with left:
    fig = px.bar(comparison, x="Portfolio", y=["Annual return (%)", "Annual volatility (%)"],
                 barmode="group", title="Annual return vs volatility",
                 labels={"value": "Percent", "variable": "Metric"})
    st.plotly_chart(fig, use_container_width=True, key="compare_return_vol")
with right:
    fig = px.bar(comparison, x="Portfolio", y=["VaR (%)", "ES (%)", "Historical VaR (%)"],
                 barmode="group", title="Risk comparison",
                 labels={"value": "Percent of investment", "variable": "Metric"})
    st.plotly_chart(fig, use_container_width=True, key="compare_risk")

st.subheader("Portfolio loss curves")
levels_compare = np.unique(np.append(np.arange(50, 100, .5), [conf * 100, 99.9]))
compare_fig = go.Figure()
for p in results.values():
    loss = np.percentile(-(market @ p["vector"]) * 100, levels_compare)
    compare_fig.add_scatter(x=levels_compare, y=loss, mode="lines", name=p["label"])
compare_fig.add_vline(x=conf * 100, line_dash="dash", annotation_text="VaR confidence")
compare_fig.update_layout(xaxis_title="Loss percentile", yaxis_title="Loss (% of investment)",
                          hovermode="x unified", legend_title="Portfolio")
st.plotly_chart(compare_fig, use_container_width=True, key="compare_curves")

st.divider()
st.subheader("Individual portfolio analysis")
detail_id = st.selectbox("Choose a portfolio for detailed charts", list(results),
                         format_func=lambda pid: results[pid]["label"], key="detail_portfolio")
detail = results[detail_id]
selected = detail["stocks"]
investment = detail["investment"]
weights = detail["weights"]
rets = common[selected]
p_mean, p_vol = detail["mean"], detail["vol"]
var_mc, es_mc, var_hist = detail["var"], detail["es"], detail["historical"]
port_sim = market @ detail["vector"]

c1, c2, c3, c4 = st.columns(4)
c1.metric("Expected return (annual)", f"{p_mean*252*100:.2f} %")
c2.metric("Volatility (annual)", f"{p_vol*np.sqrt(252)*100:.2f} %")
c3.metric(f"VaR {int(conf*100)}% ({horizon} din)", f"PKR {var_mc*investment:,.0f}", f"{var_mc*100:.2f} %")
c4.metric(f"ES {int(conf*100)}% ({horizon} din)", f"PKR {es_mc*investment:,.0f}", f"{es_mc*100:.2f} %")

st.caption(f"Historical VaR (comparison): {var_hist*100:.2f} %  ->  PKR {var_hist*investment:,.0f}")

st.subheader("Portfolio loss by percentile")
st.caption("Press Play to trace simulated outcomes from the median into the high-loss tail. "
           "Hover for the PKR amount. Negative loss means a gain.")
levels = np.unique(np.append(np.arange(50, 100, 0.5), [conf * 100, 99.9]))
loss_quantiles = np.percentile(-port_sim * investment, levels)
loss_curve = go.Scatter(
    x=levels, y=loss_quantiles, mode="lines", line=dict(color="#169b88", width=3),
    hovertemplate="Percentile %{x:.1f}<br>Loss PKR %{y:,.0f}<extra></extra>",
)
risk_fig = go.Figure(loss_curve)
risk_fig.add_scatter(
    x=[conf * 100], y=[var_mc * investment], mode="markers", name="Selected VaR",
    marker=dict(size=12, color="#f08739"),
    hovertemplate="VaR %{x:.0f}%<br>PKR %{y:,.0f}<extra></extra>",
)
playback = [
    go.Frame(data=[go.Scatter(x=levels[:end], y=loss_quantiles[:end])], traces=[0])
    for end in list(range(1, len(levels), 3)) + [len(levels)]
]
risk_fig.frames = playback
spread = max(float(np.ptp(loss_quantiles)) * 0.08, 1.0)
risk_fig.update_layout(
    showlegend=False, margin=dict(t=64, b=58), height=400,
    xaxis=dict(title="Percentile of simulated loss", range=[49, 101]),
    yaxis=dict(title=f"{horizon}-day portfolio loss (PKR)", tickformat=",.0f",
               range=[loss_quantiles.min() - spread, loss_quantiles.max() + spread]),
    updatemenus=[dict(type="buttons", x=0, y=1.04, xanchor="left", yanchor="bottom",
                      bgcolor="#e1fff5", bordercolor="#16735f", borderwidth=2,
                      font=dict(color="#102f29", size=16), showactive=False,
                      buttons=[dict(label="▶ Play animation", method="animate",
                                    args=[None, dict(mode="immediate",
                                                     frame=dict(duration=60, redraw=False),
                                                     transition=dict(duration=0))])])],
)
st.plotly_chart(risk_fig, use_container_width=True)
st.caption(f"At {conf:.0%} confidence, the orange marker is the VaR threshold "
           f"(PKR {var_mc * investment:,.0f}). The worst {1-conf:.0%} of simulated "
           f"outcomes average PKR {es_mc * investment:,.0f} in loss.")

left, right = st.columns(2)
with left:
    returns_pct = port_sim * 100
    edges = np.unique(np.append(np.histogram_bin_edges(returns_pct, bins=80), -var_mc * 100))
    counts, edges = np.histogram(returns_pct, bins=edges)
    widths = np.diff(edges)
    fig = go.Figure(go.Bar(
        x=edges[:-1] + widths / 2, y=counts, width=widths,
        marker=dict(color=np.where(edges[1:] <= -var_mc * 100, "#dc695d", "#169b88"),
                    line_width=0),
        hovertemplate="Return near %{x:.2f}%<br>Scenarios %{y:,}<extra></extra>",
    ))
    fig.update_layout(title="Simulated returns and loss tail",
                      xaxis_title=f"{horizon}-day portfolio return (%)",
                      yaxis_title="Simulated scenarios")
    fig.add_vline(x=-var_mc * 100, line_color="orange", annotation_text="VaR")
    fig.add_vline(x=-es_mc * 100, line_color="red", annotation_text="ES")
    st.plotly_chart(fig, use_container_width=True)

with right:
    fig2 = px.imshow(rets.corr().round(2), text_auto=True, zmin=-1, zmax=1,
                     color_continuous_scale="RdBu_r", title="Correlation matrix")
    st.plotly_chart(fig2, use_container_width=True)

w_df = pd.DataFrame({"Stock": selected, "Weight (%)": (weights * 100).round(2)})
fig3 = px.pie(w_df, names="Stock", values="Weight (%)", title="Portfolio weights")
st.plotly_chart(fig3, use_container_width=True)
st.caption("Model normal distribution maanta hai; real returns mein fat tails ho sakti hain.")
