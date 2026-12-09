from pathlib import Path
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Portfolio Risk & VaR Simulator", layout="wide")

# Session-local appearance control; a single real button, no radio controls.
try:
    initial_theme = "Dark" if st.context.theme.type == "dark" else "Light"
except (AttributeError, RuntimeError):
    initial_theme = "Light"
if "theme_is_dark" not in st.session_state:
    st.session_state.theme_is_dark = initial_theme == "Dark"

def flip_theme():
    st.session_state.theme_is_dark = not st.session_state.theme_is_dark
    st.session_state.theme_just_changed = True

dark_mode = st.session_state.theme_is_dark
theme_animate = st.session_state.pop("theme_just_changed", False)
_, theme_col = st.columns([4, 1])
with theme_col:
    st.button("Light　　Dark", key="theme_slide", on_click=flip_theme,
              help="Switch to light theme" if dark_mode else "Switch to dark theme")

bg = "#0e1117" if dark_mode else "#ffffff"
panel = "#202633" if dark_mode else "#f0f2f6"
fg = "#fafafa" if dark_mode else "#262730"
border = "#414958" if dark_mode else "#d7dce4"
grid = "#363e4a" if dark_mode else "#e5e7eb"
muted = "#aab4c4" if dark_mode else "#596579"
hover = "#303c4d" if dark_mode else "#e8eef6"
tag = "#28485a" if dark_mode else "#e2f0f6"
accent = "#72ded5" if dark_mode else "#137b83"
drop_fill = "#4aa8ca" if dark_mode else "#d7f2ff"
drop_shadow = "#0c334d" if dark_mode else "#8dbbd1"
drop_text = "#ffffff" if dark_mode else "#184960"
track = "#172f46" if dark_mode else "#edf5fa"
hero_bg = "linear-gradient(110deg, #0b192d, #103748)" if dark_mode else "linear-gradient(110deg, #ffffff, #e9f7f6)"
hero_fg = "#ffffff" if dark_mode else "#123948"
st.markdown(f"""
<style>
.stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {{
    background: {bg} !important; color: {fg} !important;
    color-scheme: {"dark" if dark_mode else "light"};
}}
[data-testid="stSidebar"], [data-testid="stSidebarContent"] {{
    background: {panel} !important; color: {fg} !important;
}}
[data-testid="stMarkdownContainer"]:not(:has(.risk-heading)),
[data-testid="stHeading"], [data-testid="stWidgetLabel"],
[data-testid="stMetricLabel"], [data-testid="stMetricValue"],
[data-testid="stCaptionContainer"], [data-testid="stRadio"],
[data-testid="stCheckbox"], [data-testid="stSlider"],
[data-testid="stExpander"] summary, [data-testid="stExpander"] summary p {{
    color: {fg} !important;
}}
[data-testid="stAppViewContainer"] :is(input, textarea),
[data-testid="stSidebar"] :is(input, textarea),
[data-baseweb="select"] > div, [data-baseweb="input"],
[data-baseweb="base-input"], [data-baseweb="popover"] [role="listbox"],
[data-baseweb="popover"] [role="option"] {{
    background-color: {panel} !important; color: {fg} !important;
    border-color: {border} !important;
}}
[data-baseweb="select"] :is(span, svg), [data-baseweb="popover"] [role="option"] *,
[data-testid="stHeader"] button, [data-testid="stHeader"] svg {{
    color: {fg} !important;
}}
[data-testid="stButton"] button, [data-testid="stDownloadButton"] button,
[data-testid="stNumberInput"] button, [data-testid="stExpander"] details,
[data-testid="stVerticalBlockBorderWrapper"] {{
    background-color: {bg} !important; color: {fg} !important;
    border-color: {border} !important;
}}
[data-testid="stButton"] button p, [data-testid="stDownloadButton"] button p,
[data-testid="stRadio"] label p, [data-testid="stCheckbox"] label p {{
    color: {fg} !important;
}}

/* Apply the selected palette to menus mounted outside the app, too. */
:root, .stApp, [data-testid="stAppViewContainer"], [data-baseweb="popover"],
[data-testid="stSidebar"], [data-testid="stDialog"] {{
    --background-color: {bg};
    --secondary-background-color: {panel};
    --text-color: {fg};
    --primary-color: {accent};
    --gdg-bg-cell: {bg};
    --gdg-bg-cell-medium: {panel};
    --gdg-bg-header: {panel};
    --gdg-bg-header-has-focus: {hover};
    --gdg-bg-header-hovered: {hover};
    --gdg-text-dark: {fg};
    --gdg-text-medium: {muted};
    --gdg-text-light: {muted};
    --gdg-border-color: {border};
    --gdg-accent-color: {accent};
    color-scheme: {"dark" if dark_mode else "light"};
}}
[data-baseweb="popover"], [data-baseweb="popover"] > div,
[data-baseweb="popover"] [data-baseweb="menu"],
[data-baseweb="popover"] ul, [data-baseweb="popover"] li,
[data-baseweb="menu"], [role="listbox"], [role="menu"],
[role="option"], [role="menuitem"], [data-testid="stSelectboxVirtualDropdown"],
[data-testid="stMultiSelectVirtualDropdown"] {{
    background: {bg} !important; color: {fg} !important;
    border-color: {border} !important;
}}
[data-baseweb="popover"] [role="option"]:hover,
[data-baseweb="popover"] [role="option"][aria-selected="true"],
[data-baseweb="popover"] [role="menuitem"]:hover,
[data-baseweb="popover"] li:hover,
[role="option"]:hover, [role="option"][aria-selected="true"] {{
    background: {hover} !important; color: {fg} !important;
}}
[data-baseweb="select"] [data-baseweb="tag"] {{
    background: {tag} !important; color: {fg} !important;
    border-color: {border} !important;
}}
[data-baseweb="tag"] *, [data-baseweb="select"] input,
[data-baseweb="popover"] :is(p, span, li, div[role="option"]),
[data-testid="stMarkdownContainer"] :is(ul, ol, li),
[data-testid="stRadio"] label, [data-testid="stCheckbox"] label {{
    color: {fg} !important;
}}
[data-testid="stMarkdownContainer"] li::marker {{ color: {accent} !important; }}
[data-testid="stRadio"] label > div:first-child,
[data-testid="stCheckbox"] label > div:first-child {{
    border-color: {accent} !important;
}}
[data-testid="stRadio"] label:has(input:not(:checked)) > div:first-child,
[data-testid="stCheckbox"] label:has(input:not(:checked)) > div:first-child {{
    background-color: {bg} !important;
}}
[data-testid="stRadio"] label:has(input:checked) > div:first-child,
[data-testid="stCheckbox"] label:has(input:checked) > div:first-child {{
    background-color: {accent} !important;
}}
[data-testid="stTextInput"] input::placeholder,
[data-testid="stMultiSelect"] input::placeholder {{ color: {muted} !important; }}
[data-testid="stExpander"] summary, [data-testid="stExpander"] details,
[data-testid="stFileUploaderDropzone"], [data-testid="stDataFrame"],
[data-testid="stDataFrame"] [role="toolbar"] {{
    background-color: {bg} !important; color: {fg} !important;
    border-color: {border} !important;
}}
[data-testid="stDataFrame"] {{
    --gdg-bg-cell: {bg}; --gdg-bg-header: {panel};
    --gdg-text-dark: {fg}; --gdg-text-medium: {muted};
    --gdg-border-color: {border};
}}
.risk-heading {{ background: {hero_bg} !important; color: {hero_fg} !important; }}
.risk-heading h1 {{ color: {hero_fg} !important; }}
.risk-heading small {{ color: {accent} !important; }}

/* BaseWeb select arrows and their wrappers must not inherit the native dark palette. */
[data-baseweb="select"] > div {{
    background: {bg} !important;
    border-color: {border} !important;
}}
[data-baseweb="select"] > div :is(div, button, span):not([data-baseweb="tag"]):not([data-baseweb="tag"] *) {{
    background-color: transparent !important;
    color: {fg} !important;
}}
[data-baseweb="select"] svg {{
    color: {fg} !important;
    fill: currentColor !important;
}}
[data-baseweb="select"] input {{ background: transparent !important; color: {fg} !important; }}
[data-baseweb="select"] [data-baseweb="tag"] {{ background: {tag} !important; }}
[data-baseweb="popover"] [role="option"] > div,
[data-baseweb="popover"] [role="option"] > div > div {{
    background-color: transparent !important; color: {fg} !important;
}}

/* Single-button liquid slide, with no visible radio dots or overlapping controls. */
.st-key-theme_slide {{
    display: flex; justify-content: flex-end;
}}
.st-key-theme_slide button {{
    position: relative !important; isolation: isolate; overflow: hidden;
    width: 164px; max-width: 100%; min-height: 44px;
    padding: 5px 8px !important; border-radius: 999px !important;
    background: {track} !important; border: 1px solid {border} !important;
    color: {fg} !important; box-shadow: inset 0 2px 6px #00000013;
}}
.st-key-theme_slide button::before {{
    content: ""; position: absolute; pointer-events: none; z-index: -1;
    left: 4px; top: 4px; bottom: 4px; width: calc(50% - 4px);
    border-radius: 49% 51% 48% 52% / 55% 48% 52% 45%;
    background: radial-gradient(ellipse at 30% 22%, #ffffffee, #ffffff55 20%, transparent 48%),
                linear-gradient(145deg, {drop_fill}, {drop_shadow});
    box-shadow: inset 0 -3px 5px #00000022, 0 2px 6px #00000024;
    transform: translateX({"100%" if dark_mode else "0%"});
    animation: {"liquid-right .52s both" if theme_animate and dark_mode else "liquid-left .52s both" if theme_animate else "none"};
}}
.st-key-theme_slide button [data-testid="stMarkdownContainer"] {{
    position: relative; z-index: 1; background: transparent !important;
    width: 100%; text-align: center;
}}
.st-key-theme_slide button p {{
    color: {fg} !important; font-weight: 650 !important;
    font-size: .85rem; white-space: pre; margin: 0 !important;
}}
.st-key-theme_slide button:hover {{ border-color: {accent} !important; }}
.st-key-theme_slide button:focus-visible {{ outline: 2px solid {accent} !important; outline-offset: 3px; }}
@keyframes liquid-right {{
    0% {{ transform: translateX(0%); }}
    45% {{ transform: translateX(55%) scaleX(1.15) scaleY(.86); }}
    78% {{ transform: translateX(105%) scaleX(.95) scaleY(1.05); }}
    100% {{ transform: translateX(100%); }}
}}
@keyframes liquid-left {{
    0% {{ transform: translateX(100%); }}
    45% {{ transform: translateX(45%) scaleX(1.15) scaleY(.86); }}
    78% {{ transform: translateX(-5%) scaleX(.95) scaleY(1.05); }}
    100% {{ transform: translateX(0%); }}
}}
@media (prefers-reduced-motion: reduce) {{
    .st-key-theme_slide button::before {{ animation: none !important; }}
}}

/* HTML tables use the actual selected palette instead of Streamlit's canvas theme. */
.themed-table-scroll {{
    width: 100%; overflow: auto; max-height: 440px;
    border: 1px solid {border}; border-radius: 9px; background: {bg};
}}
.themed-table-scroll table {{
    border-collapse: separate !important; border-spacing: 0;
    width: 100%; min-width: max-content; margin: 0 !important;
    font-size: .85rem; color: {fg} !important; background: {bg} !important;
}}
.themed-table-scroll table :is(th, td) {{
    padding: 9px 11px !important; text-align: left;
    border: 0 !important; border-bottom: 1px solid {border} !important;
    border-right: 1px solid {border} !important;
    color: {fg} !important; background: {bg} !important; white-space: nowrap;
}}
.themed-table-scroll table th {{
    position: sticky; top: 0; z-index: 1; font-weight: 650;
    background: {panel} !important;
}}
.themed-table-scroll table tr:hover td {{ background: {hover} !important; }}
.themed-table-scroll table tr:last-child td {{ border-bottom: 0 !important; }}
.themed-table-scroll table :is(th, td):last-child {{ border-right: 0 !important; }}
</style>
""", unsafe_allow_html=True)

def themed_dataframe(frame):
    # Pandas escapes user-provided names and stock labels before rendering.
    table = frame.to_html(index=False, escape=True, border=0, na_rep="—")
    st.markdown('<div class="themed-table-scroll">' + table + '</div>',
                unsafe_allow_html=True)

def themed_plotly_chart(fig, **kwargs):
    # Explicit layout colors ensure Plotly follows the dashboard control.
    fig.update_layout(paper_bgcolor=bg, plot_bgcolor=bg,
                      font_color=fg, legend_font_color=fg,
                      title_font_color=fg)
    fig.update_xaxes(gridcolor=grid, linecolor=border, tickfont_color=fg,
                     title_font_color=fg, zerolinecolor=border)
    fig.update_yaxes(gridcolor=grid, linecolor=border, tickfont_color=fg,
                     title_font_color=fg, zerolinecolor=border)
    return st.plotly_chart(fig, **kwargs)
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
stock_sectors = {stock: sector for sector, stocks in sector_map.items() for stock in stocks}

def sector_of(stock):
    return stock_sectors.get(stock, "Other")

def inverse_vol(returns):
    # Positive floor prevents division by zero for constant return series.
    sigma = np.maximum(returns.std(ddof=1).to_numpy(dtype=float), 1e-8)
    inverse = 1.0 / sigma
    return inverse / inverse.sum()

def automatic_weights(returns, stocks):
    # Allocate to sectors by inverse volatility, then to stocks within each sector.
    groups = {sector: [s for s in stocks if sector_of(s) == sector]
              for sector in dict.fromkeys(sector_of(s) for s in stocks)}
    within = {}
    sector_returns = {}
    for sector, members in groups.items():
        local = inverse_vol(returns[members])
        within[sector] = dict(zip(members, local))
        sector_returns[sector] = returns[members].to_numpy() @ local
    sector_w = dict(zip(groups, inverse_vol(pd.DataFrame(sector_returns))))
    return np.array([sector_w[sector_of(s)] * within[sector_of(s)][s] for s in stocks])

def allocation_table(p):
    frame = pd.DataFrame({"Stock": p["stocks"],
                          "Sector": [sector_of(s) for s in p["stocks"]],
                          "Weight (%)": p["weights"] * 100,
                          "Investment (PKR)": p["weights"] * p["investment"]})
    return frame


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
    with st.expander(f"Portfolio {pid + 1} · {preset} — allocation settings", expanded=True):
        a, b = st.columns([3, 2])
        name = a.text_input("Portfolio name", value=default_name, key=f"name_{pid}").strip()
        name = name or f"Portfolio {pid + 1}"
        capital = b.number_input("Investment (PKR)", min_value=1000,
                                 value=int(default_investment), step=10000, key=f"capital_{pid}")
        selected = st.multiselect("Stocks", all_stocks, default=default_stocks, key=f"stocks_{pid}")
        mode = st.radio("Weight allocation method",
                        ["Automatic (inverse volatility)", "Equal stock weights",
                         "Manual stock weights", "Manual sector weights"],
                        key=f"allocation_mode_{pid}", horizontal=True)
        if selected:
            raw = None
            if mode == "Automatic (inverse volatility)":
                st.caption("Automatic: lower-volatility sectors receive larger allocations; "
                           "within each sector, lower-volatility stocks receive larger allocations. "
                           "Calculated from the shared historical sample.")
            elif mode == "Equal stock weights":
                raw = np.ones(len(selected))
            elif mode == "Manual stock weights":
                st.caption("Enter a percentage for each stock. If the sum is not 100, inputs are normalized proportionally.")
                cols = st.columns(min(len(selected), 3))
                raw = np.array([cols[i % len(cols)].number_input(
                    f"{stock} (%)", min_value=0.0, max_value=100.0,
                    value=round(100 / len(selected), 2), step=1.0,
                    key=f"manual_stock_{pid}_{stock}") for i, stock in enumerate(selected)])
            else:
                sectors = list(dict.fromkeys(sector_of(s) for s in selected))
                st.caption("Enter sector percentages. Within each sector, its share is split equally among selected stocks.")
                cols = st.columns(min(len(sectors), 3))
                sector_raw = {sector: cols[i % len(cols)].number_input(
                    f"{sector} (%)", min_value=0.0, max_value=100.0,
                    value=round(100 / len(sectors), 2), step=1.0,
                    key=f"manual_sector_{pid}_{sector}") for i, sector in enumerate(sectors)}
                raw = np.array([sector_raw[sector_of(s)] /
                                sum(sector_of(t) == sector_of(s) for t in selected)
                                for s in selected])
            if raw is None or raw.sum() > 0:
                w = None if raw is None else raw / raw.sum()
                if w is not None:
                    st.caption(f"Input total: {raw.sum():.2f}%. Normalized stock weights: " +
                               " · ".join(f"{s} {v:.1%}" for s, v in zip(selected, w))
                               if mode.startswith("Manual") else
                               "Stock weights: " + " · ".join(f"{s} {v:.1%}" for s, v in zip(selected, w)))
                configured.append({"id": pid, "name": name, "label": f"{name} · #{pid + 1}",
                                   "stocks": selected, "weights": w, "investment": capital,
                                   "allocation_mode": mode})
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

for p in configured:
    if p["weights"] is None:
        p["weights"] = automatic_weights(common, p["stocks"])

st.subheader("All portfolio allocations")
st.caption("Every configured portfolio has its own chart. Allocation percentages and PKR amounts "
           "are the actual weights used in its risk calculations.")
allocation_view = st.radio("Pie chart breakdown", ["Sector weights", "Stock weights", "Both"],
                           horizontal=True, key="allocation_view")
sector_colors = dict(zip(sector_map, px.colors.qualitative.Safe))
sector_colors["Other"] = "#888888"
stock_colors = {stock: px.colors.qualitative.Plotly[i % len(px.colors.qualitative.Plotly)]
                for i, stock in enumerate(all_stocks)}

def show_allocation_pie(frame, group, title, colors, key):
    grouped = frame.groupby(group, sort=False, as_index=False)[["Weight (%)", "Investment (PKR)"]].sum()
    grouped = grouped[grouped["Weight (%)"] > 0]
    fig = px.pie(grouped, names=group, values="Weight (%)", hole=0.45,
                 title=title, color=group, color_discrete_map=colors,
                 custom_data=["Investment (PKR)"])
    fig.update_traces(textposition="inside", textinfo="label+percent", sort=False,
                      hovertemplate="%{label}<br>Weight: %{percent:.2%}<br>PKR %{customdata[0]:,.0f}<extra></extra>")
    fig.update_layout(height=320, margin=dict(l=12, r=12, t=45, b=12),
                      legend=dict(orientation="h", y=-0.05))
    themed_plotly_chart(fig, use_container_width=True, key=key)

for start in range(0, len(configured), 2):
    cols = st.columns(2)
    for col, p in zip(cols, configured[start:start + 2]):
        with col:
            with st.container(border=True):
                st.markdown(f"**{p['label']}**")
                st.caption(f"PKR {p['investment']:,.0f} · {p['allocation_mode']}")
                frame = allocation_table(p)
                if allocation_view in ("Sector weights", "Both"):
                    show_allocation_pie(frame, "Sector", "Sector allocation", sector_colors,
                                        f"sector_pie_{p['id']}")
                if allocation_view in ("Stock weights", "Both"):
                    show_allocation_pie(frame, "Stock", "Stock allocation", stock_colors,
                                        f"stock_pie_{p['id']}")
                themed_dataframe(frame.round(2))
                st.caption(f"Total allocated: {p['weights'].sum():.0%}")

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
    rows.append({"Portfolio": p["label"], "Allocation method": p["allocation_mode"], "Stocks": ", ".join(p["stocks"]),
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
themed_dataframe(comparison.round(3))
st.download_button("Download comparison CSV", comparison.to_csv(index=False).encode("utf-8"),
                   file_name="portfolio_comparison.csv", mime="text/csv")

left, right = st.columns(2)
with left:
    fig = px.bar(comparison, x="Portfolio", y=["Annual return (%)", "Annual volatility (%)"],
                 barmode="group", title="Annual return vs volatility",
                 labels={"value": "Percent", "variable": "Metric"})
    themed_plotly_chart(fig, use_container_width=True, key="compare_return_vol")
with right:
    fig = px.bar(comparison, x="Portfolio", y=["VaR (%)", "ES (%)", "Historical VaR (%)"],
                 barmode="group", title="Risk comparison",
                 labels={"value": "Percent of investment", "variable": "Metric"})
    themed_plotly_chart(fig, use_container_width=True, key="compare_risk")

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
themed_plotly_chart(risk_fig, use_container_width=True)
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
    themed_plotly_chart(fig, use_container_width=True)

with right:
    fig2 = px.imshow(rets.corr().round(2), text_auto=True, zmin=-1, zmax=1,
                     color_continuous_scale="RdBu_r", title="Correlation matrix")
    themed_plotly_chart(fig2, use_container_width=True)

st.divider()
st.subheader("Monte Carlo simulation")
st.caption(f"{detail['label']} · PKR {investment:,.0f} initial investment · "
           f"{horizon}-day horizon · {n_sims:,} scenarios · seed {seed}. "
           "Uses the selected portfolio, historical returns, actual weights and common simulation settings.")

@st.cache_data(max_entries=8, show_spinner=False)
def simulation_paths(terminal_returns, daily_vol, horizon, seed, sample_id, capital):
    # Draw a reproducible sample of the existing Monte Carlo outcomes.
    rng = np.random.default_rng(np.random.SeedSequence([int(seed), 27183, int(sample_id)]))
    count = min(40, len(terminal_returns))
    idx = rng.choice(len(terminal_returns), count, replace=False)
    terminal = terminal_returns[idx]
    # Gaussian bridge under the existing additive normal-return model:
    # conditional daily shocks sum to zero, so each path ends at its original outcome.
    shocks = rng.standard_normal((count, horizon)) * daily_vol
    shocks -= shocks.mean(axis=1, keepdims=True)
    paths = np.column_stack((np.zeros(count),
                             np.cumsum(shocks + terminal[:, None] / horizon, axis=1)))
    paths[:, -1] = terminal
    return capital * (1 + paths), idx

if "simulation_sample_id" not in st.session_state:
    st.session_state.simulation_sample_id = 0
if st.button("Show another sample of simulation paths", key="simulation_next_sample"):
    st.session_state.simulation_sample_id += 1

paths, scenario_ids = simulation_paths(port_sim, p_vol, horizon, seed,
                                      st.session_state.simulation_sample_id, investment)
gain_count = int(np.count_nonzero(port_sim >= 0))
loss_count = int(np.count_nonzero(port_sim < 0))
m1, m2, m3 = st.columns(3)
m1.metric("Profit / no loss", f"{gain_count / len(port_sim):.1%}",
          f"{gain_count:,} scenarios")
m2.metric("Loss scenarios", f"{loss_count / len(port_sim):.1%}",
          f"{loss_count:,} scenarios", delta_color="inverse")
m3.metric(f"{conf:.0%} VaR loss", f"PKR {var_mc * investment:,.0f}")

days = np.arange(horizon + 1)
sim_fig = go.Figure()
for scenario_id, path in zip(scenario_ids, paths):
    color = "#169b88" if path[-1] >= investment else "#dc695d"
    sim_fig.add_scatter(
        x=days, y=path, mode="lines+markers" if horizon == 1 else "lines",
        line=dict(color=color, width=1.5), marker=dict(size=5),
        opacity=0.65, showlegend=False, name=f"Scenario {scenario_id + 1}",
        hovertemplate="Day %{x}<br>Portfolio value PKR %{y:,.0f}<extra>%{fullData.name}</extra>",
    )
sim_fig.add_scatter(
    x=[horizon], y=[investment * (1 - var_mc)], mode="markers",
    marker=dict(color="#f08739", size=13, symbol="diamond"),
    name=f"{conf:.0%} VaR ending-value threshold",
    hovertemplate="VaR ending value PKR %{y:,.0f}<extra></extra>",
)
sim_fig.add_hline(y=investment, line_dash="dash", line_color=muted,
                  annotation_text="Initial investment", annotation_font_color=fg)
lo = min(float(paths.min()), float(investment * (1 - var_mc)))
hi = max(float(paths.max()), float(investment * (1 - var_mc)))
padding = max((hi - lo) * 0.06, investment * 0.001)
sim_fig.update_layout(
    height=460, margin=dict(t=65, b=45), hovermode="closest",
    xaxis=dict(title="Horizon (days)", range=[0, horizon + 0.12], dtick=max(1, horizon // 10)),
    yaxis=dict(title="Portfolio value (PKR)", tickformat=",.0f",
               range=[lo - padding, hi + padding]),
    legend=dict(orientation="h", y=-0.19),
    updatemenus=[dict(type="buttons", x=0, y=1.15, xanchor="left", yanchor="top",
                      bgcolor=panel, bordercolor=border, font=dict(color=fg),
                      showactive=False, buttons=[
                          dict(label="▶ Play paths", method="animate",
                               args=[None, dict(mode="immediate", fromcurrent=False,
                                                frame=dict(duration=180, redraw=True),
                                                transition=dict(duration=0))]),
                          dict(label="Pause", method="animate",
                               args=[[None], dict(mode="immediate",
                                                  frame=dict(duration=0, redraw=False),
                                                  transition=dict(duration=0))]),
                      ])],
)
sim_fig.frames = [
    go.Frame(name=str(day), traces=list(range(len(paths))),
             data=[go.Scatter(x=days[:day + 1], y=path[:day + 1]) for path in paths])
    for day in range(horizon + 1)
]
themed_plotly_chart(sim_fig, use_container_width=True, key="monte_carlo_paths")
st.caption(f"Showing {len(paths)} of {len(port_sim):,} simulated paths. Green = ends at or above "
           "initial investment; red = ends below it; orange diamond = ending-value VaR threshold. "
           "The summary uses all scenarios, not just the displayed sample.")
st.caption("Intermediate daily values are conditional Gaussian paths consistent with the original "
           "additive normal-return model; their final values are the actual simulated outcomes used "
           "for VaR and ES. Showing another sample does not change the risk estimates. "
           "Change the common random seed to regenerate market outcomes. These are possible paths, not forecasts.")

st.divider()
st.subheader("Portfolio loss curves")
levels_compare = np.unique(np.append(np.arange(50, 100, .5), [conf * 100, 99.9]))
compare_fig = go.Figure()
for p in results.values():
    loss = np.percentile(-(market @ p["vector"]) * 100, levels_compare)
    compare_fig.add_scatter(x=levels_compare, y=loss, mode="lines", name=p["label"])
compare_fig.add_vline(x=conf * 100, line_dash="dash", annotation_text="VaR confidence")
compare_fig.update_layout(xaxis_title="Loss percentile", yaxis_title="Loss (% of investment)",
                          hovermode="x unified", legend_title="Portfolio")
themed_plotly_chart(compare_fig, use_container_width=True, key="compare_curves")

st.caption("Model assumes normally distributed returns; actual returns may have fat tails. Automatic inverse-volatility allocation is a historical risk heuristic, not a guarantee or an optimized investment recommendation.")
