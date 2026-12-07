import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor
import re

# ==========================================
# NASTAVENÍ STRÁNKY (WIDE LAYOUT PRO 3x2 MŘÍŽKU)
# ==========================================
st.set_page_config(
    page_title="AlphaTerminal | Analýza akcií",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed"
)

PLOT_CONFIG = {"displayModeBar": False}

# ==========================================
# MODERNÍ SVĚTLÉ CSS (IMUNNÍ VŮČI DARK MODE)
# ==========================================
st.markdown("""
<style>
/* Vynucení čistého světlého vzhledu v celém okně */
.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
    background-color: #f3f5f9 !important;
    color: #0f172a !important;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif !important;
}

/* Centrovaný obsah max 1220px na velkém monitoru */
.block-container {
    max-width: 1220px !important;
    padding-top: 1.5rem !important;
    padding-bottom: 3rem !important;
}

#MainMenu, footer {visibility: hidden;}
header {background-color: transparent !important;}

/* Bílé karty se stínem */
[data-testid="stVerticalBlockBorderWrapper"] {
    background-color: #ffffff !important;
    border-radius: 16px !important;
    border: 1px solid #e5eaf2 !important;
    box-shadow: 0 3px 14px rgba(15, 23, 42, 0.04) !important;
    padding: 18px 22px !important;
    margin-bottom: 14px !important;
}

/* Explicitní barva textu pro běžné prvky */
h1, h2, h3, h4, p, label, li {
    color: #0f172a !important;
}

/* Oprava inputů, selectboxů, expanderů a radio tlačítek v Dark Mode */
div[data-baseweb="input"], div[data-baseweb="base-input"], input {
    background-color: #ffffff !important;
    color: #0f172a !important;
    -webkit-text-fill-color: #0f172a !important;
    border-radius: 10px !important;
}
div[data-baseweb="select"] > div {
    background-color: #ffffff !important;
    color: #0f172a !important;
    border-color: #cbd5e1 !important;
    border-radius: 10px !important;
}
div[data-baseweb="select"] span, div[data-baseweb="popover"] li {
    color: #0f172a !important;
    background-color: #ffffff !important;
}
[data-testid="stExpander"] {
    background-color: #f8fafc !important;
    border: 1px solid #e2e8f0 !important;
    border-radius: 12px !important;
}
[data-testid="stExpander"] summary, [data-testid="stExpander"] summary span {
    color: #0f172a !important;
}
div[role="radiogroup"] label, div[role="radiogroup"] p {
    color: #0f172a !important;
    font-weight: 600 !important;
}
.stButton > button {
    background-color: #ffffff !important;
    color: #0f172a !important;
    border: 1px solid #cbd5e1 !important;
    border-radius: 10px !important;
    font-weight: 600 !important;
}
.stButton > button:hover {
    background-color: #f1f5f9 !important;
    border-color: #94a3b8 !important;
}

/* Typografie karet */
.sec-kicker {
    font-size: 0.95rem;
    font-weight: 800;
    color: #0f172a !important;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    margin: 22px 0 10px 4px;
    display: flex;
    align-items: center;
    gap: 8px;
}
.sec-num {
    color: #94a3b8 !important;
    font-weight: 800;
}
.card-title {
    font-size: 1.2rem;
    font-weight: 800;
    color: #0f172a !important;
    margin-bottom: 2px;
    letter-spacing: -0.01em;
}
.muted {
    color: #64748b !important;
    font-size: 0.88rem;
}
.big-num {
    font-size: 2.15rem;
    font-weight: 800;
    color: #1e293b !important;
    line-height: 1.1;
    letter-spacing: -0.02em;
}
.fin-num {
    font-size: 1.95rem;
    font-weight: 800;
    color: #1d70b8 !important;
    line-height: 1.05;
    letter-spacing: -0.02em;
}
.fin-label {
    font-size: 0.74rem;
    font-weight: 800;
    color: #334155 !important;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    margin-top: 3px;
}

/* Barevné štítky (pills) */
.pill-green {
    background-color: #0d9488;
    color: #ffffff !important;
    padding: 4px 11px;
    border-radius: 8px;
    font-weight: 700;
    font-size: 0.84rem;
    display: inline-block;
}
.pill-green-soft {
    background-color: #dcfce7;
    color: #15803d !important;
    padding: 3px 9px;
    border-radius: 7px;
    font-weight: 700;
    font-size: 0.8rem;
    display: inline-block;
}
.pill-red {
    background-color: #dc2626;
    color: #ffffff !important;
    padding: 4px 11px;
    border-radius: 8px;
    font-weight: 700;
    font-size: 0.84rem;
    display: inline-block;
}
.pill-red-soft {
    background-color: #fee2e2;
    color: #b91c1c !important;
    padding: 3px 9px;
    border-radius: 7px;
    font-weight: 700;
    font-size: 0.8rem;
    display: inline-block;
}
.pill-amber-soft {
    background-color: #fef3c7;
    color: #b45309 !important;
    padding: 3px 9px;
    border-radius: 7px;
    font-weight: 700;
    font-size: 0.8rem;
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
.pill-moat-active {
    background-color: #334155;
    color: #ffffff !important;
    padding: 4px 12px;
    border-radius: 7px;
    font-weight: 700;
    font-size: 0.82rem;
    display: inline-block;
    margin-right: 4px;
}
.pill-moat-active-wide {
    background-color: #0d9488;
    color: #ffffff !important;
    padding: 4px 12px;
    border-radius: 7px;
    font-weight: 700;
    font-size: 0.82rem;
    display: inline-block;
    margin-right: 4px;
}
.pill-moat-active-narrow {
    background-color: #d97706;
    color: #ffffff !important;
    padding: 4px 12px;
    border-radius: 7px;
    font-weight: 700;
    font-size: 0.82rem;
    display: inline-block;
    margin-right: 4px;
}
.pill-moat-inactive {
    background-color: #f1f5f9;
    color: #94a3b8 !important;
    padding: 4px 12px;
    border-radius: 7px;
    font-weight: 600;
    font-size: 0.82rem;
    display: inline-block;
    margin-right: 4px;
}

/* Soft boxy uvnitř karet (jako na AlphaSpread vpravo) */
.soft-panel {
    background-color: #f8fafc;
    border: 1px solid #e9eef5;
    border-radius: 12px;
    padding: 15px 17px;
    height: 100%;
}
.soft-panel-title {
    font-size: 0.74rem;
    font-weight: 800;
    color: #64748b !important;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    margin-bottom: 10px;
}
.soft-row {
    padding: 9px 0;
    border-bottom: 1px solid #e9eef5;
    font-size: 0.88rem;
    color: #1e293b !important;
}
.soft-row:last-child {
    border-bottom: none;
    padding-bottom: 0;
}

/* Alert boxy (vždy čitelné) */
.info-box {
    background-color: #eff6ff;
    border: 1px solid #bfdbfe;
    color: #1e3a8a !important;
    padding: 12px 15px;
    border-radius: 10px;
    font-size: 0.9rem;
    margin: 6px 0;
}
.warn-box {
    background-color: #fffbeb;
    border: 1px solid #fde68a;
    color: #92400e !important;
    padding: 12px 15px;
    border-radius: 10px;
    font-size: 0.9rem;
    margin: 6px 0;
}

/* Check items a dlaždice */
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
    color: #0f172a !important;
}
.metric-tile {
    background: #f8fafc;
    border: 1px solid #eef2f6;
    border-radius: 12px;
    padding: 12px 10px;
    text-align: center;
    margin-bottom: 8px;
}
.metric-tile-label {
    font-size: 0.73rem;
    font-weight: 700;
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
.growth-chip {
    display: inline-block;
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 6px;
    padding: 2px 7px;
    font-size: 0.72rem;
    font-weight: 700;
    color: #475569 !important;
    margin-right: 5px;
}

/* Čisté 100% čitelné HTML tabulky */
.clean-table-wrap {
    overflow-x: auto;
    border-radius: 12px;
    border: 1px solid #e2e8f0;
    margin-top: 10px;
}
table.clean-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.85rem;
    background-color: #ffffff;
    color: #0f172a !important;
}
table.clean-table th {
    background-color: #f8fafc;
    color: #475569 !important;
    font-weight: 700;
    text-align: left;
    padding: 10px 12px;
    border-bottom: 1px solid #e2e8f0;
    font-size: 0.76rem;
    text-transform: uppercase;
    letter-spacing: 0.03em;
    white-space: nowrap;
}
table.clean-table td {
    padding: 9px 12px;
    border-bottom: 1px solid #f1f5f9;
    color: #0f172a !important;
    white-space: nowrap;
}
table.clean-table tr:hover td {
    background-color: #f8fafc;
}
table.clean-table tr.highlight-row td {
    background-color: #eff6ff !important;
    font-weight: 700;
}
</style>
""", unsafe_allow_html=True)

# ==========================================
# DATABÁZE SEKTORŮ, BENCHMARKŮ A KONKURENTŮ
# ==========================================
PEER_DESCRIPTIONS = {
    "NVDA": "Lídr v AI akcelerátorech (GPU) a datových centrech (ekosystém CUDA).",
    "AMD": "Hlavní vyzyvatel v oblasti AI GPU (MI300+) a serverových procesorů EPYC.",
    "AVGO": "Broadcom – zakázkové AI čipy (ASIC), síťová infrastruktura a podnikový software.",
    "TSM": "TSMC – největší světová slévárna pokročilých čipů pro Nvidii, Apple i AMD.",
    "QCOM": "Qualcomm – mobilní procesory Snapdragon, 5G modemy a čipy pro auta/edge AI.",
    "MU": "Micron – výrobce klíčových pamětí HBM a DRAM pro AI servery.",
    "INTC": "Intel – tradiční výrobce procesorů x86, budující vlastní slévárenskou divizi.",
    "ASML": "Monopolní výrobce EUV litografických strojů pro nejpokročilejší čipy.",
    "LMT": "Lockheed Martin – největší světová zbrojovka (stíhačky F-35, raketové systémy).",
    "RTX": "RTX – letecké motory Pratt & Whitney, radary a protivzdušná obrana Patriot.",
    "NOC": "Northrop Grumman – stealth bombardéry B-21, vesmírné a obranné systémy.",
    "GD": "General Dynamics – ponorky, obrněná vozidla a soukromé tryskáče Gulfstream.",
    "LHX": "L3Harris – vojenská komunikace, elektronický boj a vesmírné senzory.",
    "BA": "Boeing – komerční letadla a obranné/vesmírné zakázky.",
    "PLTR": "Palantir – AI platformy AIP/Gotham pro obranný sektor a velké korporace.",
    "APP": "AppLovin – AI reklamní engine AXON pro mobilní aplikace a e-commerce.",
    "TTD": "The Trade Desk – nezávislá platforma pro programatickou digitální reklamu.",
    "U": "Unity – herní engine a monetizační nástroje pro vývojáře mobilních her.",
    "META": "Meta Platforms – globální gigant v sociálních sítích a AI cílené reklamě.",
    "GOOGL": "Alphabet – dominance ve vyhledávání, YouTube, Google Cloud a AI modelech.",
    "MSFT": "Microsoft – cloud Azure, podnikový software Office 365 a AI Copilot.",
    "AMZN": "Amazon – světová jednička v e-commerce a cloudu AWS + rychle rostoucí reklama.",
    "AAPL": "Apple – prémiový ekosystém iPhone/Mac a vysoce maržové služby.",
    "CRM": "Salesforce – globální lídr v podnikovém CRM softwaru.",
    "NOW": "ServiceNow – automatizace podnikových IT a pracovních procesů.",
    "CRWD": "CrowdStrike – špičková cloudová kyberbezpečnostní platforma Falcon.",
    "GRAB": "Grab – super-app jihovýchodní Asie (doprava, rozvoz jídla a digitální platby).",
    "UBER": "Uber – globální lídr v osobní přepravě (ride-hailing) a rozvozu (Uber Eats).",
    "LYFT": "Lyft – severoamerický konkurent Uberu v osobní přepravě.",
    "DASH": "DoorDash – dominantní platforma pro rozvoz jídla a potravin v USA.",
    "SE": "Sea Limited – e-commerce Shopee, digitální finance a herní divize v JV Asii.",
    "TSLA": "Tesla – lídr v elektromobilech, bateriových úložištích a vývoji autonomie.",
    "TM": "Toyota – největší světová automobilka silná v hybridech a výrobní efektivitě.",
    "CAT": "Caterpillar – globální jednička v těžkých stavebních a těžebních strojích.",
    "HON": "Honeywell – průmyslová automatizace, letectví a energetické technologie.",
    "GE": "GE Aerospace – špičkový výrobce proudových motorů pro komerční i vojenská letadla.",
    "ETN": "Eaton – energetický management pro datová centra, průmysl a rozvodné sítě.",
    "DE": "Deere & Co. – technologický lídr v chytré zemědělské a stavební technice.",
    "JPM": "JPMorgan Chase – největší a nejziskovější americká investiční i retailová banka.",
    "V": "Visa – globální platební síť s extrémně vysokými maržemi a síťovým efektem.",
    "MA": "Mastercard – druhý pilíř světového duopolu platebních sítí.",
    "LLY": "Eli Lilly – farmaceutický lídr v lécích na obezitu (GLP-1) a cukrovku.",
    "NVO": "Novo Nordisk – dánský lídr v léčbě cukrovky a obezity (Ozempic/Wegovy).",
    "JNJ": "Johnson & Johnson – diverzifikovaný gigant v léčivech a zdravotnické technice.",
    "XOM": "ExxonMobil – největší západní integrovaná ropná a plynárenská společnost.",
    "CVX": "Chevron – globální energetický producent ropy, zemního plynu a LNG.",
    "WMT": "Walmart – největší světový maloobchodní řetězec s bezkonkurenční škálou.",
    "COST": "Costco – členský velkoobchod s extrémní loajalitou zákazníků a nízkými cenami.",
}

SECTOR_PROFILES = {
    "AI & Polovodiče": {
        "gross_m": 54.0, "op_m": 25.0, "net_m": 21.0, "fcf_m": 22.0, "rev_g": 18.0,
        "peers": ["NVDA", "AMD", "AVGO", "TSM", "QCOM", "MU"]
    },
    "Zbrojní a letecký průmysl": {
        "gross_m": 22.0, "op_m": 11.5, "net_m": 8.5, "fcf_m": 9.5, "rev_g": 8.0,
        "peers": ["LMT", "RTX", "NOC", "GD", "LHX", "GE"]
    },
    "Software, Cloud & AdTech": {
        "gross_m": 72.0, "op_m": 21.0, "net_m": 17.0, "fcf_m": 24.0, "rev_g": 16.0,
        "peers": ["MSFT", "APP", "TTD", "CRM", "NOW", "PLTR"]
    },
    "Mobilita & Super-apps": {
        "gross_m": 38.0, "op_m": 8.0, "net_m": 6.0, "fcf_m": 11.0, "rev_g": 15.0,
        "peers": ["GRAB", "UBER", "LYFT", "DASH", "SE"]
    },
    "Big Tech & Internet": {
        "gross_m": 56.0, "op_m": 26.0, "net_m": 22.0, "fcf_m": 21.0, "rev_g": 13.0,
        "peers": ["AAPL", "MSFT", "GOOGL", "META", "AMZN"]
    },
    "Průmysl & Energetická infrastruktura": {
        "gross_m": 31.0, "op_m": 14.0, "net_m": 10.5, "fcf_m": 11.0, "rev_g": 7.5,
        "peers": ["CAT", "HON", "GE", "ETN", "DE"]
    },
    "Finance & Platby": {
        "gross_m": 58.0, "op_m": 32.0, "net_m": 25.0, "fcf_m": 24.0, "rev_g": 8.5,
        "peers": ["JPM", "V", "MA", "BAC", "GS"]
    },
    "Zdravotnictví & Pharma": {
        "gross_m": 64.0, "op_m": 21.0, "net_m": 16.5, "fcf_m": 17.0, "rev_g": 9.5,
        "peers": ["LLY", "NVO", "JNJ", "ABBV", "UNH"]
    },
    "Energie & Ropa": {
        "gross_m": 34.0, "op_m": 15.0, "net_m": 10.5, "fcf_m": 12.0, "rev_g": 5.0,
        "peers": ["XOM", "CVX", "COP", "SLB", "EOG"]
    },
    "Automobilky & EV": {
        "gross_m": 18.5, "op_m": 8.0, "net_m": 6.5, "fcf_m": 5.5, "rev_g": 9.0,
        "peers": ["TSLA", "TM", "F", "GM", "RIVN"]
    },
    "Spotřební zboží & Retail": {
        "gross_m": 34.0, "op_m": 10.0, "net_m": 7.5, "fcf_m": 8.0, "rev_g": 6.0,
        "peers": ["WMT", "COST", "KO", "PEP", "NKE"]
    }
}

CURATED_BUSINESS_CZ = {
    "NVDA": {
        "what": "Nvidia navrhuje nejvýkonnější grafické čipy (GPU), akcelerátory pro umělou inteligenci a síťové technologie pro datová centra. Kromě hardwaru provozuje softwarovou platformu CUDA, která je světovým standardem pro trénování i běh AI modelů.",
        "money": [
            ("Datová centra & AI", "Přes 85 % tržeb – prodej GPU (Blackwell, Hopper) a síťových prvků hyperscalerům (Microsoft, Meta, Google, Amazon)."),
            ("Gaming & Profesionální vizualizace", "Grafické karty GeForce RTX pro hráče, tvůrce a grafická studia."),
            ("Automobilový průmysl & Robotika", "Čipy a software DRIVE / Isaac pro autonomní řízení a průmyslové roboty.")
        ]
    },
    "GRAB": {
        "what": "Grab Holdings provozuje vedoucí super-aplikaci v jihovýchodní Asii pro každodenní služby. Propojuje miliony uživatelů s řidiči, kurýry a obchodníky v 8 zemích regionu.",
        "money": [
            ("Deliveries (Rozvoz)", "Provize z rozvozu jídla, potravin a balíků (GrabFood, GrabMart) + reklama v aplikaci."),
            ("Mobility (Doprava)", "Provize z každé objednané jízdy autem nebo motorkou – nejziskovější segment firmy."),
            ("Financial Services", "Digitální platby (GrabPay), mikroúvěry, pojištění a digitální bankovnictví.")
        ]
    },
    "APP": {
        "what": "AppLovin vyvíjí pokročilou reklamní a analytickou softwarovou platformu poháněnou AI enginem AXON, která pomáhá vývojářům aplikací a e-commerce firmám efektivně získávat a monetizovat zákazníky.",
        "money": [
            ("Advertising / AXON AI", "Hlavní motor růstu s extrémními maržemi – výkonnostní poplatky za cílenou mobilní a e-commerce reklamu."),
            ("MAX Mediation & Adjust", "Nástroje pro aukce reklamního prostoru v reálném čase a měření návratnosti kampaní.")
        ]
    },
    "PLTR": {
        "what": "Palantir Technologies vytváří softwarové a AI platformy (Gotham, Foundry, AIP), které umožňují vládám, armádám i velkým firmám propojovat obrovské objemy dat a dělat rychlá operativní rozhodnutí.",
        "money": [
            ("Vládní a obranné kontrakty", "Dlouhodobé softwarové licence pro armádu USA, NATO a zpravodajské agentury."),
            ("Komerční sektor (AIP)", "Rychle rostoucí předplatné pro velké podniky nasazující umělou inteligenci do provozu.")
        ]
    },
    "MU": {
        "what": "Micron Technology je jeden ze tří hlavních světových výrobců paměťových čipů (DRAM, HBM a NAND flash), které jsou nepostradatelné pro AI servery, počítače i smartphony.",
        "money": [
            ("DRAM & HBM paměti", "Hlavní zdroj tržeb a zisků – vysoce propustné paměti HBM přímo pro AI akcelerátory (včetně Nvidie)."),
            ("NAND Flash úložiště", "SSD disky pro datová centra, notebooky a automobilový průmysl.")
        ]
    }
}

def detect_sector_profile(ticker, sector, industry, summary):
    t = ticker.upper()
    s = (sector or "").lower()
    i = (industry or "").lower()
    txt = (summary or "").lower()

    if t in ["NVDA", "AMD", "AVGO", "TSM", "QCOM", "MU", "INTC", "ASML", "ARM", "MRVL", "SMCI"] or "semiconductor" in i:
        return "AI & Polovodiče"
    if t in ["LMT", "RTX", "NOC", "GD", "LHX", "BA", "RHM.DE", "HII", "KTOS"] or "aerospace" in i or "defense" in i:
        return "Zbrojní a letecký průmysl"
    if t in ["GRAB", "UBER", "LYFT", "DASH", "SE"] or "ride-hailing" in txt or "super-app" in txt:
        return "Mobilita & Super-apps"
    if t in ["APP", "TTD", "PLTR", "MSFT", "CRM", "NOW", "CRWD", "ADBE", "SNOW", "DDOG", "NET", "U"] or "software" in i:
        return "Software, Cloud & AdTech"
    if t in ["AAPL", "GOOGL", "GOOG", "META", "AMZN", "NFLX"] or "internet" in i or "interactive media" in i:
        return "Big Tech & Internet"
    if t in ["TSLA", "TM", "F", "GM", "RIVN", "LCID", "BYDDY"] or "auto" in i:
        return "Automobilky & EV"
    if "financial" in s or "bank" in i or "credit" in i or t in ["V", "MA", "PYPL", "JPM"]:
        return "Finance & Platby"
    if "health" in s or "drug" in i or "biotech" in i or "medical" in i:
        return "Zdravotnictví & Pharma"
    if "energy" in s or "oil" in i:
        return "Energie & Ropa"
    if "industrial" in s:
        return "Průmysl & Energetická infrastruktura"
    return "Spotřební zboží & Retail"

# ==========================================
# POMOCNÉ FUNKCE PRO FORMÁTOVÁNÍ A DATA
# ==========================================
def fmt_money(val, short_small=False):
    if val is None or pd.isna(val):
        return "N/A"
    abs_val = abs(val)
    sign = "-" if val < 0 else ""
    if abs_val >= 1e12:
        return f"{sign}${abs_val/1e12:.2f}T"
    elif abs_val >= 1e9:
        return f"{sign}${abs_val/1e9:.2f}B" if abs_val < 10e9 else f"{sign}${abs_val/1e9:.1f}B"
    elif abs_val >= 1e6:
        return f"{sign}${abs_val/1e6:.0f}M" if (short_small and abs_val >= 10e6) else f"{sign}${abs_val/1e6:.1f}M"
    elif abs_val >= 1e3:
        return f"{sign}${abs_val/1e3:.1f}K"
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

# ==========================================
# EXTERNÍ ZDROJE (OPENINSIDER + FINVIZ FALLBACK)
# ==========================================
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
}

@st.cache_data(ttl=1800)
def fetch_openinsider(ticker_symbol):
    """Stáhne živé insider transakce přímo z OpenInsider.com."""
    clean_t = ticker_symbol.split(".")[0].upper()
    url = (
        f"http://openinsider.com/screener?s={clean_t}&o=&pl=&ph=&ll=&lh=&fd=730&fdr=&td=0&tdr="
        f"&fdlyl=&fdlyh=&daysago=&xp=1&xs=1&vl=&vh=&ocl=&och=&sic1=-1&sicl=100&sich=9999&grp=0"
        f"&nfl=&nfh=&nil=&nih=&nol=&noh=&v2l=&v2h=&oc2l=&oc2h=&sortcol=0&cnt=25&page=1"
    )
    try:
        resp = requests.get(url, headers=HEADERS, timeout=6)
        if resp.status_code != 200:
            return pd.DataFrame(), url
        soup = BeautifulSoup(resp.text, "html.parser")
        table = soup.find("table", class_="tinytable")
        if not table:
            return pd.DataFrame(), url

        headers = [th.get_text(" ", strip=True).replace("\xa0", " ") for th in table.find_all("th")]
        rows = []
        tbody = table.find("tbody")
        if not tbody:
            return pd.DataFrame(), url
        for tr in tbody.find_all("tr"):
            cells = [td.get_text(" ", strip=True).replace("\xa0", " ") for td in tr.find_all("td")]
            if len(cells) >= 12:
                rows.append(cells[:len(headers)])
        if not rows:
            return pd.DataFrame(), url
        df = pd.DataFrame(rows, columns=headers[:len(rows[0])])
        return df, url
    except Exception:
        return pd.DataFrame(), url

@st.cache_data(ttl=1800)
def fetch_finviz_fallback(ticker_symbol):
    """Záložní zdroj pro cílovou cenu analytiků a základní info, pokud Yahoo zaváhá."""
    clean_t = ticker_symbol.split(".")[0].upper()
    url = f"https://finviz.com/quote.ashx?t={clean_t}"
    data = {}
    try:
        resp = requests.get(url, headers=HEADERS, timeout=5)
        if resp.status_code != 200:
            return data
        soup = BeautifulSoup(resp.text, "html.parser")
        table = soup.find("table", class_="snapshot-table2")
        if table:
            tds = [td.get_text(strip=True) for td in table.find_all("td")]
            for i in range(0, len(tds) - 1, 2):
                data[tds[i]] = tds[i + 1]
    except Exception:
        pass
    return data

def parse_float(val):
    if val is None:
        return None
    try:
        cleaned = re.sub(r"[^0-9.\-]", "", str(val))
        return float(cleaned) if cleaned and cleaned != "-" else None
    except Exception:
        return None

# ==========================================
# RYCHLÉ PARALELNÍ NAČÍTÁNÍ DAT AKCIE
# ==========================================
@st.cache_data(ttl=1800)
def load_stock_bundle(ticker_symbol):
    t = yf.Ticker(ticker_symbol)

    def safe_call(fn, default):
        try:
            res = fn()
            return res if res is not None else default
        except Exception:
            return default

    with ThreadPoolExecutor(max_workers=8) as ex:
        f_info = ex.submit(safe_call, lambda: t.info, {})
        f_fast = ex.submit(safe_call, lambda: dict(t.fast_info), {})
        f_hist = ex.submit(safe_call, lambda: t.history(period="1y"), pd.DataFrame())
        f_fin = ex.submit(safe_call, lambda: t.financials, pd.DataFrame())
        f_qfin = ex.submit(safe_call, lambda: t.quarterly_financials, pd.DataFrame())
        f_bs = ex.submit(safe_call, lambda: t.balance_sheet, pd.DataFrame())
        f_qbs = ex.submit(safe_call, lambda: t.quarterly_balance_sheet, pd.DataFrame())
        f_cf = ex.submit(safe_call, lambda: t.cashflow, pd.DataFrame())
        f_qcf = ex.submit(safe_call, lambda: t.quarterly_cashflow, pd.DataFrame())
        f_targets = ex.submit(safe_call, lambda: t.analyst_price_targets, None)
        f_recs = ex.submit(safe_call, lambda: t.recommendations_summary, pd.DataFrame())
        f_news = ex.submit(safe_call, lambda: t.news, [])
        f_yf_ins = ex.submit(safe_call, lambda: t.insider_transactions, pd.DataFrame())
        f_oi = ex.submit(fetch_openinsider, ticker_symbol)
        f_fv = ex.submit(fetch_finviz_fallback, ticker_symbol)

        info = f_info.result() or {}
        fast_info = f_fast.result() or {}
        hist = f_hist.result()
        fin = f_fin.result()
        q_fin = f_qfin.result()
        bs = f_bs.result()
        q_bs = f_qbs.result()
        cf = f_cf.result()
        q_cf = f_qcf.result()
        targets = f_targets.result()
        rec_summary = f_recs.result()
        news = f_news.result() or []
        yf_ins = f_yf_ins.result()
        oi_df, oi_url = f_oi.result()
        fv_data = f_fv.result()

    if hist is not None and not hist.empty and hist.index.tz is not None:
        hist = hist.copy()
        hist.index = hist.index.tz_localize(None)

    loaded_at = datetime.now().strftime("%d.%m.%Y %H:%M")
    return {
        "info": info, "fast_info": fast_info, "hist": hist,
        "fin": fin, "q_fin": q_fin, "bs": bs, "q_bs": q_bs,
        "cf": cf, "q_cf": q_cf, "targets": targets, "recs": rec_summary,
        "news": news, "yf_ins": yf_ins, "oi_df": oi_df, "oi_url": oi_url,
        "fv_data": fv_data, "loaded_at": loaded_at
    }

@st.cache_data(ttl=3600)
def load_peers_data(peer_tickers):
    """Paralelně stáhne metriky konkurentů v sektoru pro porovnání."""
    def fetch_one(tk):
        try:
            obj = yf.Ticker(tk)
            inf = obj.info or {}
            fi = dict(obj.fast_info) if hasattr(obj, "fast_info") else {}
            mcap = fi.get("marketCap") or inf.get("marketCap")
            rev_g = inf.get("revenueGrowth")
            op_m = inf.get("operatingMargins")
            gr_m = inf.get("grossMargins")
            pe = inf.get("forwardPE") or inf.get("trailingPE")
            name = inf.get("shortName") or tk
            if mcap:
                return {
                    "Ticker": tk,
                    "Název": name[:22],
                    "MCap": float(mcap),
                    "Růst tržeb (%)": round(rev_g * 100, 1) if rev_g is not None else None,
                    "Provozní marže (%)": round(op_m * 100, 1) if op_m is not None else None,
                    "Hrubá marže (%)": round(gr_m * 100, 1) if gr_m is not None else None,
                    "P/E": round(pe, 1) if pe is not None and 0 < pe < 300 else None,
                }
        except Exception:
            return None
        return None

    results = []
    with ThreadPoolExecutor(max_workers=6) as ex:
        for res in ex.map(fetch_one, peer_tickers[:6]):
            if res:
                results.append(res)
    return pd.DataFrame(results)

# ==========================================
# ANALÝZA MOATU (Z DAT + ZPRÁV O FIRMĚ)
# ==========================================
def analyze_moat(ticker, company_name, sector_name, summary, news_items, roic, roe, gross_m, op_m, fcf_m, sec_bm, mcap):
    text_blob = ((summary or "") + " " + " ".join([
        (n.get("content", {}).get("title", "") if isinstance(n.get("content"), dict) else n.get("title", ""))
        for n in (news_items or [])[:8]
    ])).lower()

    # Identifikace typů ekonomického příkopu
    moat_sources = []
    if any(k in text_blob for k in ["ecosystem", "platform", "cuda", "network", "marketplace", "super-app", "users", "advertis"]):
        moat_sources.append(("Síťový efekt a ekosystém", "Hodnota platformy roste s každým dalším uživatelem, vývojářem či partnerem."))
    if any(k in text_blob for k in ["software", "cloud", "enterprise", "subscription", "defense", "government", "contract", "mission-critical", "operating system"]):
        moat_sources.append(("Vysoké náklady přechodu (Switching Costs)", "Zákazníci mají systémy hluboce integrované v provozu a přechod ke konkurenci je drahý a rizikový."))
    if any(k in text_blob for k in ["patent", "proprietary", "ai ", "semiconductor", "lithography", "pharmaceutical", "brand", "defense", "stealth"]):
        moat_sources.append(("Duševní vlastnictví, technologie a know-how", "Unikátní patenty, technologický náskok nebo certifikace brání snadnému zkopírování."))
    if mcap >= 50e9 and gross_m >= sec_bm["gross_m"]:
        moat_sources.append(("Nákladová výhoda a škála", "Velikost firmy umožňuje rozložit fixní náklady na R&D a infrastrukturu lépe než menší rivalové."))

    # Kvantitativní vyhodnocení síly moatu (0–100 bodů)
    score = 0
    pros = []
    cons = []

    if roic >= 20:
        score += 30
        pros.append(f"Vysoká návratnost kapitálu (ROIC {roic:.1f}%) – jasný znak silné konkurenční výhody")
    elif roic >= 11:
        score += 18
        pros.append(f"Solidní návratnost kapitálu (ROIC {roic:.1f}%) nad cenou kapitálu")
    else:
        cons.append(f"Nízký ROIC ({roic:.1f}%) – firma zatím neprokazuje trvalou nadprůměrnou ziskovost")

    if gross_m >= sec_bm["gross_m"] + 8:
        score += 25
        pros.append(f"Hrubá marže ({gross_m:.1f}%) výrazně překonává průměr sektoru ({sec_bm['gross_m']:.0f}%) – silná cenová síla")
    elif gross_m >= sec_bm["gross_m"] - 3:
        score += 14
        pros.append(f"Hrubá marže ({gross_m:.1f}%) drží krok se sektorem ({sec_bm['gross_m']:.0f}%)")
    else:
        cons.append(f"Hrubá marže ({gross_m:.1f}%) zaostává za průměrem sektoru ({sec_bm['gross_m']:.0f}%)")

    if op_m >= sec_bm["op_m"] + 6 and op_m > 12:
        score += 25
        pros.append(f"Provozní marže ({op_m:.1f}%) potvrzuje provozní páku a efektivitu")
    elif op_m >= 8:
        score += 12
    else:
        cons.append(f"Nízká provozní marže ({op_m:.1f}%) omezuje ochranu před cenovou válkou")

    if fcf_m >= 18:
        score += 20
        pros.append(f"Silná tvorba hotovosti (FCF marže {fcf_m:.1f}%) financuje další inovace")
    elif fcf_m >= 8:
        score += 10
    else:
        cons.append(f"Slabší FCF marže ({fcf_m:.1f}%) – omezený polštář vlastního cash flow")

    if not moat_sources:
        moat_sources.append(("Konkurenční prostředí bez jasné bariéry", "Zákazníci mohou relativně snadno přejít k alternativní službě, pokud nabídne lepší cenu."))

    # Hodnocení ze zpráv
    risk_hits = sum(1 for k in ["antitrust", "lawsuit", "competition", "tariff", "ban", "probe", "downgrade", "cut"] if k in text_blob)
    pos_hits = sum(1 for k in ["beat", "record", "partnership", "contract", "dominance", "upgrade", "launch", "expand"] if k in text_blob)
    if risk_hits > pos_hits + 1:
        cons.append("Nedávné zprávy naznačují regulatorní nebo konkurenční tlak")
    elif pos_hits > risk_hits:
        pros.append("Aktuální zprávy potvrzují momentum v nových zakázkách a poptávce")

    if score >= 70:
        rating_en, rating_cz = "Wide", "Silný moat (Wide Moat)"
        verdict = (
            f"<b>Verdikt: {company_name} má SILNÝ ekonomický příkop (Wide Moat).</b> "
            f"Kombinace nadprůměrného ROIC ({roic:.1f}%) a vysokých marží oproti sektoru {sector_name} ukazuje, "
            f"že firma dokáže dlouhodobě bránit svůj tržní podíl a účtovat si prémiové ceny i přes aktivitu konkurence."
        )
    elif score >= 42:
        rating_en, rating_cz = "Narrow", "Střední moat (Narrow Moat)"
        verdict = (
            f"<b>Verdikt: {company_name} má STŘEDNÍ ekonomický příkop (Narrow Moat).</b> "
            f"Firma disponuje jasnými konkurenčními výhodami v sektoru {sector_name}, ale musí neustále investovat "
            f"do inovací a udržení zákazníků, aby si svou pozici a marže ({op_m:.1f}%) obhájila proti silným rivalům."
        )
    else:
        rating_en, rating_cz = "No Moat", "Slabý moat (No Moat)"
        verdict = (
            f"<b>Verdikt: {company_name} má momentálně SLABÝ ekonomický příkop (No Moat).</b> "
            f"Zákazníci mohou poměrně snadno využívat konkurenční služby a finanční ukazatele (ROIC {roic:.1f}%, "
            f"provozní marže {op_m:.1f}%) zatím neprokazují trvalou cenovou sílu ani neprolomitelnou bariéru vstupu."
        )

    return rating_en, rating_cz, moat_sources, verdict, pros, cons

# ==========================================
# HORNÍ LIŠTA S VYHLEDÁVÁNÍM
# ==========================================
c_top1, c_top2, c_top3 = st.columns([2.4, 2.2, 0.8])
with c_top1:
    st.markdown("<div style='font-size:1.35rem; font-weight:900; color:#0f172a; padding-top:4px;'>📊 AlphaTerminal <span style='font-size:0.78rem; font-weight:700; background:#dbeafe; color:#1d4ed8; padding:3px 8px; border-radius:6px; vertical-align:middle;'>PRO</span></div>", unsafe_allow_html=True)
with c_top2:
    ticker_input = st.text_input(
        "Vyhledat ticker",
        value="NVDA",
        placeholder="Zadej ticker (NVDA, GRAB, APP, PLTR, LMT, MU...)",
        label_visibility="collapsed"
    ).upper().strip()
with c_top3:
    if st.button("🔄 Obnovit", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

if not ticker_input:
    st.stop()

with st.spinner(f"Paralelně stahuji data, sektorové benchmarky a OpenInsider pro {ticker_input}..."):
    bundle = load_stock_bundle(ticker_input)
    info = bundle["info"]
    fast_info = bundle["fast_info"]
    hist = bundle["hist"]
    fin, q_fin = bundle["fin"], bundle["q_fin"]
    bs, q_bs = bundle["bs"], bundle["q_bs"]
    cf, q_cf = bundle["cf"], bundle["q_cf"]
    targets, recs = bundle["targets"], bundle["recs"]
    news, yf_ins = bundle["news"], bundle["yf_ins"]
    oi_df, oi_url = bundle["oi_df"], bundle["oi_url"]
    fv_data, loaded_at = bundle["fv_data"], bundle["loaded_at"]

    price = (
        fast_info.get("lastPrice")
        or info.get("currentPrice")
        or info.get("regularMarketPrice")
        or (float(hist["Close"].iloc[-1]) if (hist is not None and not hist.empty) else None)
    )
    if price is None:
        st.markdown(f"<div class='warn-box'>Ticker <b>{ticker_input}</b> nebyl nalezen. Zkontroluj přesný symbol (např. NVDA, GRAB, APP, LMT, RHM.DE).</div>", unsafe_allow_html=True)
        st.stop()

# ==========================================
# VÝPOČTY KLÍČOVÝCH FINANČNÍCH METRIK (TTM)
# ==========================================
company_name = info.get("shortName") or info.get("longName") or ticker_input
sector_raw = info.get("sector") or ""
industry_raw = info.get("industry") or ""
summary_raw = info.get("longBusinessSummary") or ""
currency = fast_info.get("currency") or info.get("currency") or "USD"

sector_cz = detect_sector_profile(ticker_input, sector_raw, industry_raw, summary_raw)
sec_bm = SECTOR_PROFILES[sector_cz]

prev_close = (
    fast_info.get("previousClose")
    or info.get("previousClose")
    or (float(hist["Close"].iloc[-2]) if (hist is not None and len(hist) >= 2) else price)
)
day_change_pct = ((price - prev_close) / prev_close * 100) if prev_close else 0.0

active_bs = q_bs if (q_bs is not None and not q_bs.empty) else bs
shares = (
    fast_info.get("shares")
    or info.get("sharesOutstanding")
    or get_latest(active_bs, ["Ordinary Shares Number", "Share Issued"], 0.0)
    or get_latest(fin, ["Diluted Average Shares", "Basic Average Shares"], 0.0)
)
shares = float(shares) if shares else 0.0
mcap = float(fast_info.get("marketCap") or info.get("marketCap") or (price * shares))

total_debt = float(info.get("totalDebt") or get_latest(active_bs, ["Total Debt", "Long Term Debt"], 0.0))
total_cash = float(info.get("totalCash") or get_latest(active_bs, ["Cash Cash Equivalents And Short Term Investments", "Cash And Cash Equivalents"], 0.0))
net_debt = total_debt - total_cash
ev = mcap + net_debt

# TTM data
rev_ttm = get_ttm(q_fin, fin, ["Total Revenue", "Operating Revenue"], info.get("totalRevenue"))
gross_ttm = get_ttm(q_fin, fin, ["Gross Profit"], info.get("grossProfits"))
ebit_ttm = get_ttm(q_fin, fin, ["Operating Income", "EBIT"], 0.0)
net_ttm = get_ttm(q_fin, fin, ["Net Income", "Net Income Common Stockholders"], info.get("netIncomeToCommon"))
ebitda_ttm = get_ttm(q_fin, fin, ["EBITDA", "Normalized EBITDA"], info.get("ebitda"))
ocf_ttm = get_ttm(q_cf, cf, ["Operating Cash Flow", "Cash Flow From Continuing Operating Activities"], info.get("operatingCashflow"))
fcf_ttm = get_ttm(q_cf, cf, ["Free Cash Flow"], info.get("freeCashflow"))
int_exp_ttm = abs(get_ttm(q_fin, fin, ["Interest Expense", "Interest Expense Non Operating"], 0.0))

# Řady
rev_s = get_row(fin, ["Total Revenue", "Operating Revenue"])
gross_s = get_row(fin, ["Gross Profit"])
op_inc_s = get_row(fin, ["Operating Income", "EBIT"])
net_inc_s = get_row(fin, ["Net Income", "Net Income Common Stockholders"])
ocf_s = get_row(cf, ["Operating Cash Flow", "Cash Flow From Continuing Operating Activities"])
fcf_s = get_row(cf, ["Free Cash Flow"])
eps_s = get_row(fin, ["Diluted EPS", "Basic EPS"])
shares_s = get_row(bs, ["Ordinary Shares Number", "Share Issued"])

q_rev_s = get_row(q_fin, ["Total Revenue", "Operating Revenue"])
q_op_s = get_row(q_fin, ["Operating Income", "EBIT"])
q_net_s = get_row(q_fin, ["Net Income", "Net Income Common Stockholders"])
q_ocf_s = get_row(q_cf, ["Operating Cash Flow", "Cash Flow From Continuing Operating Activities"])
q_fcf_s = get_row(q_cf, ["Free Cash Flow"])
q_eps_s = get_row(q_fin, ["Diluted EPS", "Basic EPS"])

# Ukazatele ziskovosti a solventnosti
eq_latest = get_latest(active_bs, ["Stockholders Equity", "Total Equity Gross Minority Interest"], 0.0)
ta = get_latest(active_bs, ["Total Assets"], 0.0)
tl = get_latest(active_bs, ["Total Liabilities Net Minority Interest", "Total Liab"], 0.0)
ca = get_latest(active_bs, ["Current Assets"], 0.0)
cl = get_latest(active_bs, ["Current Liabilities"], 0.0)
re_val = get_latest(active_bs, ["Retained Earnings"], 0.0)

roe_info = info.get("returnOnEquity")
roe = (roe_info * 100) if roe_info is not None else ((net_ttm / eq_latest * 100) if eq_latest > 0 else 0.0)
gross_margin = (gross_ttm / rev_ttm * 100) if rev_ttm > 0 else 0.0
op_margin = (ebit_ttm / rev_ttm * 100) if rev_ttm > 0 else 0.0
net_margin = (net_ttm / rev_ttm * 100) if rev_ttm > 0 else 0.0
fcf_margin = (fcf_ttm / rev_ttm * 100) if rev_ttm > 0 else 0.0
invested_cap = total_debt + eq_latest - total_cash
roic = (ebit_ttm * 0.79 / invested_cap * 100) if invested_cap > 0 else 0.0

# ==========================================
# KARTA 0: HLAVIČKA AKCIE + 52T ROZPĚTÍ
# ==========================================
with st.container(border=True):
    hc1, hc2 = st.columns([2.5, 1.2])
    with hc1:
        st.markdown(f"<div style='font-size:1.75rem; font-weight:900; line-height:1.15; color:#0f172a;'>{ticker_input} <span style='font-weight:500; color:#64748b; font-size:1.15rem;'>{company_name}</span></div>", unsafe_allow_html=True)
        tags = f"<span class='pill-gray'>Sektor: {sector_cz}</span>"
        if industry_raw:
            tags += f"<span class='pill-gray'>{industry_raw}</span>"
        tags += f"<span class='pill-gray'>Tržní kap.: {fmt_money(mcap)}</span>"
        st.markdown(f"<div style='margin-top:8px;'>{tags}</div>", unsafe_allow_html=True)
    with hc2:
        p_cls = "pill-green-soft" if day_change_pct >= 0 else "pill-red-soft"
        arr = "▲" if day_change_pct >= 0 else "▼"
        st.markdown(f"""
        <div style="text-align:right;">
            <div style="font-size:1.95rem; font-weight:900; line-height:1.1; color:#0f172a;">${price:,.2f}</div>
            <div style="margin-top:5px;"><span class="{p_cls}">{arr} {day_change_pct:+.2f}% dnes</span></div>
            <div class="muted" style="font-size:0.75rem; margin-top:4px;">Aktualizováno {loaded_at} • {currency}</div>
        </div>
        """, unsafe_allow_html=True)

    low_52 = fast_info.get("yearLow") or info.get("fiftyTwoWeekLow") or (float(hist["Low"].min()) if not hist.empty else None)
    high_52 = fast_info.get("yearHigh") or info.get("fiftyTwoWeekHigh") or (float(hist["High"].max()) if not hist.empty else None)
    if low_52 and high_52 and high_52 > low_52:
        pos_pct = min(max((price - low_52) / (high_52 - low_52) * 100, 0), 100)
        st.markdown(f"""
        <div style="margin-top:14px;">
            <div style="display:flex; justify-content:space-between; font-size:0.78rem; color:#64748b; font-weight:600;">
                <span>52T min: ${low_52:,.2f}</span>
                <span>Pozice v 52týdenním rozpětí ({pos_pct:.0f}%)</span>
                <span>52T max: ${high_52:,.2f}</span>
            </div>
            <div style="position:relative; height:8px; background:#e2e8f0; border-radius:99px; margin-top:5px;">
                <div style="width:{pos_pct:.1f}%; height:100%; background:linear-gradient(90deg, #3b82f6, #0d9488); border-radius:99px;"></div>
                <div style="position:absolute; left:calc({pos_pct:.1f}% - 6px); top:-3px; width:14px; height:14px; background:#0f172a; border:2px solid #fff; border-radius:50%;"></div>
            </div>
        </div>
        """, unsafe_allow_html=True)

# ==========================================
# SEKCE 1: CO FIRMA DĚLÁ A JAK GENERUJE PENÍZE
# ==========================================
st.markdown("<div class='sec-kicker'><span class='sec-num'>1.</span> PROFIL FIRMY A BYZNYS MODEL</div>", unsafe_allow_html=True)

with st.container(border=True):
    col_b1, col_b2 = st.columns([1.35, 1.0])
    with col_b1:
        st.markdown(f"<div class='card-title'>Co dělá {company_name}</div>", unsafe_allow_html=True)
        sub_ind = f"{industry_raw} • {sector_raw}" if industry_raw else sector_cz
        st.markdown(f"<div class='muted' style='margin-bottom:10px;'>{sub_ind}</div>", unsafe_allow_html=True)

        if ticker_input in CURATED_BUSINESS_CZ:
            st.markdown(f"<p style='font-size:0.93rem; line-height:1.6; color:#1e293b;'>{CURATED_BUSINESS_CZ[ticker_input]['what']}</p>", unsafe_allow_html=True)
        elif summary_raw:
            # Zkrácení na první 3 věty pro přehlednost
            sents = re.split(r'(?<=[.!?])\s+', summary_raw.strip())
            short_sum = " ".join(sents[:3])
            st.markdown(f"<p style='font-size:0.91rem; line-height:1.58; color:#1e293b;'>{short_sum}</p>", unsafe_allow_html=True)
        else:
            st.markdown(f"<p style='font-size:0.92rem; color:#475569;'>Společnost {company_name} působí v sektoru {sector_cz}.</p>", unsafe_allow_html=True)

        # Metadata řádek (Sídlo, Zaměstnanci, Web)
        hq = ", ".join([x for x in [info.get("city"), info.get("country")] if x]) or "N/A"
        emps = info.get("fullTimeEmployees")
        emp_str = f"{emps:,}".replace(",", " ") if emps else (fv_data.get("Employees") or "N/A")
        web = info.get("website") or ""
        web_disp = web.replace("https://", "").replace("http://", "").replace("www.", "").strip("/") if web else "N/A"

        st.markdown(f"""
        <div style="display:flex; gap:28px; flex-wrap:wrap; margin-top:16px; padding-top:12px; border-top:1px solid #f1f5f9;">
            <div><div class="muted" style="font-size:0.75rem;">Sídlo</div><div style="font-weight:700; font-size:0.9rem;">{hq}</div></div>
            <div><div class="muted" style="font-size:0.75rem;">Zaměstnanci</div><div style="font-weight:700; font-size:0.9rem;">{emp_str}</div></div>
            <div><div class="muted" style="font-size:0.75rem;">Web</div><div style="font-weight:700; font-size:0.9rem;">{web_disp}</div></div>
        </div>
        """, unsafe_allow_html=True)

    with col_b2:
        if ticker_input in CURATED_BUSINESS_CZ:
            segs_html = ""
            for s_name, s_desc in CURATED_BUSINESS_CZ[ticker_input]["money"]:
                segs_html += f"<div class='soft-row'><div style='font-weight:700; color:#0f172a; margin-bottom:2px;'>{s_name}</div><div style='font-size:0.83rem; color:#475569; line-height:1.45;'>{s_desc}</div></div>"
            st.markdown(f"<div class='soft-panel'><div class='soft-panel-title'>Jak firma generuje peníze</div>{segs_html}</div>", unsafe_allow_html=True)
        else:
            # Automatický rozbor finančního motoru firmy
            rev_cagr_3 = calc_cagr(rev_s)
            rev_g_txt = f"{rev_cagr_3:+.1f}% ročně" if rev_cagr_3 is not None else "N/A"
            st.markdown(f"""
            <div class="soft-panel">
                <div class="soft-panel-title">Jak firma generuje peníze (Finanční motor)</div>
                <div class="soft-row">
                    <div style="font-weight:700;">Tržby a cenová síla</div>
                    <div style="font-size:0.83rem; color:#475569;">Za posledních 12 měsíců firma utržila <b>{fmt_money(rev_ttm)}</b> s hrubou marží <b>{gross_margin:.1f}%</b> (průměr sektoru {sec_bm['gross_m']:.0f}%).</div>
                </div>
                <div class="soft-row">
                    <div style="font-weight:700;">Přeměna na hotovost (FCF)</div>
                    <div style="font-size:0.83rem; color:#475569;">Z každého dolaru tržeb firma promění <b>{fcf_margin:.1f} centů</b> ve volný peněžní tok ({fmt_money(fcf_ttm)} TTM).</div>
                </div>
                <div class="soft-row">
                    <div style="font-weight:700;">Růstová dynamika</div>
                    <div style="font-size:0.83rem; color:#475569;">Historické tempo růstu tržeb (CAGR): <b>{rev_g_txt}</b> v segmentu <b>{sector_cz}</b>.</div>
                </div>
            </div>
            """, unsafe_allow_html=True)

# ==========================================
# SEKCE 2: EKONOMICKÝ PŘÍKOP (MOAT) + ZPRÁVY
# ==========================================
st.markdown("<div class='sec-kicker'><span class='sec-num'>2.</span> EKONOMICKÝ PŘÍKOP (ECONOMIC MOAT)</div>", unsafe_allow_html=True)

rating_en, rating_cz, moat_sources, moat_verdict, moat_pros, moat_cons = analyze_moat(
    ticker_input, company_name, sector_cz, summary_raw, news,
    roic, roe, gross_margin, op_margin, fcf_margin, sec_bm, mcap
)

with st.container(border=True):
    cm1, cm2 = st.columns([1.35, 1.0])
    with cm1:
        p_no = "pill-moat-active" if rating_en == "No Moat" else "pill-moat-inactive"
        p_nar = "pill-moat-active-narrow" if rating_en == "Narrow" else "pill-moat-inactive"
        p_wid = "pill-moat-active-wide" if rating_en == "Wide" else "pill-moat-inactive"

        st.markdown(f"""
        <div class="card-title">{company_name} – {rating_cz}</div>
        <div style="margin:8px 0 14px 0;">
            <span class="{p_no}">Slabý (No Moat)</span>
            <span class="{p_nar}">Střední (Narrow)</span>
            <span class="{p_wid}">Silný (Wide)</span>
        </div>
        """, unsafe_allow_html=True)

        # 1) Nejdříve popis, v čem moat spočívá
        src_html = "".join([f"<li style='margin-bottom:5px;'><b>{t}:</b> {d}</li>" for t, d in moat_sources])
        st.markdown(f"""
        <div style="font-size:0.82rem; font-weight:800; color:#475569; text-transform:uppercase; letter-spacing:0.04em; margin-bottom:4px;">V čem spočívá konkurenční výhoda:</div>
        <ul style="margin:0 0 12px 18px; padding:0; font-size:0.9rem; color:#1e293b; line-height:1.5;">{src_html}</ul>
        <p style="font-size:0.91rem; line-height:1.58; color:#1e293b; background:#f8fafc; padding:11px 14px; border-radius:10px; border-left:4px solid {'#0d9488' if rating_en=='Wide' else ('#d97706' if rating_en=='Narrow' else '#64748b')};">{moat_verdict}</p>
        """, unsafe_allow_html=True)

    with cm2:
        items_html = ""
        for p in moat_pros[:3]:
            items_html += f"<div class='soft-row'>🟢 <span style='margin-left:5px;'>{p}</span></div>"
        for c in moat_cons[:3]:
            items_html += f"<div class='soft-row'>⚪ <span style='margin-left:5px; color:#475569;'>{c}</span></div>"
        st.markdown(f"""
        <div class="soft-panel">
            <div class="soft-panel-title">Hlavní důvody hodnocení moatu</div>
            {items_html}
        </div>
        """, unsafe_allow_html=True)

    # Zprávy, ze kterých analýza vychází
    if news:
        with st.expander(f"📰 Aktuální zprávy o {ticker_input} (kontext pro Moat a sentiment)"):
            for item in news[:5]:
                c_obj = item.get("content", {}) if isinstance(item.get("content"), dict) else item
                title = c_obj.get("title") or item.get("title")
                pub = c_obj.get("provider", {}).get("displayName", "") if isinstance(c_obj.get("provider"), dict) else item.get("publisher", "")
                link = (c_obj.get("canonicalUrl", {}).get("url") if isinstance(c_obj.get("canonicalUrl"), dict) else None) or item.get("link") or "#"
                if title:
                    st.markdown(f"- [{title}]({link}) <span class='muted'>({pub})</span>", unsafe_allow_html=True)

# ==========================================
# SEKCE 3: WALL ST PRICE TARGETS (ALPHASPREAD STYL)
# ==========================================
st.markdown("<div class='sec-kicker'><span class='sec-num'>3.</span> WALL ST PRICE TARGETS (12M VÝHLED)</div>", unsafe_allow_html=True)

t_high = info.get("targetHighPrice") or (targets.get("high") if isinstance(targets, dict) else None)
t_mean = info.get("targetMeanPrice") or (targets.get("mean") if isinstance(targets, dict) else None)
t_low = info.get("targetLowPrice") or (targets.get("low") if isinstance(targets, dict) else None)
n_analysts = info.get("numberOfAnalystOpinions")

# Záložní cílová cena z Finviz, pokud Yahoo vypadne
if not t_mean and fv_data.get("Target Price"):
    fv_tp = parse_float(fv_data.get("Target Price"))
    if fv_tp and fv_tp > 0:
        t_mean = fv_tp
        t_high = round(fv_tp * 1.25, 2)
        t_low = round(fv_tp * 0.78, 2)

with st.container(border=True):
    st.markdown(f"<div class='card-title'>{ticker_input} Price Forecast</div>", unsafe_allow_html=True)
    if t_mean and hist is not None and not hist.empty:
        upside = (t_mean - price) / price * 100
        up_cls = "pill-green-soft" if upside >= 0 else "pill-red-soft"
        sub_an = f"Na základě {n_analysts} analytiků z Wall Street" if n_analysts else "Konsenzus analytiků z Wall Street"
        st.markdown(f"<div class='muted' style='margin-bottom:10px;'>{sub_an}</div>", unsafe_allow_html=True)
        st.markdown(f"""
        <div style="display:flex; align-items:center; gap:12px; flex-wrap:wrap; margin-bottom:10px;">
            <div class="big-num">${t_mean:,.2f}</div>
            <span class="{up_cls}">{'↗' if upside>=0 else '↘'} {upside:+.0f}% Upside</span>
            <span class="muted">z dnešních <b style="color:#0f172a;">${price:,.2f}</b></span>
        </div>
        """, unsafe_allow_html=True)

        last_date = hist.index[-1].to_pydatetime()
        future_date = last_date + timedelta(days=365)

        fig_fc = go.Figure()

        # Stínované pásmo budoucnosti (12M Forecast)
        fig_fc.add_shape(
            type="rect", x0=last_date, x1=future_date, y0=0, y1=1, yref="paper",
            fillcolor="rgba(59, 130, 246, 0.05)", line_width=0, layer="below"
        )
        # Svislá čára "Dnes"
        fig_fc.add_shape(
            type="line", x0=last_date, x1=last_date, y0=0, y1=1, yref="paper",
            line=dict(dash="dot", color="#94a3b8", width=1.5)
        )

        # Kužel mezi Max a Min cílem
        if t_high and t_low:
            fig_fc.add_trace(go.Scatter(
                x=[last_date, future_date, future_date, last_date],
                y=[price, t_high, t_low, price],
                fill="toself", fillcolor="rgba(59, 130, 246, 0.11)",
                line=dict(width=0), hoverinfo="skip", showlegend=False
            ))

        # Historická cena (1 rok)
        fig_fc.add_trace(go.Scatter(
            x=hist.index, y=hist["Close"], mode="lines", name="Historická cena",
            line=dict(color="#64748b", width=1.8),
            hovertemplate="%{x|%d.%m.%Y}<br><b>$%{y:.2f}</b><extra></extra>"
        ))

        # Linie cílů (Max, Průměr, Min)
        if t_high:
            hi_pct = (t_high - price) / price * 100
            fig_fc.add_trace(go.Scatter(
                x=[last_date, future_date], y=[price, t_high], mode="lines+markers",
                line=dict(color="#94a3b8", width=1.2), marker=dict(size=[0, 7], color="#94a3b8"),
                hoverinfo="skip"
            ))
            fig_fc.add_annotation(
                x=future_date, y=t_high, xanchor="left", xshift=8, showarrow=False,
                text=f"<span style='color:#64748b;font-size:11px'>Highest</span><br><b style='color:#0f172a;font-size:13px'>${t_high:,.2f}</b> <span style='color:#0d9488;font-size:11px'>({hi_pct:+.0f}%)</span>"
            )

        fig_fc.add_trace(go.Scatter(
            x=[last_date, future_date], y=[price, t_mean], mode="lines+markers",
            line=dict(dash="dash", color="#2563eb", width=2.5), marker=dict(size=[7, 8], color=["#0f172a", "#2563eb"]),
            hoverinfo="skip"
        ))
        fig_fc.add_annotation(
            x=future_date, y=t_mean, xanchor="left", xshift=8, showarrow=False,
            text=f"<span style='color:#64748b;font-size:11px'>Average</span><br><b style='color:#0f172a;font-size:13px'>${t_mean:,.2f}</b> <span style='color:{'#0d9488' if upside>=0 else '#dc2626'};font-size:11px'>({upside:+.0f}%)</span>"
        )

        if t_low:
            lo_pct = (t_low - price) / price * 100
            fig_fc.add_trace(go.Scatter(
                x=[last_date, future_date], y=[price, t_low], mode="lines+markers",
                line=dict(color="#94a3b8", width=1.2), marker=dict(size=[0, 7], color="#94a3b8"),
                hoverinfo="skip"
            ))
            fig_fc.add_annotation(
                x=future_date, y=t_low, xanchor="left", xshift=8, showarrow=False,
                text=f"<span style='color:#64748b;font-size:11px'>Lowest</span><br><b style='color:#0f172a;font-size:13px'>${t_low:,.2f}</b> <span style='color:{'#0d9488' if lo_pct>=0 else '#dc2626'};font-size:11px'>({lo_pct:+.0f}%)</span>"
            )

        # Štítek aktuální ceny nad "Dnes"
        fig_fc.add_annotation(
            x=last_date, y=price, yshift=20, showarrow=True, arrowhead=2, arrowsize=0.8, arrowcolor="#0f172a",
            bgcolor="#0f172a", borderpad=5, font=dict(color="#ffffff", size=11),
            text=f"<b>${price:,.2f}</b>"
        )
        fig_fc.add_annotation(
            x=last_date + timedelta(days=25), y=0.96, yref="paper", xanchor="left", showarrow=False,
            font=dict(color="#64748b", size=11), text="12měsíční výhled analytiků"
        )

        fig_fc.update_layout(
            template="plotly_white",
            height=330, margin=dict(l=10, r=145, t=20, b=20),
            paper_bgcolor="#ffffff", plot_bgcolor="#ffffff",
            font=dict(color="#1e293b"),
            showlegend=False,
            xaxis=dict(showgrid=False, tickfont=dict(color="#475569")),
            yaxis=dict(showgrid=True, gridcolor="#eef2f6", tickprefix="$", tickfont=dict(color="#475569"))
        )
        st.plotly_chart(fig_fc, use_container_width=True, config=PLOT_CONFIG)

        # Pruh doporučení Buy / Hold / Sell
        if recs is not None and not recs.empty:
            r0 = recs.iloc[0]
            sb = int(r0.get("strongBuy", 0) or 0)
            b = int(r0.get("buy", 0) or 0)
            h = int(r0.get("hold", 0) or 0)
            s = int(r0.get("sell", 0) or 0) + int(r0.get("strongSell", 0) or 0)
            tot_r = sb + b + h + s
            if tot_r > 0:
                bp, hp, sp = (sb+b)/tot_r*100, h/tot_r*100, s/tot_r*100
                st.markdown(f"""
                <div style="margin-top:4px;">
                    <div style="display:flex; justify-content:space-between; font-size:0.82rem; font-weight:700; margin-bottom:5px;">
                        <span style="color:#0d9488;">Nákup (Buy): {sb+b} ({bp:.0f}%)</span>
                        <span style="color:#d97706;">Držet (Hold): {h} ({hp:.0f}%)</span>
                        <span style="color:#dc2626;">Prodat (Sell): {s} ({sp:.0f}%)</span>
                    </div>
                    <div style="display:flex; height:10px; border-radius:99px; overflow:hidden; background:#e2e8f0;">
                        <div style="width:{bp:.1f}%; background:#0d9488;"></div>
                        <div style="width:{hp:.1f}%; background:#f59e0b;"></div>
                        <div style="width:{sp:.1f}%; background:#dc2626;"></div>
                    </div>
                </div>
                """, unsafe_allow_html=True)
    else:
        st.markdown("<div class='info-box'>Pro tento ticker momentálně nejsou dostupné cílové ceny analytiků z Wall Street.</div>", unsafe_allow_html=True)

# ==========================================
# SEKCE 4: VNITŘNÍ HODNOTA (DCF MODEL) + SKÓRE
# ==========================================
st.markdown("<div class='sec-kicker'><span class='sec-num'>4.</span> VNITŘNÍ HODNOTA (DCF) A FINANČNÍ ZDRAVÍ</div>", unsafe_allow_html=True)

c_val1, c_val2 = st.columns([1.45, 1.0])

with c_val1:
    with st.container(border=True):
        st.markdown(f"<div class='card-title'>{ticker_input} Intrinsic Value (DCF)</div>", unsafe_allow_html=True)
        st.markdown("<div class='muted' style='margin-bottom:8px;'>Diskontované TTM volné peněžní toky (FCF) na 5 let + terminální hodnota</div>", unsafe_allow_html=True)

        hist_rev_cagr = calc_cagr(rev_s)
        est_g = info.get("revenueGrowth")
        if est_g is not None:
            base_g_auto = float(np.clip(est_g * 100 * 0.72, 6.0, 26.0))
        elif hist_rev_cagr is not None:
            base_g_auto = float(np.clip(hist_rev_cagr * 0.65, 6.0, 24.0))
        else:
            base_g_auto = 14.0
        base_g_auto = round(base_g_auto * 2) / 2
        beta = float(info.get("beta") or 1.15)
        base_wacc_auto = round(float(np.clip(7.5 + beta * 2.2, 8.5, 12.5)) * 2) / 2

        scenario = st.radio("Scénář", ["Bear Case", "Base Case", "Bull Case"], index=1, horizontal=True, label_visibility="collapsed")
        scen_map = {
            "Bear Case": {"g": max(base_g_auto * 0.6, 3.0), "wacc": min(base_wacc_auto + 1.5, 14.0), "tg": 2.5},
            "Base Case": {"g": base_g_auto, "wacc": base_wacc_auto, "tg": 3.0},
            "Bull Case": {"g": min(base_g_auto * 1.35, 35.0), "wacc": max(base_wacc_auto - 1.0, 7.5), "tg": 3.5},
        }
        with st.expander("⚙️ Upravit předpoklady DCF"):
            g_rate = st.slider("Roční růst FCF (roky 1–5) %", 0.0, 45.0, float(round(scen_map[scenario]["g"] * 2) / 2), 0.5) / 100
            wacc = st.slider("Diskontní sazba WACC %", 6.5, 16.0, float(scen_map[scenario]["wacc"]), 0.5) / 100
            term_g = st.slider("Terminální růst %", 1.5, 4.5, float(scen_map[scenario]["tg"]), 0.25) / 100
            sh_txt = f"{shares/1e9:.2f}B" if shares >= 1e9 else f"{shares/1e6:.1f}M"
            st.caption(f"TTM FCF: {fmt_money(fcf_ttm)} | Čistý dluh: {fmt_money(net_debt)} | Akcií: {sh_txt}")

        if fcf_ttm > 0 and shares > 0 and wacc > term_g:
            pv_fcfs, curr_fcf = 0.0, fcf_ttm
            for yr in range(1, 6):
                curr_fcf *= (1 + g_rate * (1 - 0.06 * (yr - 1)))
                pv_fcfs += curr_fcf / ((1 + wacc) ** yr)
            term_val = (curr_fcf * (1 + term_g)) / (wacc - term_g)
            intrinsic_val = max((pv_fcfs + term_val / ((1 + wacc) ** 5) - net_debt) / shares, 0.01)

            is_under = intrinsic_val >= price
            diff_pct = ((intrinsic_val - price) / intrinsic_val * 100) if is_under else ((price - intrinsic_val) / intrinsic_val * 100)
            b_html = f"<span class='pill-green'>Podhodnoceno o {diff_pct:.0f}%</span>" if is_under else f"<span class='pill-red'>Nadhodnoceno o {diff_pct:.0f}%</span>"

            max_b = max(intrinsic_val, price)
            iv_w, pr_w = intrinsic_val / max_b * 100, price / max_b * 100
            ov_w = min(iv_w, pr_w)

            st.markdown(f"""
            <div style="display:flex; justify-content:space-between; align-items:center; margin:8px 0 12px 0;">
                <div class="big-num">${intrinsic_val:,.2f}</div>
                <div>{b_html}</div>
            </div>
            <div style="margin-bottom:8px; position:relative; height:32px; background:#f1f5f9; border-radius:8px; overflow:hidden;">
                <div style="width:{iv_w:.1f}%; height:100%; background:{'#5eead4' if is_under else '#64748b'};">
                    <div style="width:{(ov_w/iv_w*100) if iv_w>0 else 0:.1f}%; height:100%; background:#475569;"></div>
                </div>
                <div style="position:absolute; top:6px; left:12px; color:#fff; font-weight:700; font-size:0.82rem;">Vnitřní hodnota</div>
                <div style="position:absolute; top:6px; right:12px; color:#0f172a; font-weight:700; font-size:0.82rem;">${intrinsic_val:,.2f}</div>
            </div>
            <div style="margin-bottom:14px; position:relative; height:32px; background:#f1f5f9; border-radius:8px; overflow:hidden;">
                <div style="width:{pr_w:.1f}%; height:100%; background:{'#94a3b8' if is_under else '#fca5a5'};">
                    <div style="width:{(ov_w/pr_w*100) if pr_w>0 else 0:.1f}%; height:100%; background:#94a3b8;"></div>
                </div>
                <div style="position:absolute; top:6px; left:12px; color:#fff; font-weight:700; font-size:0.82rem;">Tržní cena</div>
                <div style="position:absolute; top:6px; right:12px; color:#0f172a; font-weight:700; font-size:0.82rem;">${price:,.2f}</div>
            </div>
            """, unsafe_allow_html=True)

            z1, z2, z3 = st.columns(3)
            z1.markdown(f"<div class='metric-tile'><div class='metric-tile-label'>Férová cena</div><div class='metric-tile-val'>${intrinsic_val:,.2f}</div></div>", unsafe_allow_html=True)
            z2.markdown(f"<div class='metric-tile'><div class='metric-tile-label'>Nákup (-15%)</div><div class='metric-tile-val' style='color:#0d9488 !important;'>${intrinsic_val*0.85:,.2f}</div></div>", unsafe_allow_html=True)
            z3.markdown(f"<div class='metric-tile'><div class='metric-tile-label'>Sleva (-30%)</div><div class='metric-tile-val' style='color:#15803d !important;'>${intrinsic_val*0.70:,.2f}</div></div>", unsafe_allow_html=True)
        else:
            st.markdown("<div class='warn-box'>Firma má záporný TTM volný peněžní tok (FCF) – klasický DCF model nelze spolehlivě spočítat.</div>", unsafe_allow_html=True)

with c_val2:
    # Profitability + Solvency kompaktně vpravo
    prof_score = int(round(min(35, max(0, roic * 1.3)) + min(30, max(0, roe * 0.9)) + min(35, max(0, fcf_margin * 1.15))))
    int_cov = (ebit_ttm / int_exp_ttm) if int_exp_ttm > 0 else (99.0 if ebit_ttm > 0 else 0.0)
    curr_ratio = float(info.get("currentRatio") or ((ca / cl) if cl > 0 else 0.0))
    z_score = (1.2*((ca-cl)/ta) + 1.4*(re_val/ta) + 3.3*(ebit_ttm/ta) + 0.6*(mcap/tl) + 1.0*(rev_ttm/ta)) if (ta > 0 and tl > 0) else None
    solv_score = (35 if int_cov >= 10 else (22 if int_cov >= 3 else 6)) + \
                 (35 if (z_score and z_score >= 3.0) else (20 if (z_score and z_score >= 1.8) else 8)) + \
                 (30 if curr_ratio >= 1.5 else (18 if curr_ratio >= 1.0 else 6))

    sc_c = lambda sc: "#0d9488" if sc >= 70 else ("#d97706" if sc >= 45 else "#dc2626")
    with st.container(border=True):
        s_a, s_b = st.columns(2)
        with s_a:
            st.markdown(f"<div style='font-size:1.7rem; font-weight:900; color:{sc_c(prof_score)};'>{prof_score}<span style='font-size:0.9rem;color:#64748b;'>/100</span></div><div style='font-size:0.75rem;font-weight:800;color:#475569;margin-bottom:10px;'>ZISKOVOST</div>", unsafe_allow_html=True)
            st.markdown(f"""
            <div class="check-item"><span>ROIC</span><b>{roic:.1f}%</b></div>
            <div class="check-item"><span>ROE</span><b>{roe:.1f}%</b></div>
            <div class="check-item"><span>FCF marže</span><b>{fcf_margin:.1f}%</b></div>
            """, unsafe_allow_html=True)
        with s_b:
            z_txt = f"{z_score:.2f}" if z_score is not None else "N/A"
            st.markdown(f"<div style='font-size:1.7rem; font-weight:900; color:{sc_c(solv_score)};'>{solv_score}<span style='font-size:0.9rem;color:#64748b;'>/100</span></div><div style='font-size:0.75rem;font-weight:800;color:#475569;margin-bottom:10px;'>SOLVENTNOST</div>", unsafe_allow_html=True)
            st.markdown(f"""
            <div class="check-item"><span>Krytí úroků</span><b>{int_cov:.1f}×</b></div>
            <div class="check-item"><span>Altman Z</span><b>{z_txt}</b></div>
            <div class="check-item"><span>Likvidita</span><b>{curr_ratio:.2f}</b></div>
            """, unsafe_allow_html=True)

        # Rychlé násobky dole ve stejné kartě
        pe = info.get("trailingPE") or ((mcap / net_ttm) if (mcap > 0 and net_ttm > 0) else None)
        f_pe = info.get("forwardPE") or parse_float(fv_data.get("Forward P/E"))
        p_fcf = (mcap / fcf_ttm) if (mcap > 0 and fcf_ttm > 0) else None
        ev_eb = info.get("enterpriseToEbitda") or ((ev / ebitda_ttm) if (ev > 0 and ebitda_ttm > 0) else None)
        st.markdown(f"""
        <div style="display:grid; grid-template-columns:repeat(4,1fr); gap:6px; margin-top:8px;">
            <div class="metric-tile" style="padding:8px 4px;margin:0;"><div class="metric-tile-label">P/E</div><div class="metric-tile-val" style="font-size:1rem;">{f'{pe:.1f}×' if pe else 'N/A'}</div></div>
            <div class="metric-tile" style="padding:8px 4px;margin:0;"><div class="metric-tile-label">Fwd P/E</div><div class="metric-tile-val" style="font-size:1rem;">{f'{f_pe:.1f}×' if f_pe else 'N/A'}</div></div>
            <div class="metric-tile" style="padding:8px 4px;margin:0;"><div class="metric-tile-label">P/FCF</div><div class="metric-tile-val" style="font-size:1rem;">{f'{p_fcf:.1f}×' if p_fcf else 'N/A'}</div></div>
            <div class="metric-tile" style="padding:8px 4px;margin:0;"><div class="metric-tile-label">EV/EBITDA</div><div class="metric-tile-val" style="font-size:1rem;">{f'{ev_eb:.1f}×' if ev_eb else 'N/A'}</div></div>
        </div>
        """, unsafe_allow_html=True)

# ==========================================
# SEKCE 5: FINANČNÍ VÝKONNOST V MŘÍŽCE 3×2 (JAKO NA SCREENU)
# ==========================================
st.markdown("<div class='sec-kicker'><span class='sec-num'>5.</span> FINANČNÍ VÝKONNOST (PŘEHLED 3×2)</div>", unsafe_allow_html=True)

freq = st.radio("Období zobrazení:", ["Roční (Annual)", "Kvartální (Quarterly)", "Roční + TTM"], index=2, horizontal=True, label_visibility="collapsed")

def render_mini_fin_card(title, annual_s, quart_s, ttm_val=None, is_eps=False):
    with st.container(border=True):
        if freq == "Kvartální (Quarterly)" and quart_s is not None and not quart_s.empty:
            s = quart_s.sort_index().tail(8)
            labels = [f"Q{(d.month-1)//3+1} '{str(d.year)[2:]}" for d in s.index]
            vals = list(s.values)
            headline = vals[-1]
            yoy = ((vals[-1] - vals[-5]) / abs(vals[-5]) * 100) if len(vals) >= 5 and vals[-5] != 0 else None
            g3 = ((vals[-1] - vals[0]) / abs(vals[0]) * 100) if len(vals) >= 4 and vals[0] > 0 and vals[-1] > 0 else None
        else:
            if annual_s is None or annual_s.empty:
                st.markdown(f"<div class='fin-label'>{title}</div><div class='muted'>Data nedostupná</div>", unsafe_allow_html=True)
                return
            s = annual_s.sort_index()
            labels = [str(d.year) for d in s.index]
            vals = list(s.values)
            if freq == "Roční + TTM" and ttm_val is not None and not is_eps and ttm_val != 0:
                labels.append("TTM")
                vals.append(ttm_val)
            headline = vals[-1]
            yoy = ((vals[-1] - vals[-2]) / abs(vals[-2]) * 100) if len(vals) >= 2 and vals[-2] != 0 else None
            g3 = calc_cagr(s)

        val_str = f"${headline:.2f}" if is_eps else fmt_money(headline, short_small=True)
        yoy_html = ""
        if yoy is not None:
            cls = "pill-green-soft" if yoy >= 0 else "pill-red-soft"
            yoy_html = f"<span class='{cls}'>{'▲' if yoy>=0 else '▼'} {yoy:+.0f}%</span>"

        st.markdown(f"""
        <div style="display:flex; justify-content:space-between; align-items:flex-start;">
            <div>
                <div class="fin-num">{val_str}</div>
                <div class="fin-label">{title}</div>
            </div>
            <div>{yoy_html}</div>
        </div>
        """, unsafe_allow_html=True)

        colors = [
            "#ef4444" if v < 0 else ("#38bdf8" if i == len(vals) - 1 else "#8ba3b8")
            for i, v in enumerate(vals)
        ]
        hover_txt = [f"${v:.2f}" if is_eps else fmt_money(v) for v in vals]

        fig = go.Figure(go.Bar(
            x=labels, y=vals, marker_color=colors,
            customdata=hover_txt,
            hovertemplate="<b>%{x}</b><br>%{customdata}<extra></extra>"
        ))
        fig.update_layout(
            template="plotly_white",
            height=135, margin=dict(l=2, r=2, t=12, b=18),
            paper_bgcolor="#ffffff", plot_bgcolor="#ffffff",
            xaxis=dict(type="category", showgrid=False, tickfont=dict(size=10, color="#64748b")),
            yaxis=dict(visible=False),
            bargap=0.35
        )
        st.plotly_chart(fig, use_container_width=True, config=PLOT_CONFIG)

        cagr_str = f"<span style='color:{'#0d9488' if g3>=0 else '#dc2626'};'>{g3:+.0f}%</span>" if g3 is not None else "–"
        yoy_str = f"<span style='color:{'#0d9488' if (yoy and yoy>=0) else '#dc2626'};'>{yoy:+.0f}%</span>" if yoy is not None else "–"
        st.markdown(f"""
        <div style="margin-top:-6px;">
            <span class="growth-chip">1Y {yoy_str}</span>
            <span class="growth-chip">CAGR {cagr_str}</span>
        </div>
        """, unsafe_allow_html=True)

r1_c1, r1_c2, r1_c3 = st.columns(3)
with r1_c1:
    render_mini_fin_card("Revenue (Tržby)", rev_s, q_rev_s, rev_ttm)
with r1_c2:
    render_mini_fin_card("Operating Income", op_inc_s, q_op_s, ebit_ttm)
with r1_c3:
    render_mini_fin_card("Net Income", net_inc_s, q_net_s, net_ttm)

r2_c1, r2_c2, r2_c3 = st.columns(3)
with r2_c1:
    render_mini_fin_card("Diluted EPS", eps_s, q_eps_s, is_eps=True)
with r2_c2:
    render_mini_fin_card("Operating Cash Flow", ocf_s, q_ocf_s, ocf_ttm)
with r2_c3:
    render_mini_fin_card("Free Cash Flow", fcf_s, q_fcf_s, fcf_ttm)

# ==========================================
# SEKCE 6: VÝVOJ MARŽÍ VS. PRŮMĚR SEKTORU (ŠEDÁ ČÁRKOVANÁ LAJNA)
# ==========================================
st.markdown("<div class='sec-kicker'><span class='sec-num'>6.</span> VÝVOJ MARŽÍ V ČASE VS. PRŮMĚR SEKTORU</div>", unsafe_allow_html=True)

with st.container(border=True):
    st.markdown(f"<div class='card-title'>Marže {ticker_input} vs. benchmark sektoru ({sector_cz})</div>", unsafe_allow_html=True)
    st.markdown(f"<div class='muted' style='margin-bottom:8px;'>Šedé čárkované čáry ukazují typický průměr hrubé ({sec_bm['gross_m']:.0f}%) a provozní ({sec_bm['op_m']:.0f}%) marže v sektoru {sector_cz}</div>", unsafe_allow_html=True)

    if rev_s is not None and not rev_s.empty:
        rev_sorted = rev_s.sort_index()
        x_labels = [str(d.year) for d in rev_sorted.index] + ["TTM"]

        fig_m = go.Figure()

        # Šedé čárkované benchmarky sektoru
        fig_m.add_trace(go.Scatter(
            x=x_labels, y=[sec_bm["gross_m"]] * len(x_labels),
            mode="lines", name=f"Průměr sektoru – Hrubá ({sec_bm['gross_m']:.0f}%)",
            line=dict(color="#94a3b8", width=2, dash="dash"),
            hovertemplate=f"Průměr sektoru ({sector_cz}) – Hrubá marže: <b>{sec_bm['gross_m']:.1f}%</b><extra></extra>"
        ))
        fig_m.add_trace(go.Scatter(
            x=x_labels, y=[sec_bm["op_m"]] * len(x_labels),
            mode="lines", name=f"Průměr sektoru – Provozní ({sec_bm['op_m']:.0f}%)",
            line=dict(color="#64748b", width=2, dash="dot"),
            hovertemplate=f"Průměr sektoru ({sector_cz}) – Provozní marže: <b>{sec_bm['op_m']:.1f}%</b><extra></extra>"
        ))

        margin_specs = [
            ("Hrubá marže", gross_s, gross_margin, "#0d9488"),
            ("Provozní marže", op_inc_s, op_margin, "#2563eb"),
            ("Čistá marže", net_inc_s, net_margin, "#7c3aed"),
            ("FCF marže", fcf_s, fcf_margin, "#f59e0b"),
        ]
        for label, s_data, ttm_m, color in margin_specs:
            if s_data is not None and not s_data.empty:
                aligned = s_data.reindex(rev_sorted.index)
                vals = list((aligned / rev_sorted * 100).round(1)) + [round(ttm_m, 1)]
                fig_m.add_trace(go.Scatter(
                    x=x_labels, y=vals, mode="lines+markers+text", name=label,
                    line=dict(color=color, width=3, shape="spline"),
                    marker=dict(size=7, line=dict(width=1.5, color="#ffffff")),
                    text=[f"{v:.0f}%" if pd.notna(v) else "" for v in vals],
                    textposition="top center", textfont=dict(size=10, color=color),
                    hovertemplate=f"<b>{label}</b><br>%{{x}}: <b>%{{y:.1f}}%</b><extra></extra>"
                ))

        fig_m.add_hline(y=0, line_dash="solid", line_color="#cbd5e1", line_width=1)
        fig_m.update_layout(
            template="plotly_white",
            height=360, margin=dict(l=10, r=10, t=22, b=10),
            paper_bgcolor="#ffffff", plot_bgcolor="#ffffff",
            font=dict(color="#1e293b"),
            xaxis=dict(type="category", showgrid=False, tickfont=dict(color="#334155", size=12)),
            yaxis=dict(showgrid=True, gridcolor="#eef2f6", ticksuffix="%", tickfont=dict(color="#334155", size=12)),
            legend=dict(orientation="h", y=-0.18, x=0.5, xanchor="center", font=dict(color="#1e293b", size=11))
        )
        st.plotly_chart(fig_m, use_container_width=True, config=PLOT_CONFIG)
    else:
        st.markdown("<div class='info-box'>Historická data pro výpočet marží nejsou dostupná.</div>", unsafe_allow_html=True)

# ==========================================
# SEKCE 7: KONKURENCE V SEKTORU (COMPETITIVE LANDSCAPE)
# ==========================================
st.markdown("<div class='sec-kicker'><span class='sec-num'>7.</span> KONKURENCE V SEKTORU (COMPETITIVE LANDSCAPE)</div>", unsafe_allow_html=True)

peer_list = list(dict.fromkeys([ticker_input] + sec_bm["peers"]))[:6]
peers_df = load_peers_data(tuple(peer_list))

with st.container(border=True):
    st.markdown(f"<div class='card-title'>Porovnání {ticker_input} s konkurenty v sektoru {sector_cz}</div>", unsafe_allow_html=True)

    if not peers_df.empty and len(peers_df) >= 2:
        metric_choice = st.radio(
            "Metrika na svislé ose:",
            ["Provozní marže (%)", "Hrubá marže (%)", "Růst tržeb (%)"],
            horizontal=True
        )
        plot_df = peers_df.dropna(subset=[metric_choice, "MCap"]).copy()

        if not plot_df.empty:
            avg_peer = plot_df[metric_choice].mean()
            fig_p = go.Figure()

            # Šedá čárkovaná lajna průměru konkurentů
            fig_p.add_hline(
                y=avg_peer, line_dash="dash", line_color="#64748b", line_width=1.8,
                annotation_text=f"Průměr konkurentů: {avg_peer:.1f}%",
                annotation_position="top left",
                annotation_font=dict(color="#334155", size=11)
            )

            # Konkurenti
            others = plot_df[plot_df["Ticker"] != ticker_input]
            target_row = plot_df[plot_df["Ticker"] == ticker_input]

            if not others.empty:
                fig_p.add_trace(go.Scatter(
                    x=others["MCap"], y=others[metric_choice],
                    mode="markers+text", name="Konkurenti",
                    marker=dict(size=18, color="#f8fafc", line=dict(width=2.5, color="#64748b")),
                    text=[f"<b>{r['Ticker']}</b> {r[metric_choice]:+.0f}%" if metric_choice == "Růst tržeb (%)" else f"<b>{r['Ticker']}</b> {r[metric_choice]:.0f}%" for _, r in others.iterrows()],
                    textposition="bottom center", textfont=dict(color="#334155", size=11),
                    customdata=others[["Název", "MCap"]].values,
                    hovertemplate="<b>%{customdata[0]}</b><br>" + metric_choice + ": <b>%{y:.1f}%</b><extra></extra>"
                ))

            if not target_row.empty:
                fig_p.add_trace(go.Scatter(
                    x=target_row["MCap"], y=target_row[metric_choice],
                    mode="markers+text", name=ticker_input,
                    marker=dict(size=24, color="#0d9488", line=dict(width=3, color="#ccfbf1")),
                    text=[f"<b>{r['Ticker']}</b> {r[metric_choice]:+.0f}%" if metric_choice == "Růst tržeb (%)" else f"<b>{r['Ticker']}</b> {r[metric_choice]:.0f}%" for _, r in target_row.iterrows()],
                    textposition="top center", textfont=dict(color="#0f172a", size=12),
                    hovertemplate=f"<b>{company_name} ({ticker_input})</b><br>{metric_choice}: <b>%{{y:.1f}}%</b><extra></extra>"
                ))

            fig_p.update_layout(
                template="plotly_white",
                height=340, margin=dict(l=10, r=20, t=25, b=20),
                paper_bgcolor="#ffffff", plot_bgcolor="#ffffff",
                font=dict(color="#1e293b"), showlegend=False,
                xaxis=dict(type="log", title="Tržní kapitalizace (USD, log škála → větší firma)", showgrid=True, gridcolor="#f1f5f9", tickfont=dict(color="#475569"), title_font=dict(color="#475569", size=11)),
                yaxis=dict(title=metric_choice, ticksuffix="%", showgrid=True, gridcolor="#f1f5f9", tickfont=dict(color="#475569"), title_font=dict(color="#475569", size=11))
            )
            st.plotly_chart(fig_p, use_container_width=True, config=PLOT_CONFIG)

        # Čistá HTML tabulka konkurentů + krátké představení
        rows_html = ""
        for _, r in peers_df.sort_values("MCap", ascending=False).iterrows():
            tk = r["Ticker"]
            cls = "highlight-row" if tk == ticker_input else ""
            desc = PEER_DESCRIPTIONS.get(tk, f"Konkurent v sektoru {sector_cz}.")
            rg = f"{r['Růst tržeb (%)']:+.1f}%" if pd.notna(r["Růst tržeb (%)"]) else "N/A"
            gm = f"{r['Hrubá marže (%)']:.1f}%" if pd.notna(r["Hrubá marže (%)"]) else "N/A"
            om = f"{r['Provozní marže (%)']:.1f}%" if pd.notna(r["Provozní marže (%)"]) else "N/A"
            pe_v = f"{r['P/E']:.1f}×" if pd.notna(r["P/E"]) else "N/A"
            rows_html += f"""
            <tr class="{cls}">
                <td><b>{tk}</b></td>
                <td>{r['Název']}</td>
                <td>{fmt_money(r['MCap'])}</td>
                <td>{rg}</td>
                <td>{gm}</td>
                <td>{om}</td>
                <td>{pe_v}</td>
                <td style="white-space:normal; min-width:240px; color:#475569;">{desc}</td>
            </tr>
            """

        st.markdown(f"""
        <div class="clean-table-wrap">
            <table class="clean-table">
                <thead>
                    <tr>
                        <th>Ticker</th><th>Společnost</th><th>Tržní kap.</th>
                        <th>Růst tržeb</th><th>Hrubá m.</th><th>Provozní m.</th><th>P/E</th>
                        <th>Krátké představení</th>
                    </tr>
                </thead>
                <tbody>{rows_html}</tbody>
            </table>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown("<div class='info-box'>Data konkurentů v sektoru se nepodařilo načíst.</div>", unsafe_allow_html=True)

# ==========================================
# SEKCE 8: OPENINSIDER – ŽIVÉ TRANSAKCE MANAGEMENTU
# ==========================================
st.markdown("<div class='sec-kicker'><span class='sec-num'>8.</span> INSIDER TRADING (OPENINSIDER.COM)</div>", unsafe_allow_html=True)

with st.container(border=True):
    c_in1, c_in2 = st.columns([3, 1])
    with c_in1:
        st.markdown(f"<div class='card-title'>Transakce managementu – {ticker_input}</div>", unsafe_allow_html=True)
        st.markdown("<div class='muted'>Přímé stažení SEC Form 4 hlášení z databáze OpenInsider (nákupy = P, prodeje = S)</div>", unsafe_allow_html=True)
    with c_in2:
        st.markdown(f"<div style='text-align:right; padding-top:4px;'><a href='{oi_url}' target='_blank' style='text-decoration:none; background:#f1f5f9; color:#1d4ed8; padding:6px 12px; border-radius:8px; font-weight:700; font-size:0.82rem; border:1px solid #cbd5e1;'>Otevřít OpenInsider ↗</a></div>", unsafe_allow_html=True)

    if oi_df is not None and not oi_df.empty:
        # Výpočet souhrnů z OpenInsideru
        val_col = "Value" if "Value" in oi_df.columns else oi_df.columns[-1]
        type_col = "Trade Type" if "Trade Type" in oi_df.columns else oi_df.columns[6]

        vals_num = oi_df[val_col].apply(parse_float).fillna(0)
        is_buy = oi_df[type_col].astype(str).str.contains("P - Purchase|Purchase", case=False, na=False)
        is_sell = oi_df[type_col].astype(str).str.contains("S - Sale|Sale", case=False, na=False)

        buy_sum = vals_num[is_buy].abs().sum()
        sell_sum = vals_num[is_sell].abs().sum()
        buy_cnt, sell_cnt = int(is_buy.sum()), int(is_sell.sum())

        m_i1, m_i2, m_i3 = st.columns(3)
        m_i1.markdown(f"<div class='metric-tile'><div class='metric-tile-label'>Nákupy insiderů ({buy_cnt}×)</div><div class='metric-tile-val' style='color:#0d9488 !important;'>{fmt_money(buy_sum)}</div></div>", unsafe_allow_html=True)
        m_i2.markdown(f"<div class='metric-tile'><div class='metric-tile-label'>Prodeje insiderů ({sell_cnt}×)</div><div class='metric-tile-val' style='color:#dc2626 !important;'>{fmt_money(sell_sum)}</div></div>", unsafe_allow_html=True)
        sig_txt = "Býčí signál (Nákupy)" if buy_cnt > 0 and buy_sum >= sell_sum else ("Smíšené" if buy_cnt > 0 else "Pouze prodeje")
        sig_col = "#0d9488" if "Býčí" in sig_txt else ("#d97706" if "Smíšené" in sig_txt else "#475569")
        m_i3.markdown(f"<div class='metric-tile'><div class='metric-tile-label'>Aktivita (poslední 2 roky)</div><div class='metric-tile-val' style='color:{sig_col} !important; font-size:1.05rem;'>{sig_txt}</div></div>", unsafe_allow_html=True)

        # Čistá HTML tabulka z OpenInsider
        keep_cols = [c for c in ["Trade Date", "Insider Name", "Title", "Trade Type", "Price", "Qty", "ΔOwn", "Value"] if c in oi_df.columns]
        disp_oi = oi_df[keep_cols].head(15)

        th_html = "".join([f"<th>{c}</th>" for c in disp_oi.columns])
        tr_html = ""
        for _, row in disp_oi.iterrows():
            tds = ""
            for col in disp_oi.columns:
                val = str(row[col])
                if col == "Trade Type":
                    if "Purchase" in val or val.startswith("P"):
                        tds += f"<td><span class='pill-green-soft'>{val}</span></td>"
                    elif "Sale" in val or val.startswith("S"):
                        tds += f"<td><span class='pill-red-soft'>{val}</span></td>"
                    else:
                        tds += f"<td><span class='pill-gray'>{val}</span></td>"
                elif col == "Value":
                    v_col = "#0d9488" if val.startswith("+") else "#dc2626"
                    tds += f"<td style='font-weight:700; color:{v_col};'>{val}</td>"
                else:
                    tds += f"<td>{val}</td>"
            tr_html += f"<tr>{tds}</tr>"

        st.markdown(f"""
        <div class="clean-table-wrap">
            <table class="clean-table">
                <thead><tr>{th_html}</tr></thead>
                <tbody>{tr_html}</tbody>
            </table>
        </div>
        """, unsafe_allow_html=True)

    elif yf_ins is not None and not yf_ins.empty:
        st.markdown("<div class='info-box'>OpenInsider u této firmy nemá záznamy (často u neamerických firem mimo SEC Form 4) – zobrazuji záložní data z Yahoo Finance.</div>", unsafe_allow_html=True)
        show_cols = [c for c in ["Start Date", "Insider", "Position", "Transaction", "Shares", "Value"] if c in yf_ins.columns]
        disp_yf = yf_ins[show_cols].head(12) if show_cols else yf_ins.head(12)
        th_html = "".join([f"<th>{c}</th>" for c in disp_yf.columns])
        tr_html = "".join(["<tr>" + "".join([f"<td>{row[c]}</td>" for c in disp_yf.columns]) + "</tr>" for _, row in disp_yf.iterrows()])
        st.markdown(f"<div class='clean-table-wrap'><table class='clean-table'><thead><tr>{th_html}</tr></thead><tbody>{tr_html}</tbody></table></div>", unsafe_allow_html=True)
    else:
        st.markdown("<div class='info-box'>Pro tento ticker nebyly na OpenInsider.com ani Yahoo Finance nalezeny nedávné insider transakce (u zahraničních ADR firem jako např. GRAB se SEC Form 4 standardně nepodává).</div>", unsafe_allow_html=True)

st.markdown("<div class='muted' style='text-align:center; padding:14px 0 20px 0;'>AlphaTerminal • Data: Yahoo Finance, OpenInsider, Finviz • Vzdělávací a analytický nástroj, nikoliv investiční doporučení.</div>", unsafe_allow_html=True)
