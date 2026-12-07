import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from datetime import datetime, timedelta

# ==========================================
# NASTAVENÍ STRÁNKY A MODERNÍ ALPHASPREAD CSS
# ==========================================
st.set_page_config(
    page_title="AlphaTerminal | Analýza akcií",
    page_icon="📊",
    layout="centered",
    initial_sidebar_state="collapsed"
)

PLOT_CONFIG = {"displayModeBar": False}

st.markdown("""
<style>
/* Čisté světlé pozadí jako na AlphaSpread (čitelné i v Dark Mode mobilu) */
.stApp {
    background-color: #f3f5f9 !important;
    color: #0f172a !important;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
}

/* Skrytí zbytečného horního pruhu a patičky Streamlitu */
#MainMenu {visibility: hidden;}
footer {visibility: hidden;}
header {background-color: transparent !important;}

/* Styl bílých zaoblených karet pro všechny st.container(border=True) */
[data-testid="stVerticalBlockBorderWrapper"] {
    background-color: #ffffff !important;
    border-radius: 18px !important;
    border: 1px solid #e6eaf2 !important;
    box-shadow: 0 4px 18px rgba(15, 23, 42, 0.04) !important;
    padding: 18px 20px !important;
    margin-bottom: 14px !important;
}

/* Nadpisy a texty */
h1, h2, h3, h4, p, span, label, div {
    color: #0f172a;
}
.muted {
    color: #64748b !important;
    font-size: 0.88rem;
}
.section-title {
    font-size: 1.15rem;
    font-weight: 700;
    color: #0f172a;
    margin-bottom: 2px;
    letter-spacing: -0.01em;
}
.big-num {
    font-size: 2.2rem;
    font-weight: 800;
    color: #1e293b;
    line-height: 1.1;
    letter-spacing: -0.02em;
}

/* Barevné štítky (pills) */
.pill-green {
    background-color: #0d9488;
    color: #ffffff !important;
    padding: 4px 11px;
    border-radius: 8px;
    font-weight: 700;
    font-size: 0.85rem;
    display: inline-block;
}
.pill-green-soft {
    background-color: #dcfce7;
    color: #15803d !important;
    padding: 4px 10px;
    border-radius: 8px;
    font-weight: 700;
    font-size: 0.85rem;
    display: inline-block;
}
.pill-red {
    background-color: #dc2626;
    color: #ffffff !important;
    padding: 4px 11px;
    border-radius: 8px;
    font-weight: 700;
    font-size: 0.85rem;
    display: inline-block;
}
.pill-red-soft {
    background-color: #fee2e2;
    color: #b91c1c !important;
    padding: 4px 10px;
    border-radius: 8px;
    font-weight: 700;
    font-size: 0.85rem;
    display: inline-block;
}
.pill-gray {
    background-color: #f1f5f9;
    color: #475569 !important;
    padding: 4px 10px;
    border-radius: 8px;
    font-weight: 600;
    font-size: 0.8rem;
    display: inline-block;
    margin-right: 6px;
    margin-bottom: 4px;
}

/* Check-row položky ve skóre kartách */
.check-item {
    display: flex;
    justify-content: space-between;
    align-items: center;
    background: #f8fafc;
    border: 1px solid #eef2f6;
    border-radius: 10px;
    padding: 8px 12px;
    margin-bottom: 7px;
    font-size: 0.88rem;
}

/* Malé dlaždice pro násobky */
.metric-tile {
    background: #f8fafc;
    border: 1px solid #eef2f6;
    border-radius: 12px;
    padding: 12px 10px;
    text-align: center;
    margin-bottom: 8px;
}
.metric-tile-label {
    font-size: 0.75rem;
    font-weight: 600;
    color: #64748b !important;
    text-transform: uppercase;
    letter-spacing: 0.03em;
}
.metric-tile-val {
    font-size: 1.25rem;
    font-weight: 800;
    color: #0f172a !important;
    margin-top: 2px;
}

/* Úprava inputu a tlačítek */
div[data-baseweb="input"] {
    border-radius: 12px !important;
    background-color: #ffffff !important;
}
.stButton > button {
    border-radius: 12px !important;
    font-weight: 600 !important;
    border: 1px solid #cbd5e1 !important;
    background-color: #ffffff !important;
    color: #0f172a !important;
}
</style>
""", unsafe_allow_html=True)

# ==========================================
# POMOCNÉ FUNKCE
# ==========================================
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

def get_ttm(q_df, a_df, names, fallback=0.0):
    """Spočítá TTM (poslední 4 kvartály), případně použije poslední roční údaj."""
    qs = get_row(q_df, names)
    if qs is not None and len(qs) >= 4:
        return float(qs.iloc[:4].sum())
    as_ = get_row(a_df, names)
    if as_ is not None and len(as_) > 0:
        return float(as_.iloc[0])
    return float(fallback or 0.0)

def calc_cagr(series):
    if series is None or len(series) < 2:
        return None
    s = series.sort_index()
    start_val, end_val = float(s.iloc[0]), float(s.iloc[-1])
    years = max((s.index[-1] - s.index[0]).days / 365.25, 1.0)
    if start_val > 0 and end_val > 0:
        return ((end_val / start_val) ** (1 / years) - 1) * 100
    return None

@st.cache_data(ttl=1800)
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
    q_fin = t.quarterly_financials
    bs = t.balance_sheet
    q_bs = t.quarterly_balance_sheet
    cf = t.cashflow
    q_cf = t.quarterly_cashflow

    try:
        targets = t.analyst_price_targets
    except Exception:
        targets = None
    try:
        rec_summary = t.recommendations_summary
    except Exception:
        rec_summary = pd.DataFrame()
    try:
        insiders = t.insider_transactions
    except Exception:
        insiders = pd.DataFrame()

    loaded_at = datetime.now().strftime("%d.%m.%Y %H:%M")
    return info, fast_info, hist, fin, q_fin, bs, q_bs, cf, q_cf, targets, rec_summary, insiders, loaded_at

# ==========================================
# HORNÍ VYHLEDÁVÁNÍ
# ==========================================
col_s1, col_s2 = st.columns([3.2, 1])
with col_s1:
    ticker_input = st.text_input(
        "Vyhledat akcii",
        value="APP",
        placeholder="Zadej ticker (např. APP, NVDA, GRAB, MU, AMZN)",
        label_visibility="collapsed"
    ).upper().strip()
with col_s2:
    if st.button("🔄 Obnovit", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

if not ticker_input:
    st.stop()

with st.spinner(f"Načítám aktuální tržní data pro {ticker_input}..."):
    try:
        (info, fast_info, hist, fin, q_fin, bs, q_bs, cf, q_cf,
         targets, rec_summary, insiders, loaded_at) = load_stock_data(ticker_input)

        price = (
            fast_info.get("lastPrice")
            or info.get("currentPrice")
            or info.get("regularMarketPrice")
            or (float(hist["Close"].iloc[-1]) if not hist.empty else None)
        )
        if price is None:
            st.error(f"Ticker **{ticker_input}** nebyl nalezen. Zkontroluj překlep (např. `NVDA`, `APP`, `GRAB`).")
            st.stop()
    except Exception as e:
        st.error(f"Nepodařilo se načíst data: {e}")
        st.stop()

# ==========================================
# ZÁKLADNÍ FINANČNÍ DATA (TTM + ROZVAHA)
# ==========================================
company_name = info.get("shortName") or info.get("longName") or ticker_input
sector = info.get("sector")
industry = info.get("industry")
currency = fast_info.get("currency") or info.get("currency") or "USD"

prev_close = (
    fast_info.get("previousClose")
    or info.get("previousClose")
    or (float(hist["Close"].iloc[-2]) if len(hist) >= 2 else price)
)
day_change = price - prev_close
day_change_pct = (day_change / prev_close * 100) if prev_close else 0.0

# Akcie v oběhu a tržní kapitalizace (víceúrovňová pojistka)
shares = (
    fast_info.get("shares")
    or info.get("sharesOutstanding")
    or get_latest(q_bs, ["Ordinary Shares Number", "Share Issued"], 0.0)
    or get_latest(bs, ["Ordinary Shares Number", "Share Issued"], 0.0)
    or get_latest(fin, ["Diluted Average Shares", "Basic Average Shares"], 0.0)
)
shares = float(shares) if shares else 0.0
mcap = float(fast_info.get("marketCap") or info.get("marketCap") or (price * shares))

# Rozvaha (preferujeme nejnovější kvartál)
active_bs = q_bs if (q_bs is not None and not q_bs.empty) else bs
total_debt = float(info.get("totalDebt") or get_latest(active_bs, ["Total Debt", "Long Term Debt"], 0.0))
total_cash = float(info.get("totalCash") or get_latest(active_bs, ["Cash Cash Equivalents And Short Term Investments", "Cash And Cash Equivalents"], 0.0))
net_debt = total_debt - total_cash
ev = mcap + net_debt

# TTM hodnoty (posledních 12 měsíců)
rev_ttm = get_ttm(q_fin, fin, ["Total Revenue", "Operating Revenue"], info.get("totalRevenue"))
gross_ttm = get_ttm(q_fin, fin, ["Gross Profit"], info.get("grossProfits"))
ebit_ttm = get_ttm(q_fin, fin, ["Operating Income", "EBIT"], 0.0)
net_ttm = get_ttm(q_fin, fin, ["Net Income", "Net Income Common Stockholders"], info.get("netIncomeToCommon"))
ebitda_ttm = get_ttm(q_fin, fin, ["EBITDA", "Normalized EBITDA"], info.get("ebitda"))
fcf_ttm = get_ttm(q_cf, cf, ["Free Cash Flow"], info.get("freeCashflow"))
int_exp_ttm = abs(get_ttm(q_fin, fin, ["Interest Expense", "Interest Expense Non Operating"], 0.0))

# Historické řady
rev_s = get_row(fin, ["Total Revenue", "Operating Revenue"])
gross_s = get_row(fin, ["Gross Profit"])
op_inc_s = get_row(fin, ["Operating Income", "EBIT"])
net_inc_s = get_row(fin, ["Net Income", "Net Income Common Stockholders"])
fcf_s = get_row(cf, ["Free Cash Flow"])
eps_s = get_row(fin, ["Diluted EPS", "Basic EPS"])
shares_s = get_row(bs, ["Ordinary Shares Number", "Share Issued"])

# ==========================================
# KARTA 0: HLAVIČKA AKCIE + 52W ROZPĚTÍ
# ==========================================
with st.container(border=True):
    hc1, hc2 = st.columns([2.2, 1.3])
    with hc1:
        st.markdown(f"<div style='font-size:1.55rem; font-weight:800; line-height:1.15;'>{ticker_input} <span style='font-weight:500; color:#64748b; font-size:1.05rem;'>{company_name}</span></div>", unsafe_allow_html=True)
        tags_html = ""
        if sector:
            tags_html += f"<span class='pill-gray'>{sector}</span>"
        if industry:
            tags_html += f"<span class='pill-gray'>{industry}</span>"
        tags_html += f"<span class='pill-gray'>MCap {fmt_money(mcap)}</span>"
        st.markdown(f"<div style='margin-top:8px;'>{tags_html}</div>", unsafe_allow_html=True)

    with hc2:
        pill_cls = "pill-green-soft" if day_change_pct >= 0 else "pill-red-soft"
        arrow = "▲" if day_change_pct >= 0 else "▼"
        st.markdown(f"""
        <div style="text-align:right;">
            <div style="font-size:1.75rem; font-weight:800; line-height:1.1;">${price:,.2f}</div>
            <div style="margin-top:5px;"><span class="{pill_cls}">{arrow} {day_change_pct:+.2f}%</span></div>
            <div class="muted" style="font-size:0.74rem; margin-top:4px;">{loaded_at} • {currency}</div>
        </div>
        """, unsafe_allow_html=True)

    # 52týdenní rozpětí
    low_52 = fast_info.get("yearLow") or info.get("fiftyTwoWeekLow") or (float(hist["Low"].min()) if not hist.empty else None)
    high_52 = fast_info.get("yearHigh") or info.get("fiftyTwoWeekHigh") or (float(hist["High"].max()) if not hist.empty else None)
    if low_52 and high_52 and high_52 > low_52:
        pos_pct = min(max((price - low_52) / (high_52 - low_52) * 100, 0), 100)
        st.markdown(f"""
        <div style="margin-top:14px;">
            <div style="display:flex; justify-content:space-between; font-size:0.78rem; color:#64748b; font-weight:600;">
                <span>52T min: ${low_52:,.2f}</span>
                <span>Pozice v ročním rozpětí ({pos_pct:.0f}%)</span>
                <span>52T max: ${high_52:,.2f}</span>
            </div>
            <div style="position:relative; height:8px; background:#e2e8f0; border-radius:99px; margin-top:5px;">
                <div style="width:{pos_pct:.1f}%; height:100%; background:linear-gradient(90deg, #3b82f6, #0d9488); border-radius:99px;"></div>
                <div style="position:absolute; left:calc({pos_pct:.1f}% - 6px); top:-3px; width:14px; height:14px; background:#0f172a; border:2px solid #fff; border-radius:50%; box-shadow:0 1px 4px rgba(0,0,0,0.25);"></div>
            </div>
        </div>
        """, unsafe_allow_html=True)

# ==========================================
# KARTA 1: VNITŘNÍ HODNOTA (ALPHASPREAD DCF)
# ==========================================
with st.container(border=True):
    st.markdown(f"<div class='section-title'>{ticker_input} Intrinsic Value (DCF)</div>", unsafe_allow_html=True)
    st.markdown("<div class='muted' style='margin-bottom:10px;'>Výpočet z TTM volného peněžního toku (FCF) na 5 let + terminální hodnota</div>", unsafe_allow_html=True)

    # Chytrý odhad výchozího růstu podle skutečné historie firmy
    hist_rev_cagr = calc_cagr(rev_s)
    est_growth = info.get("revenueGrowth")
    if est_growth is not None:
        base_g_auto = float(np.clip(est_growth * 100 * 0.75, 6.0, 26.0))
    elif hist_rev_cagr is not None:
        base_g_auto = float(np.clip(hist_rev_cagr * 0.65, 6.0, 24.0))
    else:
        base_g_auto = 14.0
    base_g_auto = round(base_g_auto * 2) / 2

    # Beta pro realističtější WACC
    beta = float(info.get("beta") or 1.15)
    base_wacc_auto = round(float(np.clip(7.5 + beta * 2.2, 8.5, 12.5)) * 2) / 2

    scenario = st.radio("Scénář", ["Bear Case", "Base Case", "Bull Case"], index=1, horizontal=True, label_visibility="collapsed")

    scen_map = {
        "Bear Case": {"g": max(base_g_auto * 0.6, 3.0), "wacc": min(base_wacc_auto + 1.5, 14.0), "tg": 2.5},
        "Base Case": {"g": base_g_auto, "wacc": base_wacc_auto, "tg": 3.0},
        "Bull Case": {"g": min(base_g_auto * 1.35, 35.0), "wacc": max(base_wacc_auto - 1.0, 7.5), "tg": 3.5},
    }

    with st.expander("⚙️ Upravit předpoklady DCF (všechny vstupy)"):
        g_rate = st.slider("Roční růst FCF (roky 1–5) %", 0.0, 45.0, float(round(scen_map[scenario]["g"] * 2) / 2), 0.5) / 100
        wacc = st.slider("Diskontní sazba WACC %", 6.5, 16.0, float(scen_map[scenario]["wacc"]), 0.5) / 100
        term_g = st.slider("Terminální růst %", 1.5, 4.5, float(scen_map[scenario]["tg"]), 0.25) / 100
        st.caption(f"TTM FCF: **{fmt_money(fcf_ttm)}** | Čistý dluh: **{fmt_money(net_debt)}** | Akcií: **{shares/1e9:.2f}B**" if shares >= 1e9 else f"TTM FCF: **{fmt_money(fcf_ttm)}** | Čistý dluh: **{fmt_money(net_debt)}** | Akcií: **{shares/1e6:.1f}M**")

    if fcf_ttm > 0 and shares > 0 and wacc > term_g:
        pv_fcfs = 0.0
        curr_fcf = fcf_ttm
        for yr in range(1, 6):
            # Postupné mírné zpomalování růstu (realističtější než plochý růst)
            yr_g = g_rate * (1 - 0.06 * (yr - 1))
            curr_fcf *= (1 + yr_g)
            pv_fcfs += curr_fcf / ((1 + wacc) ** yr)

        term_val = (curr_fcf * (1 + term_g)) / (wacc - term_g)
        pv_term = term_val / ((1 + wacc) ** 5)
        equity_val = pv_fcfs + pv_term - net_debt
        intrinsic_val = max(equity_val / shares, 0.01)

        is_under = intrinsic_val >= price
        if is_under:
            diff_pct = (intrinsic_val - price) / intrinsic_val * 100
            badge_html = f"<span class='pill-green'>Podhodnoceno o {diff_pct:.0f}%</span>"
            bar_color = "#5eead4"
            bar_accent = "#0d9488"
            verdict_text = f"Podle <b>{scenario}</b> je vnitřní hodnota <b>${intrinsic_val:,.2f}</b>. Oproti tržní ceně <b>${price:,.2f}</b> akcie působí <b style='color:#0d9488;'>podhodnoceně o {diff_pct:.0f}%</b>."
        else:
            diff_pct = (price - intrinsic_val) / intrinsic_val * 100
            badge_html = f"<span class='pill-red'>Nadhodnoceno o {diff_pct:.0f}%</span>"
            bar_color = "#fca5a5"
            bar_accent = "#dc2626"
            verdict_text = f"Podle <b>{scenario}</b> je vnitřní hodnota <b>${intrinsic_val:,.2f}</b>. Oproti tržní ceně <b>${price:,.2f}</b> akcie působí <b style='color:#dc2626;'>nadhodnoceně o {diff_pct:.0f}%</b>."

        max_bar = max(intrinsic_val, price)
        iv_w = intrinsic_val / max_bar * 100
        pr_w = price / max_bar * 100
        overlap_w = min(iv_w, pr_w)

        st.markdown(f"""
        <div style="display:flex; justify-content:space-between; align-items:center; margin-top:6px; margin-bottom:14px;">
            <div class="big-num">${intrinsic_val:,.2f}</div>
            <div>{badge_html}</div>
        </div>

        <!-- AlphaSpread styl srovnávacích pruhů -->
        <div style="margin-bottom:10px;">
            <div style="position:relative; height:34px; background:#f1f5f9; border-radius:8px; overflow:hidden;">
                <div style="width:{iv_w:.1f}%; height:100%; background:{'#64748b' if not is_under else bar_color}; border-radius:8px; position:relative;">
                    <div style="width:{(overlap_w/iv_w*100) if iv_w>0 else 0:.1f}%; height:100%; background:#5b7493;"></div>
                </div>
                <div style="position:absolute; top:7px; left:12px; color:#ffffff; font-weight:700; font-size:0.85rem;">Intrinsic Value</div>
                <div style="position:absolute; top:7px; right:12px; color:#0f172a; font-weight:700; font-size:0.85rem;">${intrinsic_val:,.2f}</div>
            </div>
        </div>
        <div style="margin-bottom:14px;">
            <div style="position:relative; height:34px; background:#f1f5f9; border-radius:8px; overflow:hidden;">
                <div style="width:{pr_w:.1f}%; height:100%; background:{'#94a3b8' if is_under else bar_color}; border-radius:8px; position:relative;">
                    <div style="width:{(overlap_w/pr_w*100) if pr_w>0 else 0:.1f}%; height:100%; background:#94a3b8;"></div>
                </div>
                <div style="position:absolute; top:7px; left:12px; color:#ffffff; font-weight:700; font-size:0.85rem;">Tržní cena</div>
                <div style="position:absolute; top:7px; right:12px; color:#0f172a; font-weight:700; font-size:0.85rem;">${price:,.2f}</div>
            </div>
        </div>

        <p style="font-size:0.9rem; color:#334155; line-height:1.5; margin-bottom:14px;">{verdict_text}</p>
        """, unsafe_allow_html=True)

        # Nákupní zóny (Margin of Safety)
        z1, z2, z3 = st.columns(3)
        z1.markdown(f"<div class='metric-tile'><div class='metric-tile-label'>Férová cena</div><div class='metric-tile-val'>${intrinsic_val:,.2f}</div></div>", unsafe_allow_html=True)
        z2.markdown(f"<div class='metric-tile'><div class='metric-tile-label'>Nákup (-15% MoS)</div><div class='metric-tile-val' style='color:#0d9488 !important;'>${intrinsic_val*0.85:,.2f}</div></div>", unsafe_allow_html=True)
        z3.markdown(f"<div class='metric-tile'><div class='metric-tile-label'>Super sleva (-30%)</div><div class='metric-tile-val' style='color:#15803d !important;'>${intrinsic_val*0.70:,.2f}</div></div>", unsafe_allow_html=True)
    else:
        st.warning("Firma má záporný TTM volný peněžní tok (FCF) – klasický DCF nelze použít. Sleduj níže vývoj marží a tržeb.")

# ==========================================
# KARTA 2: VÝHLED ANALYTIKŮ (PRICE FORECAST)
# ==========================================
t_high = info.get("targetHighPrice") or (targets.get("high") if isinstance(targets, dict) else None)
t_mean = info.get("targetMeanPrice") or (targets.get("mean") if isinstance(targets, dict) else None)
t_low = info.get("targetLowPrice") or (targets.get("low") if isinstance(targets, dict) else None)
n_analysts = info.get("numberOfAnalystOpinions")

with st.container(border=True):
    st.markdown(f"<div class='section-title'>{ticker_input} Price Forecast (12M)</div>", unsafe_allow_html=True)
    if t_mean and not hist.empty:
        upside = (t_mean - price) / price * 100
        up_cls = "pill-green-soft" if upside >= 0 else "pill-red-soft"
        sub_txt = f"Na základě {n_analysts} analytiků z Wall Street" if n_analysts else "Konsenzus analytiků z Wall Street"
        st.markdown(f"<div class='muted' style='margin-bottom:8px;'>{sub_txt}</div>", unsafe_allow_html=True)
        st.markdown(f"""
        <div style="display:flex; align-items:center; gap:12px; margin-bottom:10px;">
            <div class="big-num">${t_mean:,.2f}</div>
            <span class="{up_cls}">{'↗' if upside>=0 else '↘'} {upside:+.1f}% potenciál</span>
        </div>
        """, unsafe_allow_html=True)

        last_date = hist.index[-1]
        future_date = last_date + timedelta(days=365)

        fig_fc = go.Figure()
        fig_fc.add_trace(go.Scatter(
            x=hist.index, y=hist["Close"], mode="lines", name="Cena",
            line=dict(color="#475569", width=2),
            fill="tozeroy", fillcolor="rgba(71, 85, 105, 0.06)",
            hovertemplate="%{x|%d.%m.%Y}<br><b>$%{y:.2f}</b><extra></extra>"
        ))
        if t_high:
            hi_pct = (t_high - price) / price * 100
            fig_fc.add_trace(go.Scatter(
                x=[last_date, future_date], y=[price, t_high], mode="lines+markers+text",
                line=dict(dash="dot", color="#0d9488", width=2), marker=dict(size=7),
                text=["", f"Max ${t_high:.0f} ({hi_pct:+.0f}%)"], textposition="middle right",
                textfont=dict(color="#0d9488", size=11), hoverinfo="skip"
            ))
        fig_fc.add_trace(go.Scatter(
            x=[last_date, future_date], y=[price, t_mean], mode="lines+markers+text",
            line=dict(dash="dash", color="#2563eb", width=2.5), marker=dict(size=8),
            text=["", f"Průměr ${t_mean:.0f} ({upside:+.0f}%)"], textposition="middle right",
            textfont=dict(color="#2563eb", size=11), hoverinfo="skip"
        ))
        if t_low:
            lo_pct = (t_low - price) / price * 100
            fig_fc.add_trace(go.Scatter(
                x=[last_date, future_date], y=[price, t_low], mode="lines+markers+text",
                line=dict(dash="dot", color="#dc2626", width=2), marker=dict(size=7),
                text=["", f"Min ${t_low:.0f} ({lo_pct:+.0f}%)"], textposition="middle right",
                textfont=dict(color="#dc2626", size=11), hoverinfo="skip"
            ))

        fig_fc.add_vline(x=last_date, line_dash="dot", line_color="#cbd5e1")
        fig_fc.update_layout(
            height=290, margin=dict(l=5, r=115, t=10, b=10),
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            showlegend=False,
            xaxis=dict(showgrid=False, color="#64748b"),
            yaxis=dict(showgrid=True, gridcolor="#f1f5f9", color="#64748b", tickprefix="$")
        )
        st.plotly_chart(fig_fc, use_container_width=True, config=PLOT_CONFIG)

        # Rozdělení doporučení analytiků (Buy / Hold / Sell)
        if rec_summary is not None and not rec_summary.empty:
            r0 = rec_summary.iloc[0]
            sb = int(r0.get("strongBuy", 0) or 0)
            b = int(r0.get("buy", 0) or 0)
            h = int(r0.get("hold", 0) or 0)
            s = int(r0.get("sell", 0) or 0) + int(r0.get("strongSell", 0) or 0)
            tot_r = sb + b + h + s
            if tot_r > 0:
                buy_p = (sb + b) / tot_r * 100
                hold_p = h / tot_r * 100
                sell_p = s / tot_r * 100
                st.markdown(f"""
                <div style="margin-top:6px;">
                    <div style="display:flex; justify-content:space-between; font-size:0.8rem; font-weight:700; margin-bottom:4px;">
                        <span style="color:#0d9488;">Buy: {sb+b} ({buy_p:.0f}%)</span>
                        <span style="color:#d97706;">Hold: {h} ({hold_p:.0f}%)</span>
                        <span style="color:#dc2626;">Sell: {s} ({sell_p:.0f}%)</span>
                    </div>
                    <div style="display:flex; height:10px; border-radius:99px; overflow:hidden; background:#e2e8f0;">
                        <div style="width:{buy_p:.1f}%; background:#0d9488;"></div>
                        <div style="width:{hold_p:.1f}%; background:#f59e0b;"></div>
                        <div style="width:{sell_p:.1f}%; background:#dc2626;"></div>
                    </div>
                </div>
                """, unsafe_allow_html=True)
    else:
        st.info("Cílové ceny analytiků pro tento ticker nejsou momentálně u Yahoo Finance dostupné.")

# ==========================================
# KARTA 3: SKÓRE ZISKOVOSTI A SOLVENTNOSTI
# ==========================================
eq_latest = get_latest(active_bs, ["Stockholders Equity", "Total Equity Gross Minority Interest"], 0.0)
ta = get_latest(active_bs, ["Total Assets"], 0.0)
tl = get_latest(active_bs, ["Total Liabilities Net Minority Interest", "Total Liab"], 0.0)
ca = get_latest(active_bs, ["Current Assets"], 0.0)
cl = get_latest(active_bs, ["Current Liabilities"], 0.0)
re = get_latest(active_bs, ["Retained Earnings"], 0.0)

roe_info = info.get("returnOnEquity")
roe = (roe_info * 100) if roe_info is not None else ((net_ttm / eq_latest * 100) if eq_latest > 0 else 0.0)
gross_margin = (gross_ttm / rev_ttm * 100) if rev_ttm > 0 else 0.0
op_margin = (ebit_ttm / rev_ttm * 100) if rev_ttm > 0 else 0.0
fcf_margin = (fcf_ttm / rev_ttm * 100) if rev_ttm > 0 else 0.0

invested_cap = total_debt + eq_latest - total_cash
roic = (ebit_ttm * 0.79 / invested_cap * 100) if invested_cap > 0 else 0.0

prof_score = int(round(
    min(35, max(0, roic * 1.3)) +
    min(30, max(0, roe * 0.9)) +
    min(35, max(0, fcf_margin * 1.15))
))

int_cov = (ebit_ttm / int_exp_ttm) if int_exp_ttm > 0 else (99.0 if ebit_ttm > 0 else 0.0)
curr_ratio = float(info.get("currentRatio") or ((ca / cl) if cl > 0 else 0.0))
z_score = None
if ta > 0 and tl > 0:
    wc = ca - cl
    z_score = 1.2*(wc/ta) + 1.4*(re/ta) + 3.3*(ebit_ttm/ta) + 0.6*(mcap/tl) + 1.0*(rev_ttm/ta)

solv_score = (35 if int_cov >= 10 else (22 if int_cov >= 3 else 6)) + \
             (35 if (z_score and z_score >= 3.0) else (20 if (z_score and z_score >= 1.8) else 8)) + \
             (30 if curr_ratio >= 1.5 else (18 if curr_ratio >= 1.0 else 6))

def score_color(sc):
    return "#0d9488" if sc >= 70 else ("#d97706" if sc >= 45 else "#dc2626")

col_p, col_s = st.columns(2)
with col_p:
    with st.container(border=True):
        sc_c = score_color(prof_score)
        st.markdown(f"""
        <div style="font-size:2rem; font-weight:800; color:{sc_c}; line-height:1;">{prof_score} <span style="font-size:1rem; color:#64748b; font-weight:600;">/ 100</span></div>
        <div style="font-size:0.82rem; font-weight:800; letter-spacing:0.04em; color:#334155; margin:4px 0 12px 0;">PROFITABILITY SCORE</div>
        <div class="check-item"><span>{'🟢' if roic>=15 else ('🟡' if roic>=7 else '🔴')} ROIC</span><b>{roic:.1f}%</b></div>
        <div class="check-item"><span>{'🟢' if roe>=15 else ('🟡' if roe>=7 else '🔴')} ROE</span><b>{roe:.1f}%</b></div>
        <div class="check-item"><span>{'🟢' if op_margin>=15 else ('🟡' if op_margin>=5 else '🔴')} Provozní marže</span><b>{op_margin:.1f}%</b></div>
        <div class="check-item"><span>{'🟢' if fcf_margin>=15 else ('🟡' if fcf_margin>=5 else '🔴')} FCF marže</span><b>{fcf_margin:.1f}%</b></div>
        """, unsafe_allow_html=True)

with col_s:
    with st.container(border=True):
        sc_c2 = score_color(solv_score)
        z_txt = f"{z_score:.2f}" if z_score is not None else "N/A"
        z_dot = "🟢" if (z_score and z_score >= 3) else ("🟡" if (z_score and z_score >= 1.8) else "🔴")
        nc_label = "Čistá hotovost" if net_debt <= 0 else "Čistý dluh"
        nc_dot = "🟢" if net_debt <= 0 else "🟡"
        st.markdown(f"""
        <div style="font-size:2rem; font-weight:800; color:{sc_c2}; line-height:1;">{solv_score} <span style="font-size:1rem; color:#64748b; font-weight:600;">/ 100</span></div>
        <div style="font-size:0.82rem; font-weight:800; letter-spacing:0.04em; color:#334155; margin:4px 0 12px 0;">SOLVENCY SCORE</div>
        <div class="check-item"><span>{'🟢' if int_cov>=8 else ('🟡' if int_cov>=3 else '🔴')} Úrokové krytí</span><b>{int_cov:.1f}×</b></div>
        <div class="check-item"><span>{z_dot} Altman Z-Score</span><b>{z_txt}</b></div>
        <div class="check-item"><span>{'🟢' if curr_ratio>=1.3 else ('🟡' if curr_ratio>=1.0 else '🔴')} Likvidita (CR)</span><b>{curr_ratio:.2f}</b></div>
        <div class="check-item"><span>{nc_dot} {nc_label}</span><b>{fmt_money(abs(net_debt))}</b></div>
        """, unsafe_allow_html=True)

# ==========================================
# KARTA 4: VÝVOJ MARŽÍ V ČASE (HLADKÉ KŘIVKY)
# ==========================================
with st.container(border=True):
    st.markdown("<div class='section-title'>Vývoj marží v čase (%)</div>", unsafe_allow_html=True)
    st.markdown("<div class='muted' style='margin-bottom:8px;'>Klíčový ukazatel škálování a ziskovosti firmy</div>", unsafe_allow_html=True)

    if rev_s is not None and not rev_s.empty:
        rev_sorted = rev_s.sort_index()
        x_labels = [str(d.year) for d in rev_sorted.index] + ["TTM"]

        fig_m = go.Figure()
        margin_specs = [
            ("Hrubá marže", gross_s, gross_margin, "#0d9488"),
            ("Provozní marže", op_inc_s, op_margin, "#2563eb"),
            ("Čistá marže", net_inc_s, (net_ttm/rev_ttm*100 if rev_ttm else 0), "#7c3aed"),
            ("FCF marže", fcf_s, fcf_margin, "#f59e0b"),
        ]

        for label, series_data, ttm_m, color in margin_specs:
            if series_data is not None and not series_data.empty:
                aligned = series_data.reindex(rev_sorted.index)
                vals = list((aligned / rev_sorted * 100).round(1)) + [round(ttm_m, 1)]
                fig_m.add_trace(go.Scatter(
                    x=x_labels, y=vals, mode="lines+markers+text", name=label,
                    line=dict(color=color, width=3, shape="spline"),
                    marker=dict(size=7, line=dict(width=1.5, color="#ffffff")),
                    text=[f"{v:.0f}%" if pd.notna(v) else "" for v in vals],
                    textposition="top center", textfont=dict(size=10, color=color),
                    hovertemplate=f"{label}<br>%{{x}}: <b>%{{y:.1f}}%</b><extra></extra>"
                ))

        fig_m.add_hline(y=0, line_dash="dash", line_color="#cbd5e1")
        fig_m.update_layout(
            height=330, margin=dict(l=5, r=5, t=20, b=10),
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            yaxis=dict(showgrid=True, gridcolor="#f1f5f9", ticksuffix="%", color="#64748b"),
            xaxis=dict(showgrid=False, color="#64748b"),
            legend=dict(orientation="h", y=-0.18, x=0.5, xanchor="center", font=dict(size=11))
        )
        st.plotly_chart(fig_m, use_container_width=True, config=PLOT_CONFIG)
    else:
        st.info("Historická data pro výpočet marží nejsou dostupná.")

# ==========================================
# KARTA 5: FINANČNÍ VÝKONNOST (ROČNÍ / KVARTÁLNÍ)
# ==========================================
freq = st.radio("Období finančních grafů:", ["Roční + TTM", "Kvartální"], horizontal=True)

def render_fin_card(title, annual_s, quart_s, ttm_val=None, is_eps=False):
    if freq == "Kvartální" and quart_s is not None and not quart_s.empty:
        s = quart_s.sort_index().tail(8)
        labels = [f"Q{(d.month-1)//3+1} '{str(d.year)[2:]}" for d in s.index]
        vals = list(s.values)
        headline = vals[-1]
        yoy = ((vals[-1] - vals[-5]) / abs(vals[-5]) * 100) if len(vals) >= 5 and vals[-5] != 0 else None
        badge_lbl = "YoY (Q)"
    else:
        if annual_s is None or annual_s.empty:
            return
        s = annual_s.sort_index()
        labels = [str(d.year) for d in s.index]
        vals = list(s.values)
        if ttm_val is not None and not is_eps and ttm_val != 0:
            labels.append("TTM")
            vals.append(ttm_val)
        headline = vals[-1]
        prev_idx = -2 if len(vals) >= 2 else None
        yoy = ((vals[-1] - vals[prev_idx]) / abs(vals[prev_idx]) * 100) if (prev_idx and vals[prev_idx] != 0) else None
        badge_lbl = "Růst"

    with st.container(border=True):
        val_str = f"${headline:.2f}" if is_eps else fmt_money(headline)
        yoy_html = ""
        if yoy is not None:
            cls = "pill-green-soft" if yoy >= 0 else "pill-red-soft"
            yoy_html = f"<span class='{cls}'>{'▲' if yoy>=0 else '▼'} {yoy:+.1f}%</span>"

        st.markdown(f"""
        <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:4px;">
            <div>
                <div class="big-num" style="font-size:1.85rem;">{val_str}</div>
                <div style="font-size:0.82rem; font-weight:800; color:#475569; letter-spacing:0.04em; text-transform:uppercase; margin-top:2px;">{title}</div>
            </div>
            <div>{yoy_html}</div>
        </div>
        """, unsafe_allow_html=True)

        colors = ["#60a5fa" if (i < len(vals)-1 and v >= 0) else ("#1d4ed8" if v >= 0 else "#f87171") for i, v in enumerate(vals)]
        texts = [f"${v:.2f}" if is_eps else fmt_money(v) for v in vals]

        fig = go.Figure(go.Bar(
            x=labels, y=vals, marker_color=colors,
            text=texts, textposition="outside",
            textfont=dict(size=10, color="#334155"),
            hovertemplate="%{x}: <b>%{text}</b><extra></extra>"
        ))
        fig.update_layout(
            height=210, margin=dict(l=5, r=5, t=24, b=5),
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            yaxis=dict(visible=False),
            xaxis=dict(showgrid=False, color="#64748b"),
            bargap=0.32
        )
        st.plotly_chart(fig, use_container_width=True, config=PLOT_CONFIG)

q_rev_s = get_row(q_fin, ["Total Revenue", "Operating Revenue"])
q_op_s = get_row(q_fin, ["Operating Income", "EBIT"])
q_net_s = get_row(q_fin, ["Net Income", "Net Income Common Stockholders"])
q_fcf_s = get_row(q_cf, ["Free Cash Flow"])
q_eps_s = get_row(q_fin, ["Diluted EPS", "Basic EPS"])

render_fin_card("Revenue (Tržby)", rev_s, q_rev_s, rev_ttm)
render_fin_card("Operating Income (Provozní zisk)", op_inc_s, q_op_s, ebit_ttm)
render_fin_card("Net Income (Čistý zisk)", net_inc_s, q_net_s, net_ttm)
render_fin_card("Free Cash Flow (FCF)", fcf_s, q_fcf_s, fcf_ttm)
render_fin_card("Diluted EPS (Zisk na akcii)", eps_s, q_eps_s, is_eps=True)

# ==========================================
# KARTA 6: OCEŇOVACÍ NÁSOBKY + SHAREHOLDER RETURNS
# ==========================================
with st.container(border=True):
    st.markdown("<div class='section-title'>Oceňovací násobky (Valuation Multiples)</div>", unsafe_allow_html=True)
    st.markdown("<div class='muted' style='margin-bottom:12px;'>Rychlá kontrola ocenění proti trhu a historii</div>", unsafe_allow_html=True)

    pe = info.get("trailingPE") or ((mcap / net_ttm) if (mcap > 0 and net_ttm > 0) else None)
    f_pe = info.get("forwardPE")
    ps = info.get("priceToSalesTrailing12Months") or ((mcap / rev_ttm) if (mcap > 0 and rev_ttm > 0) else None)
    p_fcf = (mcap / fcf_ttm) if (mcap > 0 and fcf_ttm > 0) else None
    ev_ebitda = info.get("enterpriseToEbitda") or ((ev / ebitda_ttm) if (ev > 0 and ebitda_ttm > 0) else None)
    peg = info.get("pegRatio")

    r1c1, r1c2, r1c3 = st.columns(3)
    r1c1.markdown(f"<div class='metric-tile'><div class='metric-tile-label'>P/E (TTM)</div><div class='metric-tile-val'>{f'{pe:.1f}×' if pe else 'N/A'}</div></div>", unsafe_allow_html=True)
    r1c2.markdown(f"<div class='metric-tile'><div class='metric-tile-label'>Forward P/E</div><div class='metric-tile-val'>{f'{f_pe:.1f}×' if f_pe else 'N/A'}</div></div>", unsafe_allow_html=True)
    r1c3.markdown(f"<div class='metric-tile'><div class='metric-tile-label'>P/FCF</div><div class='metric-tile-val'>{f'{p_fcf:.1f}×' if p_fcf else 'N/A'}</div></div>", unsafe_allow_html=True)

    r2c1, r2c2, r2c3 = st.columns(3)
    r2c1.markdown(f"<div class='metric-tile'><div class='metric-tile-label'>P/S</div><div class='metric-tile-val'>{f'{ps:.1f}×' if ps else 'N/A'}</div></div>", unsafe_allow_html=True)
    r2c2.markdown(f"<div class='metric-tile'><div class='metric-tile-label'>EV / EBITDA</div><div class='metric-tile-val'>{f'{ev_ebitda:.1f}×' if ev_ebitda else 'N/A'}</div></div>", unsafe_allow_html=True)
    r2c3.markdown(f"<div class='metric-tile'><div class='metric-tile-label'>PEG Ratio</div><div class='metric-tile-val'>{f'{peg:.2f}' if peg else 'N/A'}</div></div>", unsafe_allow_html=True)

# Shareholder Returns (Buybacks / Dilution + Dividendy)
with st.container(border=True):
    st.markdown("<div class='section-title'>Shareholder Returns (Ředění vs. Odkupy)</div>", unsafe_allow_html=True)
    div_yield = info.get("dividendYield")
    div_txt = f"{div_yield*100:.2f}%" if (div_yield and div_yield < 1) else (f"{div_yield:.2f}%" if div_yield else "0.00% (nevyplácí)")
    st.markdown(f"<div class='muted' style='margin-bottom:8px;'>Dividendový výnos: <b>{div_txt}</b></div>", unsafe_allow_html=True)

    if shares_s is not None and len(shares_s) >= 2:
        sh_sorted = shares_s.sort_index()
        sh_chg = (sh_sorted.iloc[-1] - sh_sorted.iloc[0]) / sh_sorted.iloc[0] * 100
        if sh_chg <= 0:
            st.markdown(f"<span class='pill-green-soft'>Odkupy akcií: počet akcií klesl o {abs(sh_chg):.1f}%</span>", unsafe_allow_html=True)
        else:
            st.markdown(f"<span class='pill-red-soft'>Ředění (Dilution): počet akcií vzrostl o {sh_chg:.1f}%</span>", unsafe_allow_html=True)

        fig_sh = go.Figure(go.Bar(
            x=[str(d.year) for d in sh_sorted.index],
            y=sh_sorted.values / 1e6,
            marker_color="#0d9488" if sh_chg <= 0 else "#f59e0b",
            text=[f"{v/1e6:.0f}M" for v in sh_sorted.values],
            textposition="outside"
        ))
        fig_sh.update_layout(
            height=190, margin=dict(l=5, r=5, t=24, b=5),
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            yaxis=dict(visible=False), xaxis=dict(showgrid=False, color="#64748b"), bargap=0.35
        )
        st.plotly_chart(fig_sh, use_container_width=True, config=PLOT_CONFIG)
    else:
        st.info("Historie počtu akcií v oběhu není dostupná.")

# ==========================================
# KARTA 7: INSIDER TRADING
# ==========================================
with st.container(border=True):
    st.markdown("<div class='section-title'>Insider Trading</div>", unsafe_allow_html=True)
    st.markdown("<div class='muted' style='margin-bottom:10px;'>Poslední nahlášené transakce managementu (SEC Form 4)</div>", unsafe_allow_html=True)

    if insiders is not None and not insiders.empty:
        df_ins = insiders.copy()
        text_col = "Text" if "Text" in df_ins.columns else ("Transaction" if "Transaction" in df_ins.columns else None)
        val_col = "Value" if "Value" in df_ins.columns else None

        if text_col and val_col:
            df_ins[val_col] = pd.to_numeric(df_ins[val_col], errors="coerce").fillna(0)
            buys = df_ins[df_ins[text_col].astype(str).str.contains("Purchase|Buy", case=False, na=False)]
            sells = df_ins[df_ins[text_col].astype(str).str.contains("Sale|Sell", case=False, na=False)]

            ic1, ic2 = st.columns(2)
            ic1.markdown(f"<div class='metric-tile'><div class='metric-tile-label'>Prodeje (Sold)</div><div class='metric-tile-val'>{fmt_money(sells[val_col].sum())}</div></div>", unsafe_allow_html=True)
            ic2.markdown(f"<div class='metric-tile'><div class='metric-tile-label'>Nákupy (Bought)</div><div class='metric-tile-val' style='color:#0d9488 !important;'>{fmt_money(buys[val_col].sum())}</div></div>", unsafe_allow_html=True)

        show_cols = [c for c in ["Start Date", "Insider", "Position", "Transaction", "Shares", "Value"] if c in df_ins.columns]
        st.dataframe(df_ins[show_cols].head(10) if show_cols else df_ins.head(10), use_container_width=True, hide_index=True)
    else:
        st.info("Pro tuto akcii nebyly nalezeny nedávné insider transakce.")

st.markdown("<div class='muted' style='text-align:center; padding:8px 0 20px 0;'>Data: Yahoo Finance • Vzdělávací a analytický nástroj, nikoliv investiční doporučení.</div>", unsafe_allow_html=True)
