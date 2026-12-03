from pathlib import Path
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Portfolio Risk & VaR Simulator", layout="wide")
st.title("Portfolio Risk and Value-at-Risk Simulator (PSX)")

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

left, right = st.columns(2)
with left:
    fig = px.histogram(x=port_sim * 100, nbins=100,
                       labels={"x": f"{horizon}-din portfolio return (%)"},
                       title="Simulated portfolio returns")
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
