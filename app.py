import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from datetime import datetime, timedelta

# Nastavení stránky (čistý vzhled optimalizovaný i pro mobil)
st.set_page_config(page_title="Můj AlphaSpread", page_icon="📊", layout="centered")

# Skrytí lišty nástrojů u všech Plotly grafů
PLOT_CONFIG = {"displayModeBar": False}

st.markdown("""
<style>
.badge-green {
    background-color: #0d9488;
    color: white;
    padding: 4px 10px;
    border-radius: 6px;
    font-weight: bold;
    font-size: 0.9em;
    display: inline-block;
}
.badge-red {
    background-color: #dc2626;
    color: white;
    padding: 4px 10px;
    border-radius: 6px;
    font-weight: bold;
    font-size: 0.9em;
    display: inline-block;
}
</style>
""", unsafe_allow_html=True)

# --- POMOCNÉ FUNKCE ---
def fmt_money(val):
    if val is None or pd.isna(val):
        return "N/A"
    abs_val = abs(val)
    sign = "-" if val < 0 else ""
    if abs_val >= 1e12:
        return f"{sign}${abs_val/1e12:.2f}T"
    elif abs_val >= 1e9:
        return f"{sign}${abs_val/1e9:.2f}B"
    elif abs_val >= 1e6:
        return f"{sign}${abs_val/1e6:.1f}M"
    return f"{sign}${abs_val:,.2f}"

def get_row(df, names):
    if df is None or df.empty:
        return None
    for name in names:
        if name in df.index:
            s = df.loc[name].dropna()
            if not s.empty:
                return s
    return None

def get_latest(df, names, default=0.0):
    s = get_row(df, names)
    if s is not None and len(s) > 0:
        return float(s.iloc[0])
    return default

@st.cache_data(ttl=3600)
def load_stock_data(ticker_symbol):
    t = yf.Ticker(ticker_symbol)
    try:
        info = t.info or {}
    except Exception:
        info = {}
    try:
        fast_info = dict(t.fast_info)
    except Exception:
        fast_info = {}
    hist = t.history(period="1y")
    fin = t.financials
    bs = t.balance_sheet
    cf = t.cashflow
    try:
        targets = t.analyst_price_targets
    except Exception:
        targets = None
    try:
        insiders = t.insider_transactions
    except Exception:
        insiders = pd.DataFrame()
    loaded_at = datetime.now().strftime("%d.%m.%Y %H:%M:%S")
    return info, fast_info, hist, fin, bs, cf, targets, insiders, loaded_at

# --- HLAVIČKA A OVLÁDÁNÍ ---
st.title("📊 Vlastní AlphaSpread")

col_search, col_btn = st.columns([3, 1])
with col_search:
    ticker_input = st.text_input("Ticker akcie (např. NVDA, GRAB, APP, MU):", value="NVDA").upper().strip()
with col_btn:
    st.write("")
    st.write("")
    if st.button("🔄 Obnovit"):
        st.cache_data.clear()
        st.rerun()

if not ticker_input:
    st.stop()

with st.spinner(f"Stahuji aktuální data pro {ticker_input}..."):
    try:
        info, fast_info, hist, fin, bs, cf, targets, insiders, loaded_at = load_stock_data(ticker_input)
        price = (
            fast_info.get("lastPrice")
            or info.get("currentPrice")
            or info.get("regularMarketPrice")
            or (float(hist["Close"].iloc[-1]) if not hist.empty else None)
        )
        if price is None:
            st.error("Ticker nebyl nalezen nebo nemá dostupnou cenu.")
            st.stop()
    except Exception as e:
        st.error(f"Chyba při stahování dat: {e}")
        st.stop()

company_name = info.get("shortName") or info.get("longName") or ticker_input
prev_close = (
    fast_info.get("previousClose")
    or info.get("previousClose")
    or (float(hist["Close"].iloc[-2]) if len(hist) >= 2 else price)
)
day_change_pct = ((price - prev_close) / prev_close * 100) if prev_close else 0
color_change = "#0d9488" if day_change_pct >= 0 else "#dc2626"

col_h1, col_h2 = st.columns([2, 1])
with col_h1:
    st.subheader(f"{ticker_input} – {company_name}")
    st.caption(f"Aktualizováno: {loaded_at} | Zdroj: Yahoo Finance")
with col_h2:
    st.markdown(f"<h2 style='text-align:right; margin-bottom:0;'>${price:.2f}</h2>", unsafe_allow_html=True)
    st.markdown(f"<p style='text-align:right; color:{color_change}; font-weight:bold;'>{day_change_pct:+.2f} %</p>", unsafe_allow_html=True)

# --- SPOLEHLIVÉ ZÍSKÁNÍ KLÍČOVÝCH ČÍSEL Z VÝKAZŮ ---
fcf_s = get_row(cf, ["Free Cash Flow"])
base_fcf = float(fcf_s.iloc[0]) if (fcf_s is not None and not fcf_s.empty) else float(info.get("freeCashflow") or 0)

total_debt = float(info.get("totalDebt") or get_latest(bs, ["Total Debt", "Long Term Debt"], 0.0))
total_cash = float(info.get("totalCash") or get_latest(bs, ["Cash Cash Equivalents And Short Term Investments", "Cash And Cash Equivalents"], 0.0))
net_debt = total_debt - total_cash

# Počet akcií: fast_info -> info -> rozvaha -> výsledovka (už nikdy nespadne na 1!)
shares = (
    fast_info.get("shares")
    or info.get("sharesOutstanding")
    or get_latest(bs, ["Ordinary Shares Number", "Share Issued"], 0.0)
    or get_latest(fin, ["Diluted Average Shares", "Basic Average Shares"], 0.0)
)
shares = float(shares) if shares else 0.0
mcap = float(fast_info.get("marketCap") or info.get("marketCap") or (price * shares))

st.divider()

# ==========================================
# 1. VNITŘNÍ HODNOTA (DCF MODEL)
# ==========================================
st.header("1. Vnitřní hodnota (DCF)")

scenario = st.radio("Scénář:", ["Bear Case", "Base Case", "Bull Case"], index=1, horizontal=True)
defaults = {
    "Bear Case": {"growth": 10.0, "wacc": 11.0, "term": 2.5},
    "Base Case": {"growth": 18.0, "wacc": 10.0, "term": 3.0},
    "Bull Case": {"growth": 25.0, "wacc": 9.0, "term": 3.5},
}

with st.expander("⚙️ Upravit předpoklady DCF"):
    g_rate = st.slider("Roční růst FCF prvních 5 let (%)", 0.0, 50.0, defaults[scenario]["growth"], 0.5) / 100
    wacc = st.slider("Diskontní sazba WACC (%)", 6.0, 16.0, defaults[scenario]["wacc"], 0.5) / 100
    term_g = st.slider("Terminální růst (%)", 1.0, 5.0, defaults[scenario]["term"], 0.25) / 100
    st.caption(f"Výchozí FCF: {fmt_money(base_fcf)} | Čistý dluh: {fmt_money(net_debt)} | Akcií: {shares/1e9:.2f}B" if shares >= 1e9 else f"Výchozí FCF: {fmt_money(base_fcf)} | Čistý dluh: {fmt_money(net_debt)} | Akcií: {shares/1e6:.1f}M")

if base_fcf > 0 and shares > 0 and wacc > term_g:
    pv_fcfs = 0
    curr_fcf = base_fcf
    for yr in range(1, 6):
        curr_fcf *= (1 + g_rate)
        pv_fcfs += curr_fcf / ((1 + wacc) ** yr)
    term_val = (curr_fcf * (1 + term_g)) / (wacc - term_g)
    pv_term = term_val / ((1 + wacc) ** 5)
    equity_val = pv_fcfs + pv_term - net_debt
    intrinsic_val = max(equity_val / shares, 0)

    if intrinsic_val >= price:
        diff_pct = (intrinsic_val - price) / intrinsic_val * 100
        st.markdown(f"## ${intrinsic_val:.2f} <span class='badge-green'>Podhodnoceno o {diff_pct:.0f} %</span>", unsafe_allow_html=True)
    else:
        over_pct = (price - intrinsic_val) / intrinsic_val * 100 if intrinsic_val > 0 else 100
        st.markdown(f"## ${intrinsic_val:.2f} <span class='badge-red'>Nadhodnoceno o {over_pct:.0f} %</span>", unsafe_allow_html=True)

    fig_dcf = go.Figure()
    fig_dcf.add_trace(go.Bar(
        y=["Tržní cena", "Vnitřní hodnota"],
        x=[price, intrinsic_val],
        orientation="h",
        marker_color=["#94a3b8", "#0d9488" if intrinsic_val >= price else "#dc2626"],
        text=[f"${price:.2f}", f"${intrinsic_val:.2f}"],
        textposition="inside"
    ))
    fig_dcf.update_layout(height=160, margin=dict(l=10, r=10, t=10, b=10), xaxis_title="USD")
    st.plotly_chart(fig_dcf, use_container_width=True, config=PLOT_CONFIG)
else:
    st.warning("Firma má záporné FCF nebo chybí počet akcií – standardní DCF nelze spolehlivě spočítat.")

st.divider()

# ==========================================
# 2. VÝHLED ANALYTIKŮ (PRICE FORECAST)
# ==========================================
st.header("2. Výhled ceny (12 měsíců)")
t_high = info.get("targetHighPrice") or (targets.get("high") if isinstance(targets, dict) else None)
t_mean = info.get("targetMeanPrice") or (targets.get("mean") if isinstance(targets, dict) else None)
t_low = info.get("targetLowPrice") or (targets.get("low") if isinstance(targets, dict) else None)
n_analysts = info.get("numberOfAnalystOpinions")

if t_mean and not hist.empty:
    upside = (t_mean - price) / price * 100
    badge_cls = "badge-green" if upside >= 0 else "badge-red"
    if n_analysts:
        st.markdown(f"Průměrný cíl od **{n_analysts} analytiků** z Wall Street:")
    else:
        st.markdown("Průměrný 12měsíční cíl analytiků z Wall Street:")
    st.markdown(f"## ${t_mean:.2f} <span class='{badge_cls}'>{upside:+.0f} %</span>", unsafe_allow_html=True)

    last_date = hist.index[-1]
    future_date = last_date + timedelta(days=365)

    fig_fc = go.Figure()
    fig_fc.add_trace(go.Scatter(x=hist.index, y=hist["Close"], mode="lines", name="Cena", line=dict(color="#475569", width=2)))
    if t_high:
        fig_fc.add_trace(go.Scatter(x=[last_date, future_date], y=[price, t_high], mode="lines+markers+text",
                                    line=dict(dash="dot", color="#0d9488"), text=["", f"Max ${t_high:.2f}"], textposition="middle right"))
    fig_fc.add_trace(go.Scatter(x=[last_date, future_date], y=[price, t_mean], mode="lines+markers+text",
                                line=dict(dash="dash", color="#2563eb", width=2), text=["", f"Průměr ${t_mean:.2f}"], textposition="middle right"))
    if t_low:
        fig_fc.add_trace(go.Scatter(x=[last_date, future_date], y=[price, t_low], mode="lines+markers+text",
                                    line=dict(dash="dot", color="#dc2626"), text=["", f"Min ${t_low:.2f}"], textposition="middle right"))

    fig_fc.update_layout(height=300, margin=dict(l=10, r=85, t=15, b=15), showlegend=False)
    st.plotly_chart(fig_fc, use_container_width=True, config=PLOT_CONFIG)
else:
    st.info("Cílové ceny analytiků jsou u Yahoo Finance dočasně omezené nebo nedostupné.")

st.divider()

# ==========================================
# 3. SKÓRE ZISKOVOSTI A SOLVENTNOSTI
# ==========================================
st.header("3. Ziskovost a finanční zdraví")

rev_s = get_row(fin, ["Total Revenue", "Operating Revenue"])
gross_s = get_row(fin, ["Gross Profit"])
op_inc_s = get_row(fin, ["Operating Income", "EBIT"])
net_inc_s = get_row(fin, ["Net Income", "Net Income Common Stockholders"])
ebitda_s = get_row(fin, ["EBITDA", "Normalized EBITDA"])
eps_s = get_row(fin, ["Diluted EPS", "Basic EPS"])
int_exp_s = get_row(fin, ["Interest Expense", "Interest Expense Non Operating"])

assets_s = get_row(bs, ["Total Assets"])
liab_s = get_row(bs, ["Total Liabilities Net Minority Interest", "Total Liab"])
curr_assets_s = get_row(bs, ["Current Assets"])
curr_liab_s = get_row(bs, ["Current Liabilities"])
equity_s = get_row(bs, ["Stockholders Equity", "Total Equity Gross Minority Interest"])
ret_earn_s = get_row(bs, ["Retained Earnings"])

rev_latest = float(rev_s.iloc[0]) if rev_s is not None and len(rev_s) else 0
net_latest = float(net_inc_s.iloc[0]) if net_inc_s is not None and len(net_inc_s) else 0
ebit = float(op_inc_s.iloc[0]) if op_inc_s is not None and len(op_inc_s) else 0
ebitda_latest = float(ebitda_s.iloc[0]) if ebitda_s is not None and len(ebitda_s) else 0
eq_latest = float(equity_s.iloc[0]) if equity_s is not None and len(equity_s) else 0

# Vlastní výpočet ROE, pokud info selže
roe_info = info.get("returnOnEquity")
roe = (roe_info * 100) if roe_info is not None else ((net_latest / eq_latest * 100) if eq_latest > 0 else 0.0)
fcf_margin = (base_fcf / rev_latest * 100) if rev_latest > 0 else 0.0
invested_cap = total_debt + eq_latest - total_cash
roic = (ebit * 0.79 / invested_cap * 100) if invested_cap > 0 else 0.0

prof_score = int(round(min(35, max(0, roic * 1.4)) + min(30, max(0, roe * 1.0)) + min(35, max(0, fcf_margin * 1.2))))

int_exp = abs(float(int_exp_s.iloc[0])) if int_exp_s is not None and len(int_exp_s) else 0
int_cov = (ebit / int_exp) if int_exp > 0 else (99.0 if ebit > 0 else 0.0)
curr_ratio = info.get("currentRatio") or (
    float(curr_assets_s.iloc[0]) / float(curr_liab_s.iloc[0])
    if (curr_assets_s is not None and curr_liab_s is not None and float(curr_liab_s.iloc[0]) > 0) else 0
)

z_score = None
if all(x is not None and len(x) > 0 for x in [assets_s, liab_s, curr_assets_s, curr_liab_s, ret_earn_s]):
    ta, tl = float(assets_s.iloc[0]), float(liab_s.iloc[0])
    wc = float(curr_assets_s.iloc[0]) - float(curr_liab_s.iloc[0])
    re = float(ret_earn_s.iloc[0])
    if ta > 0 and tl > 0:
        z_score = 1.2*(wc/ta) + 1.4*(re/ta) + 3.3*(ebit/ta) + 0.6*(mcap/tl) + 1.0*(rev_latest/ta)

solv_score = (35 if int_cov >= 10 else (20 if int_cov >= 3 else 5)) + \
             (35 if (z_score and z_score >= 3.0) else (20 if (z_score and z_score >= 1.8) else 10)) + \
             (30 if curr_ratio >= 1.5 else (18 if curr_ratio >= 1.0 else 5))

c1, c2 = st.columns(2)
with c1:
    st.metric("Profitability Score", f"{prof_score} / 100")
    st.write(f"{'✅' if roic > 15 else '⚠️'} ROIC: **{roic:.1f} %**")
    st.write(f"{'✅' if roe > 15 else '⚠️'} ROE: **{roe:.1f} %**")
    st.write(f"{'✅' if fcf_margin > 15 else '⚠️'} FCF Marže: **{fcf_margin:.1f} %**")
with c2:
    st.metric("Solvency Score", f"{solv_score} / 100")
    st.write(f"{'✅' if int_cov > 5 else '⚠️'} Úrokové krytí: **{int_cov:.1f}×**")
    if z_score is not None:
        st.write(f"{'✅' if z_score > 3 else '⚠️'} Altman Z-Score: **{z_score:.2f}**")
    st.write(f"{'✅' if curr_ratio > 1.2 else '⚠️'} Běžná likvidita: **{curr_ratio:.2f}**")

st.divider()

# ==========================================
# 4. VÝVOJ MARŽÍ V ČASE
# ==========================================
st.header("4. Vývoj marží v čase (%)")

if rev_s is not None and not rev_s.empty:
    rev_sorted = rev_s.sort_index()
    years_m = [str(d.year) for d in rev_sorted.index]

    fig_m = go.Figure()
    margin_items = [
        ("Hrubá marže", gross_s, "#0d9488"),
        ("Provozní marže", op_inc_s, "#2563eb"),
        ("Čistá marže", net_inc_s, "#7c3aed"),
        ("FCF marže", fcf_s, "#f59e0b"),
    ]

    for label, s_data, color in margin_items:
        if s_data is not None and not s_data.empty:
            aligned = s_data.reindex(rev_sorted.index)
            m_vals = (aligned / rev_sorted * 100).round(1)
            fig_m.add_trace(go.Scatter(
                x=years_m, y=m_vals, mode="lines+markers+text", name=label,
                line=dict(color=color, width=3),
                text=[f"{v:.1f}%" if pd.notna(v) else "" for v in m_vals],
                textposition="top center"
            ))

    fig_m.add_hline(y=0, line_dash="dash", line_color="#94a3b8")
    fig_m.update_layout(height=350, margin=dict(l=10, r=10, t=20, b=10), yaxis_title="%", legend=dict(orientation="h", y=-0.2))
    st.plotly_chart(fig_m, use_container_width=True, config=PLOT_CONFIG)
else:
    st.info("Data pro výpočet marží nejsou dostupná.")

st.divider()

# ==========================================
# 5. FINANČNÍ GRAFY (TRŽBY, ZISKY, FCF, EPS)
# ==========================================
st.header("5. Finanční výkonnost a EPS")

def plot_bar_card(title, series, is_eps=False):
    if series is None or series.empty:
        return
    s = series.sort_index()
    years = [str(d.year) for d in s.index]
    vals = s.values
    latest = vals[-1]
    yoy = ((vals[-1] - vals[-2]) / abs(vals[-2]) * 100) if len(vals) >= 2 and vals[-2] != 0 else None

    col_a, col_b = st.columns([2, 1])
    with col_a:
        val_str = f"${latest:.2f}" if is_eps else fmt_money(latest)
        st.subheader(f"{title}: {val_str}")
    with col_b:
        if yoy is not None:
            st.markdown(f"<p style='text-align:right; font-weight:bold; color:{'#0d9488' if yoy>=0 else '#dc2626'};'>YoY: {yoy:+.1f} %</p>", unsafe_allow_html=True)

    colors = ["#3b82f6" if v >= 0 else "#ef4444" for v in vals]
    texts = [f"${v:.2f}" if is_eps else fmt_money(v) for v in vals]
    fig = go.Figure(go.Bar(x=years, y=vals, marker_color=colors, text=texts, textposition="outside"))
    fig.update_layout(height=230, margin=dict(l=10, r=10, t=25, b=10), yaxis_visible=False)
    st.plotly_chart(fig, use_container_width=True, config=PLOT_CONFIG)

plot_bar_card("Tržby (Revenue)", rev_s)
plot_bar_card("Provozní zisk (Operating Income)", op_inc_s)
plot_bar_card("Čistý zisk (Net Income)", net_inc_s)
plot_bar_card("Volný peněžní tok (FCF)", fcf_s)
plot_bar_card("Zisk na akcii (Diluted EPS)", eps_s, is_eps=True)

st.divider()

# ==========================================
# 6. OCEŇOVACÍ NÁSOBKY (DOPOČÍTANÉ Z VÝKAZŮ)
# ==========================================
st.header("6. Oceňovací násobky")

pe = info.get("trailingPE") or ((mcap / net_latest) if (mcap > 0 and net_latest > 0) else None)
f_pe = info.get("forwardPE")
ps = info.get("priceToSalesTrailing12Months") or ((mcap / rev_latest) if (mcap > 0 and rev_latest > 0) else None)
p_fcf = (mcap / base_fcf) if (mcap > 0 and base_fcf > 0) else None
ev = mcap + net_debt
ev_ebitda = info.get("enterpriseToEbitda") or ((ev / ebitda_latest) if (ev > 0 and ebitda_latest > 0) else None)

m1, m2, m3, m4, m5 = st.columns(5)
m1.metric("P/E", f"{pe:.1f}×" if pe else "N/A")
m2.metric("Fwd P/E", f"{f_pe:.1f}×" if f_pe else "N/A")
m3.metric("P/S", f"{ps:.1f}×" if ps else "N/A")
m4.metric("P/FCF", f"{p_fcf:.1f}×" if p_fcf else "N/A")
m5.metric("EV/EBITDA", f"{ev_ebitda:.1f}×" if ev_ebitda else "N/A")

st.divider()

# ==========================================
# 7. INSIDER TRADING
# ==========================================
st.header("7. Insider Trading")

if insiders is not None and not insiders.empty:
    df_ins = insiders.copy()
    text_col = "Text" if "Text" in df_ins.columns else ("Transaction" if "Transaction" in df_ins.columns else None)
    val_col = "Value" if "Value" in df_ins.columns else None

    if text_col and val_col:
        df_ins[val_col] = pd.to_numeric(df_ins[val_col], errors="coerce").fillna(0)
        buys = df_ins[df_ins[text_col].astype(str).str.contains("Purchase|Buy", case=False, na=False)]
        sells = df_ins[df_ins[text_col].astype(str).str.contains("Sale|Sell", case=False, na=False)]

        col_i1, col_i2 = st.columns(2)
        with col_i1:
            st.metric("Prodeje insiderů", fmt_money(sells[val_col].sum()), delta_color="off")
        with col_i2:
            st.metric("Nákupy insiderů", fmt_money(buys[val_col].sum()), delta_color="off")

    st.dataframe(df_ins.head(10), use_container_width=True)
else:
    st.info("Pro tuto akcii nebyly v bezplatném rozhraní nalezeny nedávné insider transakce.")

st.caption("Vzdělávací a analytický nástroj, nikoliv investiční doporučení.")
