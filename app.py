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

st.sidebar.header("Inputs")
selected = st.sidebar.multiselect("Stocks select karein (kam az kam 2)", all_stocks, default=all_stocks)
investment = st.sidebar.number_input("Investment (PKR)", min_value=1000, value=1_000_000, step=10000)
conf = st.sidebar.slider("Confidence level", 0.90, 0.99, 0.95, 0.01)
horizon = st.sidebar.slider("Horizon (din)", 1, 30, 1)
n_sims = st.sidebar.select_slider("Simulations", options=[10000, 50000, 100000, 500000], value=100000)
seed = st.sidebar.number_input("Random seed", min_value=0, value=42, step=1)

st.sidebar.subheader("Weights (relative)")
raw = {}
for s in selected:
    raw[s] = st.sidebar.slider(s, 0, 100, 100 // max(len(selected), 1))

if len(selected) < 2:
    st.warning("Kam az kam 2 stocks select karein.")
    st.stop()
total = sum(raw.values())
if total == 0:
    st.warning("Kam az kam ek weight 0 se zyada rakhein.")
    st.stop()
weights = np.array([raw[s] for s in selected], dtype=float) / total

rets = all_returns[selected].apply(pd.to_numeric, errors="coerce").replace([np.inf, -np.inf], np.nan).dropna()
if len(rets) < 2:
    st.error("Insufficient valid historical returns.")
    st.stop()
mu = rets.mean().values
cov = rets.cov().values

p_mean = weights @ mu
p_vol = np.sqrt(weights @ cov @ weights)

try:
    L = np.linalg.cholesky(cov)
except np.linalg.LinAlgError:
    st.error("Covariance matrix is not positive definite. Select other stocks.")
    st.stop()
rng = np.random.default_rng(int(seed))
Z = rng.standard_normal((n_sims, len(selected)))
sim = horizon * mu + np.sqrt(horizon) * (Z @ L.T)
port_sim = sim @ weights

alpha = 1 - conf
var_mc = -np.percentile(port_sim, alpha * 100)
es_mc = -port_sim[port_sim <= -var_mc].mean()

hist_port = rets.values @ weights
var_hist = -np.percentile(hist_port, alpha * 100) * np.sqrt(horizon)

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
                                    args=[playback, dict(mode="immediate",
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
