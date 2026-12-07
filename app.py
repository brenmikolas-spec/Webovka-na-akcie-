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
# NASTAVENÍ STRÁNKY
# ==========================================
st.set_page_config(
    page_title="AlphaTerminal | Analýza akcií",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed"
)

PLOT_CONFIG = {"displayModeBar": False}

def render_html(html_str: str):
    """Odstraní počáteční mezery z každého řádku, aby Markdown nikdy nevykreslil HTML jako kód."""
    cleaned = "\n".join(line.strip() for line in html_str.splitlines() if line.strip())
    st.markdown(cleaned, unsafe_allow_html=True)

# ==========================================
# PROFESIONÁLNÍ FINTECH CSS (KOYFIN / ALPHASPREAD STYL)
# ==========================================
render_html("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

:root {
    --primary-color: #2563eb;
    --background-color: #f4f6fa;
    --secondary-background-color: #ffffff;
    --text-color: #0f172a;
}

.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
    background-color: #f4f6fa !important;
    color: #0f172a !important;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif !important;
}

.block-container {
    max-width: 1200px !important;
    padding-top: 1.4rem !important;
    padding-bottom: 3rem !important;
}

#MainMenu, footer {visibility: hidden;}
header {background-color: transparent !important;}

/* Čisté karty bez ošklivých tmavých okrajů a bez přetékání */
div[data-testid="stVerticalBlockBorderWrapper"] {
    background-color: #ffffff !important;
    border-radius: 16px !important;
    border: 1px solid #e5eaf2 !important;
    box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03), 0 6px 20px rgba(15, 23, 42, 0.035) !important;
    padding: 20px 22px !important;
    margin-bottom: 14px !important;
    overflow: hidden !important;
    box-sizing: border-box !important;
}
div[data-testid="stVerticalBlockBorderWrapper"] > div {
    border: none !important;
    box-shadow: none !important;
    background: transparent !important;
}

/* Samostatná čistá HTML karta (pro sekce bez Streamlit widgetů – nulové přetékání) */
.pro-card {
    background: #ffffff;
    border: 1px solid #e5eaf2;
    border-radius: 16px;
    box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03), 0 6px 20px rgba(15, 23, 42, 0.035);
    padding: 22px 24px;
    margin-bottom: 14px;
    box-sizing: border-box;
    overflow: hidden;
}

h1, h2, h3, h4, p, label, li {
    color: #0f172a !important;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
}

/* Inputy a tlačítka (vždy světlé a čitelné) */
div[data-baseweb="input"], div[data-baseweb="base-input"], input {
    background-color: #ffffff !important;
    color: #0f172a !important;
    -webkit-text-fill-color: #0f172a !important;
    border-radius: 10px !important;
}
div[data-baseweb="input"] {
    border: 1px solid #d8e0ec !important;
}
.stButton > button {
    background-color: #ffffff !important;
    color: #0f172a !important;
    border: 1px solid #d8e0ec !important;
    border-radius: 10px !important;
    font-weight: 600 !important;
    height: 40px !important;
    transition: all 0.15s ease !important;
}
.stButton > button:hover {
    background-color: #f8fafc !important;
    border-color: #94a3b8 !important;
}

/* Expander */
[data-testid="stExpander"] {
    background-color: #f8fafc !important;
    border: 1px solid #e5eaf2 !important;
    border-radius: 12px !important;
    overflow: hidden !important;
}
[data-testid="stExpander"] summary, [data-testid="stExpander"] summary span {
    color: #334155 !important;
    font-weight: 600 !important;
    font-size: 0.88rem !important;
}

/* Přeměna ošklivých radio puntíků na elegantní AlphaSpread přepínače */
div[role="radiogroup"] {
    background: #eef2f7 !important;
    padding: 4px !important;
    border-radius: 11px !important;
    display: inline-flex !important;
    flex-direction: row !important;
    gap: 3px !important;
    width: auto !important;
    margin-bottom: 8px !important;
}
div[role="radiogroup"] > label {
    background: transparent !important;
    border-radius: 8px !important;
    padding: 5px 14px !important;
    margin: 0 !important;
    cursor: pointer !important;
    border: 1px solid transparent !important;
    transition: all 0.15s ease !important;
}
div[role="radiogroup"] > label:has(input:checked) {
    background: #ffffff !important;
    box-shadow: 0 1px 4px rgba(15, 23, 42, 0.10) !important;
    border: 1px solid #e2e8f0 !important;
}
div[role="radiogroup"] > label > div:first-child {
    display: none !important;
}
div[role="radiogroup"] > label p {
    font-size: 0.82rem !important;
    font-weight: 600 !important;
    color: #64748b !important;
    margin: 0 !important;
}
div[role="radiogroup"] > label:has(input:checked) p {
    color: #0f172a !important;
    font-weight: 700 !important;
}

/* Nadpisy sekcí */
.sec-kicker {
    font-size: 0.85rem;
    font-weight: 800;
    color: #334155 !important;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    margin: 26px 0 10px 4px;
    display: flex;
    align-items: center;
    gap: 8px;
}
.sec-num {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 22px;
    height: 22px;
    border-radius: 6px;
    background: #e2e8f0;
    color: #334155 !important;
    font-size: 0.74rem;
    font-weight: 800;
}
.card-title {
    font-size: 1.15rem;
    font-weight: 800;
    color: #0f172a !important;
    letter-spacing: -0.015em;
    margin-bottom: 2px;
}
.muted {
    color: #64748b !important;
    font-size: 0.85rem;
}
.big-num {
    font-size: 2.1rem;
    font-weight: 800;
    color: #0f172a !important;
    line-height: 1.1;
    letter-spacing: -0.025em;
}
.fin-num {
    font-size: 1.75rem;
    font-weight: 800;
    color: #1d63b8 !important;
    line-height: 1.05;
    letter-spacing: -0.02em;
}
.fin-label {
    font-size: 0.71rem;
    font-weight: 800;
    color: #475569 !important;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    margin-top: 3px;
}

/* Barevné štítky */
.pill-green { background:#0d9488; color:#fff !important; padding:4px 11px; border-radius:8px; font-weight:700; font-size:0.82rem; display:inline-block; }
.pill-green-soft { background:#dcfce7; color:#15803d !important; padding:3px 9px; border-radius:7px; font-weight:700; font-size:0.78rem; display:inline-block; }
.pill-red { background:#dc2626; color:#fff !important; padding:4px 11px; border-radius:8px; font-weight:700; font-size:0.82rem; display:inline-block; }
.pill-red-soft { background:#fee2e2; color:#b91c1c !important; padding:3px 9px; border-radius:7px; font-weight:700; font-size:0.78rem; display:inline-block; }
.pill-gray { background:#f1f5f9; color:#475569 !important; padding:4px 10px; border-radius:7px; font-weight:600; font-size:0.78rem; display:inline-block; margin-right:6px; margin-bottom:4px; }

.pill-moat-wide { background:#0d9488; color:#fff !important; padding:4px 12px; border-radius:7px; font-weight:700; font-size:0.8rem; display:inline-block; margin-right:4px; }
.pill-moat-narrow { background:#d97706; color:#fff !important; padding:4px 12px; border-radius:7px; font-weight:700; font-size:0.8rem; display:inline-block; margin-right:4px; }
.pill-moat-none { background:#475569; color:#fff !important; padding:4px 12px; border-radius:7px; font-weight:700; font-size:0.8rem; display:inline-block; margin-right:4px; }
.pill-moat-off { background:#f1f5f9; color:#94a3b8 !important; padding:4px 12px; border-radius:7px; font-weight:600; font-size:0.8rem; display:inline-block; margin-right:4px; }

/* Vnitřní panely a mřížky */
.grid-2 { display:grid; grid-template-columns: 1.35fr 1fr; gap:20px; align-items:stretch; }
.grid-3 { display:grid; grid-template-columns: repeat(3, 1fr); gap:12px; }
.grid-4 { display:grid; grid-template-columns: repeat(4, 1fr); gap:8px; }
@media (max-width: 768px) {
    .grid-2, .grid-3 { grid-template-columns: 1fr; }
    .grid-4 { grid-template-columns: repeat(2, 1fr); }
}

.soft-panel {
    background: #f8fafc;
    border: 1px solid #e9eef5;
    border-radius: 12px;
    padding: 16px 18px;
    box-sizing: border-box;
}
.soft-panel-title {
    font-size: 0.72rem;
    font-weight: 800;
    color: #64748b !important;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    margin-bottom: 10px;
}
.soft-row {
    padding: 9px 0;
    border-bottom: 1px solid #e9eef5;
    font-size: 0.86rem;
    color: #1e293b !important;
    line-height: 1.45;
}
.soft-row:last-child { border-bottom:none; padding-bottom:0; }

.metric-tile {
    background: #f8fafc;
    border: 1px solid #e9eef5;
    border-radius: 12px;
    padding: 12px 10px;
    text-align: center;
    box-sizing: border-box;
}
.metric-tile-label {
    font-size: 0.7rem;
    font-weight: 700;
    color: #64748b !important;
    text-transform: uppercase;
    letter-spacing: 0.04em;
}
.metric-tile-val {
    font-size: 1.2rem;
    font-weight: 800;
    color: #0f172a !important;
    margin-top: 3px;
}
.check-item {
    display: flex;
    justify-content: space-between;
    align-items: center;
    background: #f8fafc;
    border: 1px solid #eef2f6;
    border-radius: 9px;
    padding: 7px 11px;
    margin-bottom: 6px;
    font-size: 0.84rem;
    color: #1e293b !important;
}
.growth-chip {
    display: inline-block;
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 6px;
    padding: 2px 7px;
    font-size: 0.71rem;
    font-weight: 700;
    color: #475569 !important;
    margin-right: 5px;
}
.info-box {
    background: #eff6ff;
    border: 1px solid #bfdbfe;
    color: #1e3a8a !important;
    padding: 11px 14px;
    border-radius: 10px;
    font-size: 0.88rem;
}
.warn-box {
    background: #fffbeb;
    border: 1px solid #fde68a;
    color: #92400e !important;
    padding: 11px 14px;
    border-radius: 10px;
    font-size: 0.88rem;
}

/* Tabulky */
.clean-table-wrap {
    overflow-x: auto;
    border-radius: 12px;
    border: 1px solid #e5eaf2;
    margin-top: 12px;
}
table.clean-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.84rem;
    background: #ffffff;
    color: #0f172a !important;
}
table.clean-table th {
    background: #f8fafc;
    color: #475569 !important;
    font-weight: 700;
    text-align: left;
    padding: 10px 12px;
    border-bottom: 1px solid #e5eaf2;
    font-size: 0.73rem;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    white-space: nowrap;
}
table.clean-table td {
    padding: 9px 12px;
    border-bottom: 1px solid #f1f5f9;
    color: #0f172a !important;
    white-space: nowrap;
}
table.clean-table tr:last-child td { border-bottom: none; }
table.clean-table tr:hover td { background: #f8fafc; }
table.clean-table tr.highlight-row td { background: #eff6ff !important; font-weight: 700; }
</style>
""")

# ==========================================
# DATABÁZE NÁZVŮ, SEKTORŮ A KONKURENTŮ
# ==========================================
KNOWN_NAMES = {
    "NVDA": "NVIDIA Corporation", "AMD": "Advanced Micro Devices", "AVGO": "Broadcom Inc.",
    "TSM": "Taiwan Semiconductor (TSMC)", "QCOM": "Qualcomm Inc.", "MU": "Micron Technology",
    "INTC": "Intel Corporation", "ASML": "ASML Holding", "ARM": "Arm Holdings",
    "AAPL": "Apple Inc.", "MSFT": "Microsoft Corporation", "GOOGL": "Alphabet Inc.",
    "GOOG": "Alphabet Inc.", "AMZN": "Amazon.com, Inc.", "META": "Meta Platforms, Inc.",
    "TSLA": "Tesla, Inc.", "NFLX": "Netflix, Inc.", "APP": "AppLovin Corporation",
    "PLTR": "Palantir Technologies", "CRM": "Salesforce, Inc.", "NOW": "ServiceNow, Inc.",
    "TTD": "The Trade Desk", "CRWD": "CrowdStrike Holdings", "GRAB": "Grab Holdings",
    "UBER": "Uber Technologies", "LYFT": "Lyft, Inc.", "DASH": "DoorDash, Inc.",
    "SE": "Sea Limited", "LMT": "Lockheed Martin", "RTX": "RTX Corporation",
    "NOC": "Northrop Grumman", "GD": "General Dynamics", "LHX": "L3Harris Technologies",
    "GE": "GE Aerospace", "CAT": "Caterpillar Inc.", "HON": "Honeywell International",
    "ETN": "Eaton Corporation", "DE": "Deere & Company", "JPM": "JPMorgan Chase",
    "V": "Visa Inc.", "MA": "Mastercard Inc.", "LLY": "Eli Lilly and Company",
    "NVO": "Novo Nordisk", "JNJ": "Johnson & Johnson", "XOM": "Exxon Mobil",
    "CVX": "Chevron Corporation", "WMT": "Walmart Inc.", "COST": "Costco Wholesale",
}

PEER_DESCRIPTIONS = {
    "NVDA": "Lídr v AI akcelerátorech (GPU) a datových centrech (ekosystém CUDA).",
    "AMD": "Hlavní vyzyvatel v AI GPU (řada MI) a serverových procesorech EPYC.",
    "AVGO": "Zakázkové AI čipy (ASIC), síťová infrastruktura a podnikový software.",
    "TSM": "Největší světová slévárna pokročilých čipů pro Nvidii, Apple i AMD.",
    "QCOM": "Mobilní procesory Snapdragon, 5G modemy a čipy pro auta a edge AI.",
    "MU": "Klíčový výrobce pamětí HBM a DRAM pro AI servery a datová centra.",
    "LMT": "Největší světová zbrojovka (stíhačky F-35, raketové a vesmírné systémy).",
    "RTX": "Letecké motory Pratt & Whitney, radary a protivzdušná obrana Patriot.",
    "NOC": "Stealth bombardéry B-21, vesmírné a pokročilé obranné systémy.",
    "GD": "Ponorky, obrněná vozidla a soukromé tryskáče Gulfstream.",
    "LHX": "Vojenská komunikace, elektronický boj a satelitní senzory.",
    "GE": "Špičkový výrobce proudových motorů pro komerční i vojenská letadla.",
    "APP": "AI reklamní engine AXON pro mobilní aplikace a e-commerce.",
    "PLTR": "AI platformy AIP/Gotham pro obranný sektor a velké korporace.",
    "TTD": "Nezávislá platforma pro programatickou digitální a CTV reklamu.",
    "MSFT": "Cloud Azure, podnikový software Office 365 a AI řešení Copilot.",
    "CRM": "Globální lídr v podnikovém CRM softwaru a automatizaci obchodu.",
    "NOW": "Automatizace podnikových IT a pracovních procesů velkých firem.",
    "GRAB": "Super-app jihovýchodní Asie (doprava, rozvoz jídla a digitální platby).",
    "UBER": "Globální lídr v osobní přepravě (ride-hailing) a rozvozu (Uber Eats).",
    "LYFT": "Severoamerický konkurent Uberu v osobní přepravě.",
    "DASH": "Dominantní platforma pro rozvoz jídla a potravin v USA.",
    "SE": "E-commerce Shopee, digitální finance a herní divize v JV Asii.",
    "AAPL": "Prémiový ekosystém iPhone/Mac a vysoce maržové digitální služby.",
    "GOOGL": "Dominance ve vyhledávání, YouTube, Google Cloud a AI modelech.",
    "META": "Globální gigant v sociálních sítích a AI cílené reklamě.",
    "AMZN": "Světová jednička v e-commerce, cloudu AWS a digitální reklamě.",
    "TSLA": "Lídr v elektromobilech, bateriových úložištích a vývoji autonomie.",
    "CAT": "Globální jednička v těžkých stavebních a těžebních strojích.",
    "HON": "Průmyslová automatizace, letectví a energetické technologie.",
    "ETN": "Energetický management pro datová centra, průmysl a rozvodné sítě.",
    "DE": "Technologický lídr v chytré zemědělské a stavební technice.",
    "JPM": "Největší americká investiční a retailová banka.",
    "V": "Globální platební síť s extrémními maržemi a silným síťovým efektem.",
    "MA": "Druhý pilíř světového duopolu platebních sítí.",
    "LLY": "Farmaceutický lídr v lécích na obezitu (GLP-1) a cukrovku.",
    "NVO": "Dánský lídr v léčbě cukrovky a obezity (Ozempic/Wegovy).",
    "XOM": "Největší západní integrovaná ropná a plynárenská společnost.",
    "WMT": "Největší světový maloobchodní řetězec s obří logistickou škálou.",
    "COST": "Členský velkoobchod s extrémní loajalitou zákazníků.",
}

SECTOR_PROFILES = {
    "AI & Polovodiče": {"gross_m": 54.0, "op_m": 25.0, "peers": ["NVDA", "AMD", "AVGO", "TSM", "QCOM", "MU"]},
    "Zbrojní a letecký průmysl": {"gross_m": 22.0, "op_m": 11.5, "peers": ["LMT", "RTX", "NOC", "GD", "LHX", "GE"]},
    "Software, Cloud & AdTech": {"gross_m": 72.0, "op_m": 22.0, "peers": ["MSFT", "APP", "TTD", "CRM", "NOW", "PLTR"]},
    "Mobilita & Super-apps": {"gross_m": 38.0, "op_m": 9.0, "peers": ["GRAB", "UBER", "LYFT", "DASH", "SE"]},
    "Big Tech & Internet": {"gross_m": 56.0, "op_m": 27.0, "peers": ["AAPL", "MSFT", "GOOGL", "META", "AMZN"]},
    "Průmysl & Energetika": {"gross_m": 31.0, "op_m": 14.5, "peers": ["CAT", "HON", "GE", "ETN", "DE"]},
    "Finance & Platby": {"gross_m": 58.0, "op_m": 32.0, "peers": ["JPM", "V", "MA", "BAC", "GS"]},
    "Zdravotnictví & Pharma": {"gross_m": 64.0, "op_m": 21.0, "peers": ["LLY", "NVO", "JNJ", "ABBV", "UNH"]},
    "Energie & Ropa": {"gross_m": 34.0, "op_m": 15.0, "peers": ["XOM", "CVX", "COP", "SLB", "EOG"]},
    "Automobilky & EV": {"gross_m": 18.5, "op_m": 8.0, "peers": ["TSLA", "TM", "F", "GM", "RIVN"]},
    "Spotřební zboží & Retail": {"gross_m": 34.0, "op_m": 10.0, "peers": ["WMT", "COST", "KO", "PEP", "NKE"]},
}

CURATED_BUSINESS_CZ = {
    "NVDA": {
        "what": "Nvidia navrhuje nejvýkonnější grafické čipy (GPU), akcelerátory pro umělou inteligenci a síťové technologie pro datová centra. Kromě hardwaru provozuje softwarovou platformu CUDA, která je světovým standardem pro trénování i běh AI modelů.",
        "money": [
            ("Datová centra & AI", "Přes 85 % tržeb – prodej GPU (Blackwell, Hopper) a síťových prvků technologickým gigantům."),
            ("Gaming & Vizualizace", "Grafické karty GeForce RTX pro hráče, tvůrce a grafická studia."),
            ("Automotive & Robotika", "Čipy a software DRIVE / Isaac pro autonomní řízení a průmyslové roboty.")
        ]
    },
    "GRAB": {
        "what": "Grab Holdings provozuje vedoucí super-aplikaci v jihovýchodní Asii pro každodenní služby. Propojuje miliony uživatelů s řidiči, kurýry a obchodníky v 8 zemích regionu.",
        "money": [
            ("Deliveries (Rozvoz)", "Provize z rozvozu jídla, potravin a balíků (GrabFood, GrabMart) + reklama v aplikaci."),
            ("Mobility (Doprava)", "Provize z každé objednané jízdy autem či motorkou – nejziskovější segment firmy."),
            ("Financial Services", "Digitální platby (GrabPay), mikroúvěry, pojištění a digitální bankovnictví.")
        ]
    },
    "APP": {
        "what": "AppLovin vyvíjí pokročilou reklamní a analytickou softwarovou platformu poháněnou AI enginem AXON, která pomáhá vývojářům aplikací a e-commerce firmám efektivně získávat a monetizovat zákazníky.",
        "money": [
            ("Advertising / AXON AI", "Hlavní motor růstu s extrémními maržemi – výkonnostní poplatky za cílenou reklamu."),
            ("MAX Mediation & Adjust", "Nástroje pro aukce reklamního prostoru v reálném čase a měření návratnosti kampaní.")
        ]
    },
    "PLTR": {
        "what": "Palantir Technologies vytváří softwarové a AI platformy (Gotham, Foundry, AIP), které umožňují vládám, armádám i velkým firmám propojovat obrovské objemy dat a dělat rychlá operativní rozhodnutí.",
        "money": [
            ("Vládní a obranné kontrakty", "Dlouhodobé softwarové licence pro armádu USA, NATO a zpravodajské agentury."),
            ("Komerční sektor (AIP)", "Rychle rostoucí předplatné pro velké podniky nasazující AI do provozu.")
        ]
    },
    "MU": {
        "what": "Micron Technology je jedním ze tří hlavních světových výrobců paměťových čipů (DRAM, HBM a NAND flash), které jsou nepostradatelné pro AI servery, počítače i smartphony.",
        "money": [
            ("DRAM & HBM paměti", "Hlavní zdroj tržeb a zisků – vysoce propustné paměti HBM přímo pro AI akcelerátory."),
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
    if t in ["TSLA", "TM", "F", "GM", "RIVN", "LCID"] or "auto" in i:
        return "Automobilky & EV"
    if "financial" in s or "bank" in i or "credit" in i or t in ["V", "MA", "PYPL", "JPM"]:
        return "Finance & Platby"
    if "health" in s or "drug" in i or "biotech" in i or t in ["LLY", "NVO", "JNJ"]:
        return "Zdravotnictví & Pharma"
    if "energy" in s or "oil" in i or t in ["XOM", "CVX"]:
        return "Energie & Ropa"
    if "industrial" in s or t in ["CAT", "HON", "GE", "ETN", "DE"]:
        return "Průmysl & Energetika"
    return "Spotřební zboží & Retail"

# ==========================================
# POMOCNÉ FUNKCE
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

def parse_float(val):
    if val is None:
        return None
    try:
        cleaned = re.sub(r"[^0-9.\-]", "", str(val))
        return float(cleaned) if cleaned and cleaned != "-" else None
    except Exception:
        return None

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
}

# ==========================================
# EXTERNÍ ZDROJE: STOCKANALYSIS (WALL ST TARGETS) + OPENINSIDER
# ==========================================
@st.cache_data(ttl=1800)
def fetch_stockanalysis_forecast(ticker_symbol):
    """Spolehlivý zdroj Wall Street Bear (Low) / Base (Avg) / Bull (High) cílů i názvu firmy."""
    tk = ticker_symbol.split(".")[0].lower()
    url = f"https://stockanalysis.com/stocks/{tk}/forecast/"
    res = {}
    try:
        r = requests.get(url, headers=HEADERS, timeout=6)
        if r.status_code != 200:
            return res
        html = r.text

        # 1) Pokus o extrakci z vloženého JSON (SvelteKit data)
        m_low = re.search(r'(?:targetLow|low)["\']?\s*:\s*([0-9]+(?:\.[0-9]+)?)', html)
        m_avg = re.search(r'(?:targetAverage|average|mean)["\']?\s*:\s*([0-9]+(?:\.[0-9]+)?)', html)
        m_high = re.search(r'(?:targetHigh|high)["\']?\s*:\s*([0-9]+(?:\.[0-9]+)?)', html)
        m_cnt = re.search(r'analysts["\']?\s*:\s*(\d+)', html)

        if m_low and m_avg and m_high:
            lo, av, hi = float(m_low.group(1)), float(m_avg.group(1)), float(m_high.group(1))
            if 0 < lo <= av <= hi:
                res["low"] = lo
                res["mean"] = av
                res["high"] = hi
                if m_cnt:
                    res["analysts"] = int(m_cnt.group(1))

        # 2) Fallback parsování tabulky/textu na stránce
        soup = BeautifulSoup(html, "html.parser")
        h1 = soup.find("h1")
        if h1:
            txt_h1 = h1.get_text(" ", strip=True)
            m_name = re.match(r"^(.*?)\s*\([A-Z0-9.\-]+\)", txt_h1)
            if m_name:
                res["name"] = m_name.group(1).strip()

        if "mean" not in res:
            page_txt = soup.get_text(" ", strip=True)
            m_t = re.search(r"Low\s*\$([0-9,.]+).*?Average\s*\$([0-9,.]+).*?High\s*\$([0-9,.]+)", page_txt, re.I)
            if m_t:
                res["low"] = parse_float(m_t.group(1))
                res["mean"] = parse_float(m_t.group(2))
                res["high"] = parse_float(m_t.group(3))
            m_an = re.search(r"(\d+)\s+analysts?", page_txt, re.I)
            if m_an:
                res["analysts"] = int(m_an.group(1))
    except Exception:
        pass
    return res

@st.cache_data(ttl=1800)
def fetch_openinsider(ticker_symbol):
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
        tbody = table.find("tbody")
        if not tbody:
            return pd.DataFrame(), url
        rows = []
        for tr in tbody.find_all("tr"):
            cells = [td.get_text(" ", strip=True).replace("\xa0", " ") for td in tr.find_all("td")]
            if len(cells) >= 12:
                rows.append(cells[:len(headers)])
        if not rows:
            return pd.DataFrame(), url
        return pd.DataFrame(rows, columns=headers[:len(rows[0])]), url
    except Exception:
        return pd.DataFrame(), url

# ==========================================
# PARALELNÍ STAHOVÁNÍ HLAVNÍ AKCIE + KONKURENTŮ
# ==========================================
@st.cache_data(ttl=1800)
def load_stock_bundle(ticker_symbol):
    t = yf.Ticker(ticker_symbol)
    def safe(fn, default):
        try:
            r = fn()
            return r if r is not None else default
        except Exception:
            return default

    with ThreadPoolExecutor(max_workers=8) as ex:
        f_info = ex.submit(safe, lambda: t.info, {})
        f_fast = ex.submit(safe, lambda: dict(t.fast_info), {})
        f_hist = ex.submit(safe, lambda: t.history(period="1y"), pd.DataFrame())
        f_fin = ex.submit(safe, lambda: t.financials, pd.DataFrame())
        f_qfin = ex.submit(safe, lambda: t.quarterly_financials, pd.DataFrame())
        f_bs = ex.submit(safe, lambda: t.balance_sheet, pd.DataFrame())
        f_qbs = ex.submit(safe, lambda: t.quarterly_balance_sheet, pd.DataFrame())
        f_cf = ex.submit(safe, lambda: t.cashflow, pd.DataFrame())
        f_qcf = ex.submit(safe, lambda: t.quarterly_cashflow, pd.DataFrame())
        f_targets = ex.submit(safe, lambda: t.analyst_price_targets, None)
        f_recs = ex.submit(safe, lambda: t.recommendations_summary, pd.DataFrame())
        f_news = ex.submit(safe, lambda: t.news, [])
        f_yf_ins = ex.submit(safe, lambda: t.insider_transactions, pd.DataFrame())
        f_oi = ex.submit(fetch_openinsider, ticker_symbol)
        f_sa = ex.submit(fetch_stockanalysis_forecast, ticker_symbol)

        hist = f_hist.result()
        if hist is not None and not hist.empty and hist.index.tz is not None:
            hist = hist.copy()
            hist.index = hist.index.tz_localize(None)

        oi_df, oi_url = f_oi.result()
        return {
            "info": f_info.result() or {}, "fast_info": f_fast.result() or {},
            "hist": hist, "fin": f_fin.result(), "q_fin": f_qfin.result(),
            "bs": f_bs.result(), "q_bs": f_qbs.result(), "cf": f_cf.result(),
            "q_cf": f_qcf.result(), "targets": f_targets.result(),
            "recs": f_recs.result(), "news": f_news.result() or [],
            "yf_ins": f_yf_ins.result(), "oi_df": oi_df, "oi_url": oi_url,
            "sa_data": f_sa.result() or {},
            "loaded_at": datetime.now().strftime("%d.%m.%Y %H:%M")
        }

@st.cache_data(ttl=3600)
def load_peers_with_history(peer_tickers):
    """Stáhne reálné výkazy konkurentů -> přesná čísla bez N/A + meziroční vývoj marží sektoru!"""
    def fetch_peer(tk):
        try:
            obj = yf.Ticker(tk)
            try:
                fi = dict(obj.fast_info)
            except Exception:
                fi = {}
            try:
                inf = obj.info or {}
            except Exception:
                inf = {}
            try:
                p_fin = obj.financials
            except Exception:
                p_fin = pd.DataFrame()

            mcap = fi.get("marketCap") or inf.get("marketCap")
            rev_s = get_row(p_fin, ["Total Revenue", "Operating Revenue"])
            gr_s = get_row(p_fin, ["Gross Profit"])
            op_s = get_row(p_fin, ["Operating Income", "EBIT"])
            net_s = get_row(p_fin, ["Net Income", "Net Income Common Stockholders"])

            # Historické marže po jednotlivých letech pro dynamickou čáru sektoru
            gm_by_yr, om_by_yr = {}, {}
            if rev_s is not None and not rev_s.empty:
                rev_sorted = rev_s.sort_index()
                for dt, rv in rev_sorted.items():
                    if rv and rv > 0:
                        yr = str(dt.year)
                        if gr_s is not None and dt in gr_s.index and pd.notna(gr_s.loc[dt]):
                            gm_by_yr[yr] = float(gr_s.loc[dt]) / float(rv) * 100
                        if op_s is not None and dt in op_s.index and pd.notna(op_s.loc[dt]):
                            om_by_yr[yr] = float(op_s.loc[dt]) / float(rv) * 100

            # Nejnovější metriky z výkazů (spolehlivé i když t.info selže)
            rev_g = inf.get("revenueGrowth")
            if rev_g is not None:
                rev_g = round(rev_g * 100, 1)
            elif rev_s is not None and len(rev_s) >= 2:
                rs = rev_s.sort_index()
                if rs.iloc[-2] > 0:
                    rev_g = round((rs.iloc[-1] - rs.iloc[-2]) / abs(rs.iloc[-2]) * 100, 1)

            gm_latest = (round(inf["grossMargins"] * 100, 1) if inf.get("grossMargins") is not None
                         else (round(list(gm_by_yr.values())[-1], 1) if gm_by_yr else None))
            om_latest = (round(inf["operatingMargins"] * 100, 1) if inf.get("operatingMargins") is not None
                         else (round(list(om_by_yr.values())[-1], 1) if om_by_yr else None))

            pe = inf.get("forwardPE") or inf.get("trailingPE")
            if pe is None and mcap and net_s is not None and len(net_s) > 0 and float(net_s.iloc[0]) > 0:
                pe = float(mcap) / float(net_s.iloc[0])
            pe = round(pe, 1) if (pe is not None and 0 < pe < 350) else None

            name = inf.get("shortName") or KNOWN_NAMES.get(tk) or tk
            if mcap:
                return {
                    "Ticker": tk, "Název": name[:24], "MCap": float(mcap),
                    "Růst tržeb (%)": rev_g, "Hrubá marže (%)": gm_latest,
                    "Provozní marže (%)": om_latest, "P/E": pe,
                    "gm_by_yr": gm_by_yr, "om_by_yr": om_by_yr
                }
        except Exception:
            return None
        return None

    rows = []
    with ThreadPoolExecutor(max_workers=6) as ex:
        for r in ex.map(fetch_peer, peer_tickers[:6]):
            if r:
                rows.append(r)
    return rows

# ==========================================
# ANALÝZA MOATU
# ==========================================
def analyze_moat(company_name, sector_name, summary, news_items, roic, gross_m, op_m, fcf_m, sec_gm, sec_om, mcap):
    text_blob = ((summary or "") + " " + " ".join([
        (n.get("content", {}).get("title", "") if isinstance(n.get("content"), dict) else n.get("title", ""))
        for n in (news_items or [])[:8]
    ])).lower()

    sources = []
    if any(k in text_blob for k in ["ecosystem", "platform", "cuda", "network", "marketplace", "super-app", "users", "advertis"]):
        sources.append(("Síťový efekt a ekosystém", "Hodnota platformy roste s každým dalším uživatelem, vývojářem či partnerem."))
    if any(k in text_blob for k in ["software", "cloud", "enterprise", "subscription", "defense", "government", "contract", "operating system"]):
        sources.append(("Vysoké náklady přechodu", "Zákazníci mají technologii integrovanou v klíčovém provozu a přechod ke konkurenci je drahý."))
    if any(k in text_blob for k in ["patent", "proprietary", "ai ", "semiconductor", "gpu", "lithography", "pharmaceutical", "defense", "stealth"]):
        sources.append(("Technologický náskok a duševní vlastnictví", "Patenty, specializovaný vývoj nebo certifikace brání snadnému zkopírování produktu."))
    if mcap >= 50e9 and gross_m >= sec_gm:
        sources.append(("Škála a nákladová výhoda", "Obří objemy umožňují rozložit investice do R&D a infrastruktury lépe než menší konkurenti."))
    if not sources:
        sources.append(("Konkurenční prostředí bez silné bariéry", "Zákazníci mohou relativně snadno přejít k rivalovi, pokud nabídne lepší cenu."))

    score, pros, cons = 0, [], []
    if roic >= 20:
        score += 32; pros.append(f"Vysoký ROIC ({roic:.1f}%) potvrzuje mimořádnou návratnost kapitálu")
    elif roic >= 11:
        score += 18; pros.append(f"Solidní ROIC ({roic:.1f}%) nad průměrnou cenou kapitálu")
    else:
        cons.append(f"Nižší ROIC ({roic:.1f}%) zatím neprokazuje trvalou nadprůměrnou ziskovost")

    if gross_m >= sec_gm + 7:
        score += 24; pros.append(f"Hrubá marže ({gross_m:.1f}%) výrazně bije sektor ({sec_gm:.0f}%) – silná cenová síla")
    elif gross_m >= sec_gm - 3:
        score += 14; pros.append(f"Hrubá marže ({gross_m:.1f}%) drží krok se sektorem ({sec_gm:.0f}%)")
    else:
        cons.append(f"Hrubá marže ({gross_m:.1f}%) zaostává za průměrem sektoru ({sec_gm:.0f}%)")

    if op_m >= sec_om + 6 and op_m > 12:
        score += 24; pros.append(f"Provozní marže ({op_m:.1f}%) ukazuje silnou provozní páku")
    elif op_m >= 8:
        score += 12
    else:
        cons.append(f"Nízká provozní marže ({op_m:.1f}%) omezuje obranu v cenových válkách")

    if fcf_m >= 18:
        score += 20; pros.append(f"Silná tvorba hotovosti (FCF marže {fcf_m:.1f}%) financuje inovace z vlastních zdrojů")
    elif fcf_m >= 8:
        score += 10
    else:
        cons.append(f"Slabší FCF marže ({fcf_m:.1f}%) snižuje finanční polštář")

    if score >= 70:
        lvl, cz = "Wide", "Silný moat (Wide Moat)"
        verd = f"<b>Verdikt: {company_name} má SILNÝ ekonomický příkop (Wide Moat).</b> Vysoký ROIC ({roic:.1f}%) a marže výrazně nad sektorem {sector_name} dokazují, že firma dokáže dlouhodobě bránit svůj tržní podíl i ceny."
    elif score >= 42:
        lvl, cz = "Narrow", "Střední moat (Narrow Moat)"
        verd = f"<b>Verdikt: {company_name} má STŘEDNÍ ekonomický příkop (Narrow Moat).</b> V sektoru {sector_name} má jasné konkurenční výhody, ale k udržení marží ({op_m:.1f}%) musí dál silně inovovat."
    else:
        lvl, cz = "No Moat", "Slabý moat (No Moat)"
        verd = f"<b>Verdikt: {company_name} má momentálně SLABÝ ekonomický příkop (No Moat).</b> Zákazníci mohou snadno využít alternativy a čísla (ROIC {roic:.1f}%, provozní marže {op_m:.1f}%) zatím neukazují neprolomitelnou bariéru."

    return lvl, cz, sources, verd, pros, cons

# ==========================================
# HORNÍ LIŠTA
# ==========================================
c_t1, c_t2, c_t3 = st.columns([2.4, 2.2, 0.8])
with c_t1:
    render_html("<div style='font-size:1.35rem; font-weight:900; color:#0f172a; padding-top:4px; letter-spacing:-0.02em;'>📊 AlphaTerminal <span style='font-size:0.72rem; font-weight:800; background:#dbeafe; color:#1d4ed8; padding:3px 8px; border-radius:6px; vertical-align:middle; margin-left:4px;'>PRO</span></div>")
with c_t2:
    ticker_input = st.text_input(
        "Ticker", value="NVDA",
        placeholder="Zadej ticker (NVDA, APP, GRAB, PLTR, LMT, MU...)",
        label_visibility="collapsed"
    ).upper().strip()
with c_t3:
    if st.button("🔄 Obnovit", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

if not ticker_input:
    st.stop()

with st.spinner(f"Načítám aktuální data, sektorové výkazy a Wall Street cíle pro {ticker_input}..."):
    b = load_stock_bundle(ticker_input)
    info, fast_info, hist = b["info"], b["fast_info"], b["hist"]
    fin, q_fin, bs, q_bs, cf, q_cf = b["fin"], b["q_fin"], b["bs"], b["q_bs"], b["cf"], b["q_cf"]
    targets, recs, news = b["targets"], b["recs"], b["news"]
    yf_ins, oi_df, oi_url = b["yf_ins"], b["oi_df"], b["oi_url"]
    sa_data, loaded_at = b["sa_data"], b["loaded_at"]

    price = (
        fast_info.get("lastPrice") or info.get("currentPrice") or info.get("regularMarketPrice")
        or (float(hist["Close"].iloc[-1]) if (hist is not None and not hist.empty) else None)
    )
    if price is None:
        render_html(f"<div class='warn-box'>Ticker <b>{ticker_input}</b> nebyl nalezen. Zkontroluj přesný symbol (např. NVDA, APP, GRAB, LMT).</div>")
        st.stop()

# ==========================================
# ZÁKLADNÍ ČÍSLA (TTM + VÝPOČTY BEZ N/A)
# ==========================================
company_name = info.get("shortName") or info.get("longName") or sa_data.get("name") or KNOWN_NAMES.get(ticker_input) or ticker_input
sector_raw = info.get("sector") or ""
industry_raw = info.get("industry") or ""
summary_raw = info.get("longBusinessSummary") or ""
currency = fast_info.get("currency") or info.get("currency") or "USD"

sector_cz = detect_sector_profile(ticker_input, sector_raw, industry_raw, summary_raw)
sec_bm = SECTOR_PROFILES[sector_cz]

prev_close = (
    fast_info.get("previousClose") or info.get("previousClose")
    or (float(hist["Close"].iloc[-2]) if (hist is not None and len(hist) >= 2) else price)
)
day_chg = ((price - prev_close) / prev_close * 100) if prev_close else 0.0

active_bs = q_bs if (q_bs is not None and not q_bs.empty) else bs
shares = (
    fast_info.get("shares") or info.get("sharesOutstanding")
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

# Historické řady
rev_s = get_row(fin, ["Total Revenue", "Operating Revenue"])
gross_s = get_row(fin, ["Gross Profit"])
op_inc_s = get_row(fin, ["Operating Income", "EBIT"])
net_inc_s = get_row(fin, ["Net Income", "Net Income Common Stockholders"])
ocf_s = get_row(cf, ["Operating Cash Flow", "Cash Flow From Continuing Operating Activities"])
fcf_s = get_row(cf, ["Free Cash Flow"])
eps_s = get_row(fin, ["Diluted EPS", "Basic EPS"])

q_rev_s = get_row(q_fin, ["Total Revenue", "Operating Revenue"])
q_op_s = get_row(q_fin, ["Operating Income", "EBIT"])
q_net_s = get_row(q_fin, ["Net Income", "Net Income Common Stockholders"])
q_ocf_s = get_row(q_cf, ["Operating Cash Flow", "Cash Flow From Continuing Operating Activities"])
q_fcf_s = get_row(q_cf, ["Free Cash Flow"])
q_eps_s = get_row(q_fin, ["Diluted EPS", "Basic EPS"])

# OPRAVA CHYBĚJÍCÍHO EPS: dopočet z Net Income / Shares, pokud Yahoo řádek EPS vynechá
sh_hist = get_row(fin, ["Diluted Average Shares", "Basic Average Shares"])
if sh_hist is None or sh_hist.empty:
    sh_hist = get_row(bs, ["Ordinary Shares Number", "Share Issued"])
if (eps_s is None or eps_s.empty) and net_inc_s is not None and not net_inc_s.empty:
    if sh_hist is not None and not sh_hist.empty:
        al_sh = sh_hist.reindex(net_inc_s.index).ffill().bfill()
        eps_s = (net_inc_s / al_sh).replace([np.inf, -np.inf], np.nan).dropna()
    elif shares > 0:
        eps_s = (net_inc_s / shares).dropna()

q_sh_hist = get_row(q_fin, ["Diluted Average Shares", "Basic Average Shares"])
if q_sh_hist is None or q_sh_hist.empty:
    q_sh_hist = get_row(q_bs, ["Ordinary Shares Number", "Share Issued"])
if (q_eps_s is None or q_eps_s.empty) and q_net_s is not None and not q_net_s.empty:
    if q_sh_hist is not None and not q_sh_hist.empty:
        al_qsh = q_sh_hist.reindex(q_net_s.index).ffill().bfill()
        q_eps_s = (q_net_s / al_qsh).replace([np.inf, -np.inf], np.nan).dropna()
    elif shares > 0:
        q_eps_s = (q_net_s / shares).dropna()

eps_ttm = (float(q_eps_s.iloc[:4].sum()) if (q_eps_s is not None and len(q_eps_s) >= 4)
           else ((net_ttm / shares) if shares > 0 else None))

# Ziskovost a solventnost
eq_latest = get_latest(active_bs, ["Stockholders Equity", "Total Equity Gross Minority Interest"], 0.0)
ta = get_latest(active_bs, ["Total Assets"], 0.0)
tl = get_latest(active_bs, ["Total Liabilities Net Minority Interest", "Total Liab"], 0.0)
ca = get_latest(active_bs, ["Current Assets"], 0.0)
cl = get_latest(active_bs, ["Current Liabilities"], 0.0)
re_val = get_latest(active_bs, ["Retained Earnings"], 0.0)

roe = (info["returnOnEquity"] * 100) if info.get("returnOnEquity") is not None else ((net_ttm / eq_latest * 100) if eq_latest > 0 else 0.0)
gross_margin = (gross_ttm / rev_ttm * 100) if rev_ttm > 0 else 0.0
op_margin = (ebit_ttm / rev_ttm * 100) if rev_ttm > 0 else 0.0
net_margin = (net_ttm / rev_ttm * 100) if rev_ttm > 0 else 0.0
fcf_margin = (fcf_ttm / rev_ttm * 100) if rev_ttm > 0 else 0.0
invested_cap = total_debt + eq_latest - total_cash
roic = (ebit_ttm * 0.79 / invested_cap * 100) if invested_cap > 0 else 0.0

# Načtení konkurentů + jejich reálných historických marží (použijeme pro Moat, Marže i Sekci 7)
peer_list = list(dict.fromkeys([ticker_input] + sec_bm["peers"]))[:6]
peers_raw = load_peers_with_history(tuple(peer_list))
peers_df = pd.DataFrame([{k: v for k, v in r.items() if k not in ["gm_by_yr", "om_by_yr"]} for r in peers_raw])

# Dynamický sektorový průměr (z reálných dat konkurentů)
other_peers = [r for r in peers_raw if r["Ticker"] != ticker_input]
live_sec_gm = float(np.median([r["Hrubá marže (%)"] for r in other_peers if r["Hrubá marže (%)"] is not None])) if any(r["Hrubá marže (%)"] is not None for r in other_peers) else sec_bm["gross_m"]
live_sec_om = float(np.median([r["Provozní marže (%)"] for r in other_peers if r["Provozní marže (%)"] is not None])) if any(r["Provozní marže (%)"] is not None for r in other_peers) else sec_bm["op_m"]

# ==========================================
# KARTA 0: HLAVIČKA AKCIE + 52T ROZPĚTÍ (ČISTÁ HTML KARTA BEZ PŘETÉKÁNÍ)
# ==========================================
sub_name_html = f"<span style='font-weight:500; color:#64748b; font-size:1.1rem; margin-left:8px;'>{company_name}</span>" if company_name.upper() != ticker_input else ""
p_cls = "pill-green-soft" if day_chg >= 0 else "pill-red-soft"
arr = "▲" if day_chg >= 0 else "▼"
tags_html = f"<span class='pill-gray'>Sektor: {sector_cz}</span>"
if industry_raw:
    tags_html += f"<span class='pill-gray'>{industry_raw}</span>"
tags_html += f"<span class='pill-gray'>Tržní kap.: {fmt_money(mcap)}</span>"

low_52 = fast_info.get("yearLow") or info.get("fiftyTwoWeekLow") or (float(hist["Low"].min()) if (hist is not None and not hist.empty) else None)
high_52 = fast_info.get("yearHigh") or info.get("fiftyTwoWeekHigh") or (float(hist["High"].max()) if (hist is not None and not hist.empty) else None)
bar_52_html = ""
if low_52 and high_52 and high_52 > low_52:
    pos_pct = min(max((price - low_52) / (high_52 - low_52) * 100, 0), 100)
    bar_52_html = f"""
    <div style="margin-top:18px; padding-top:14px; border-top:1px solid #f1f5f9;">
        <div style="display:flex; justify-content:space-between; font-size:0.78rem; color:#64748b; font-weight:600; margin-bottom:7px;">
            <span>52T min: <b style="color:#0f172a;">${low_52:,.2f}</b></span>
            <span>Pozice v ročním rozpětí ({pos_pct:.0f}%)</span>
            <span>52T max: <b style="color:#0f172a;">${high_52:,.2f}</b></span>
        </div>
        <div style="position:relative; height:8px; background:#e2e8f0; border-radius:99px;">
            <div style="width:{pos_pct:.1f}%; height:100%; background:linear-gradient(90deg, #3b82f6, #0d9488); border-radius:99px;"></div>
            <div style="position:absolute; left:clamp(0px, calc({pos_pct:.1f}% - 7px), calc(100% - 14px)); top:-3px; width:14px; height:14px; background:#0f172a; border:2px solid #ffffff; border-radius:50%; box-shadow:0 1px 4px rgba(0,0,0,0.25);"></div>
        </div>
    </div>
    """

render_html(f"""
<div class="pro-card">
    <div style="display:flex; justify-content:space-between; align-items:flex-start; flex-wrap:wrap; gap:14px;">
        <div>
            <div style="font-size:1.7rem; font-weight:900; color:#0f172a; line-height:1.15;">{ticker_input}{sub_name_html}</div>
            <div style="margin-top:9px;">{tags_html}</div>
        </div>
        <div style="text-align:right;">
            <div style="font-size:1.95rem; font-weight:900; color:#0f172a; line-height:1.05;">${price:,.2f}</div>
            <div style="margin-top:6px;"><span class="{p_cls}">{arr} {day_chg:+.2f}% dnes</span></div>
            <div class="muted" style="font-size:0.74rem; margin-top:4px;">Aktualizováno {loaded_at} • {currency}</div>
        </div>
    </div>
    {bar_52_html}
</div>
""")

# ==========================================
# SEKCE 1: CO FIRMA DĚLÁ A JAK GENERUJE PENÍZE
# ==========================================
render_html("<div class='sec-kicker'><span class='sec-num'>1</span> PROFIL FIRMY A BYZNYS MODEL</div>")

if ticker_input in CURATED_BUSINESS_CZ:
    what_txt = CURATED_BUSINESS_CZ[ticker_input]["what"]
    money_rows = "".join([
        f"<div class='soft-row'><div style='font-weight:700; color:#0f172a; margin-bottom:2px;'>{sn}</div><div style='font-size:0.83rem; color:#475569;'>{sd}</div></div>"
        for sn, sd in CURATED_BUSINESS_CZ[ticker_input]["money"]
    ])
else:
    if summary_raw:
        sents = re.split(r'(?<=[.!?])\s+', summary_raw.strip())
        what_txt = " ".join(sents[:3])
    else:
        what_txt = f"{company_name} působí v sektoru {sector_cz} a generuje tržby ve výši {fmt_money(rev_ttm)} za posledních 12 měsíců."
    cagr_r = calc_cagr(rev_s)
    cagr_txt = f"{cagr_r:+.1f}% ročně" if cagr_r is not None else "N/A"
    money_rows = f"""
    <div class="soft-row"><div style="font-weight:700;">Tržby a hrubá marže</div><div style="font-size:0.83rem; color:#475569;">Za posledních 12 měsíců firma utržila <b>{fmt_money(rev_ttm)}</b> s hrubou marží <b>{gross_margin:.1f}%</b> (sektor: {live_sec_gm:.0f}%).</div></div>
    <div class="soft-row"><div style="font-weight:700;">Tvorba volné hotovosti (FCF)</div><div style="font-size:0.83rem; color:#475569;">Z každého dolaru tržeb firma promění <b>{fcf_margin:.1f} centů</b> ve volný peněžní tok ({fmt_money(fcf_ttm)} TTM).</div></div>
    <div class="soft-row"><div style="font-weight:700;">Růstová dynamika</div><div style="font-size:0.83rem; color:#475569;">Historické tempo růstu tržeb (CAGR): <b>{cagr_txt}</b>.</div></div>
    """

hq = ", ".join([x for x in [info.get("city"), info.get("country")] if x]) or "USA / Globální"
emps = f"{info['fullTimeEmployees']:,}".replace(",", " ") if info.get("fullTimeEmployees") else "N/A"
web = (info.get("website") or "").replace("https://", "").replace("http://", "").replace("www.", "").strip("/") or "N/A"

render_html(f"""
<div class="pro-card">
    <div class="grid-2">
        <div>
            <div class="card-title">Co dělá {company_name}</div>
            <div class="muted" style="margin-bottom:12px;">{industry_raw or sector_cz}</div>
            <p style="font-size:0.92rem; line-height:1.62; color:#1e293b; margin:0;">{what_txt}</p>
            <div style="display:flex; gap:28px; flex-wrap:wrap; margin-top:18px; padding-top:14px; border-top:1px solid #f1f5f9;">
                <div><div class="muted" style="font-size:0.74rem;">Sídlo</div><div style="font-weight:700; font-size:0.88rem;">{hq}</div></div>
                <div><div class="muted" style="font-size:0.74rem;">Zaměstnanci</div><div style="font-weight:700; font-size:0.88rem;">{emps}</div></div>
                <div><div class="muted" style="font-size:0.74rem;">Web</div><div style="font-weight:700; font-size:0.88rem;">{web}</div></div>
            </div>
        </div>
        <div class="soft-panel">
            <div class="soft-panel-title">Jak firma generuje peníze</div>
            {money_rows}
        </div>
    </div>
</div>
""")

# ==========================================
# SEKCE 2: EKONOMICKÝ PŘÍKOP (MOAT) + ZPRÁVY
# ==========================================
render_html("<div class='sec-kicker'><span class='sec-num'>2</span> EKONOMICKÝ PŘÍKOP (ECONOMIC MOAT)</div>")

m_lvl, m_cz, m_sources, m_verd, m_pros, m_cons = analyze_moat(
    company_name, sector_cz, summary_raw, news, roic, gross_margin, op_margin, fcf_margin, live_sec_gm, live_sec_om, mcap
)
p_no = "pill-moat-none" if m_lvl == "No Moat" else "pill-moat-off"
p_nar = "pill-moat-narrow" if m_lvl == "Narrow" else "pill-moat-off"
p_wid = "pill-moat-wide" if m_lvl == "Wide" else "pill-moat-off"
accent_c = "#0d9488" if m_lvl == "Wide" else ("#d97706" if m_lvl == "Narrow" else "#64748b")

src_li = "".join([f"<li style='margin-bottom:5px;'><b>{t}:</b> {d}</li>" for t, d in m_sources])
reasons_html = "".join([f"<div class='soft-row'>🟢 <span style='margin-left:5px;'>{p}</span></div>" for p in m_pros[:3]])
reasons_html += "".join([f"<div class='soft-row'>⚪ <span style='margin-left:5px; color:#475569;'>{c}</span></div>" for c in m_cons[:3]])

render_html(f"""
<div class="pro-card">
    <div class="grid-2">
        <div>
            <div class="card-title">{company_name} – {m_cz}</div>
            <div style="margin:8px 0 14px 0;">
                <span class="{p_no}">Slabý (No Moat)</span>
                <span class="{p_nar}">Střední (Narrow)</span>
                <span class="{p_wid}">Silný (Wide)</span>
            </div>
            <div style="font-size:0.76rem; font-weight:800; color:#475569; text-transform:uppercase; letter-spacing:0.04em; margin-bottom:5px;">V čem spočívá konkurenční výhoda:</div>
            <ul style="margin:0 0 14px 18px; padding:0; font-size:0.89rem; color:#1e293b; line-height:1.52;">{src_li}</ul>
            <div style="font-size:0.9rem; line-height:1.58; color:#1e293b; background:#f8fafc; padding:12px 14px; border-radius:10px; border-left:4px solid {accent_c};">{m_verd}</div>
        </div>
        <div class="soft-panel">
            <div class="soft-panel-title">Hlavní důvody hodnocení</div>
            {reasons_html}
        </div>
    </div>
</div>
""")

if news:
    with st.expander(f"📰 Aktuální zprávy o {ticker_input} (zdroj kontextu k Moatu)"):
        for item in news[:5]:
            c_obj = item.get("content", {}) if isinstance(item.get("content"), dict) else item
            title = c_obj.get("title") or item.get("title")
            pub = c_obj.get("provider", {}).get("displayName", "") if isinstance(c_obj.get("provider"), dict) else item.get("publisher", "")
            link = (c_obj.get("canonicalUrl", {}).get("url") if isinstance(c_obj.get("canonicalUrl"), dict) else None) or item.get("link") or "#"
            if title:
                st.markdown(f"- [{title}]({link}) <span style='color:#64748b;font-size:0.82rem;'>({pub})</span>", unsafe_allow_html=True)

# ==========================================
# SEKCE 3: WALL ST PRICE TARGETS (BEAR / BASE / BULL)
# ==========================================
render_html("<div class='sec-kicker'><span class='sec-num'>3</span> WALL ST PRICE TARGETS (BEAR / BASE / BULL)</div>")

t_low = info.get("targetLowPrice") or (targets.get("low") if isinstance(targets, dict) else None) or sa_data.get("low")
t_mean = info.get("targetMeanPrice") or (targets.get("mean") if isinstance(targets, dict) else None) or sa_data.get("mean")
t_high = info.get("targetHighPrice") or (targets.get("high") if isinstance(targets, dict) else None) or sa_data.get("high")
n_analysts = info.get("numberOfAnalystOpinions") or sa_data.get("analysts")
is_model_fallback = False

# Záložní modelový Bear/Base/Bull scénář, pokud by všechny externí feedy byly dočasně blokované
if not (t_low and t_mean and t_high):
    is_model_fallback = True
    hist_g = calc_cagr(rev_s)
    exp_g = float(np.clip((hist_g or 12.0) * 0.45, 5.0, 32.0)) / 100.0
    t_mean = round(price * (1 + exp_g), 2)
    t_low = round(price * max(0.75, 1 + exp_g - 0.28), 2)
    t_high = round(price * (1 + exp_g + 0.35), 2)

with st.container(border=True):
    upside = (t_mean - price) / price * 100
    lo_pct = (t_low - price) / price * 100
    hi_pct = (t_high - price) / price * 100

    if is_model_fallback:
        sub_an = "Modelový 12měsíční Bear / Base / Bull výhled z fundamentů (externí Wall St. feed dočasně nedostupný)"
    elif n_analysts:
        sub_an = f"Konsenzus {n_analysts} analytiků z Wall Street (12měsíční cílové ceny)"
    else:
        sub_an = "Konsenzus analytiků z Wall Street (StockAnalysis / Yahoo Finance)"

    render_html(f"""
    <div style="display:flex; justify-content:space-between; align-items:flex-end; flex-wrap:wrap; gap:12px; margin-bottom:14px;">
        <div>
            <div class="card-title">{ticker_input} Price Forecast (12M)</div>
            <div class="muted">{sub_an}</div>
        </div>
        <div style="display:flex; align-items:center; gap:10px;">
            <div class="big-num">${t_mean:,.2f}</div>
            <span class="{'pill-green-soft' if upside>=0 else 'pill-red-soft'}">{'↗' if upside>=0 else '↘'} {upside:+.1f}% Base</span>
        </div>
    </div>
    <div class="grid-3" style="margin-bottom:12px;">
        <div class="metric-tile" style="border-top:3px solid #dc2626;">
            <div class="metric-tile-label">🐻 Bear Case (Min)</div>
            <div class="metric-tile-val">${t_low:,.2f} <span style="font-size:0.82rem; font-weight:700; color:{'#0d9488' if lo_pct>=0 else '#dc2626'};">({lo_pct:+.0f}%)</span></div>
        </div>
        <div class="metric-tile" style="border-top:3px solid #2563eb;">
            <div class="metric-tile-label">⚖️ Base Case (Průměr)</div>
            <div class="metric-tile-val">${t_mean:,.2f} <span style="font-size:0.82rem; font-weight:700; color:{'#0d9488' if upside>=0 else '#dc2626'};">({upside:+.0f}%)</span></div>
        </div>
        <div class="metric-tile" style="border-top:3px solid #0d9488;">
            <div class="metric-tile-label">🐂 Bull Case (Max)</div>
            <div class="metric-tile-val">${t_high:,.2f} <span style="font-size:0.82rem; font-weight:700; color:{'#0d9488' if hi_pct>=0 else '#dc2626'};">({hi_pct:+.0f}%)</span></div>
        </div>
    </div>
    """)

    if hist is not None and not hist.empty:
        last_date = hist.index[-1].to_pydatetime()
        future_date = last_date + timedelta(days=365)

        fig_fc = go.Figure()
        fig_fc.add_shape(type="rect", x0=last_date, x1=future_date, y0=0, y1=1, yref="paper",
                         fillcolor="rgba(37, 99, 235, 0.04)", line_width=0, layer="below")
        fig_fc.add_shape(type="line", x0=last_date, x1=last_date, y0=0, y1=1, yref="paper",
                         line=dict(dash="dot", color="#94a3b8", width=1.5))

        fig_fc.add_trace(go.Scatter(
            x=[last_date, future_date, future_date, last_date],
            y=[price, t_high, t_low, price],
            fill="toself", fillcolor="rgba(37, 99, 235, 0.09)",
            line=dict(width=0), hoverinfo="skip", showlegend=False
        ))
        fig_fc.add_trace(go.Scatter(
            x=hist.index, y=hist["Close"], mode="lines", name="Cena",
            line=dict(color="#475569", width=1.8),
            hovertemplate="%{x|%d.%m.%Y}<br><b>$%{y:.2f}</b><extra></extra>"
        ))
        fig_fc.add_trace(go.Scatter(
            x=[last_date, future_date], y=[price, t_high], mode="lines+markers",
            line=dict(color="#0d9488", width=1.4, dash="dot"), marker=dict(size=[0, 7], color="#0d9488"), hoverinfo="skip"
        ))
        fig_fc.add_trace(go.Scatter(
            x=[last_date, future_date], y=[price, t_mean], mode="lines+markers",
            line=dict(dash="dash", color="#2563eb", width=2.5), marker=dict(size=[7, 8], color=["#0f172a", "#2563eb"]), hoverinfo="skip"
        ))
        fig_fc.add_trace(go.Scatter(
            x=[last_date, future_date], y=[price, t_low], mode="lines+markers",
            line=dict(color="#dc2626", width=1.4, dash="dot"), marker=dict(size=[0, 7], color="#dc2626"), hoverinfo="skip"
        ))

        fig_fc.add_annotation(x=future_date, y=t_high, xanchor="left", xshift=8, showarrow=False,
                              text=f"<span style='color:#64748b;font-size:11px'>Bull</span><br><b style='color:#0f172a;font-size:12px'>${t_high:,.2f}</b> <span style='color:#0d9488;font-size:11px'>({hi_pct:+.0f}%)</span>")
        fig_fc.add_annotation(x=future_date, y=t_mean, xanchor="left", xshift=8, showarrow=False,
                              text=f"<span style='color:#64748b;font-size:11px'>Base</span><br><b style='color:#0f172a;font-size:12px'>${t_mean:,.2f}</b> <span style='color:#2563eb;font-size:11px'>({upside:+.0f}%)</span>")
        fig_fc.add_annotation(x=future_date, y=t_low, xanchor="left", xshift=8, showarrow=False,
                              text=f"<span style='color:#64748b;font-size:11px'>Bear</span><br><b style='color:#0f172a;font-size:12px'>${t_low:,.2f}</b> <span style='color:{'#0d9488' if lo_pct>=0 else '#dc2626'};font-size:11px'>({lo_pct:+.0f}%)</span>")
        fig_fc.add_annotation(x=last_date, y=price, yshift=22, showarrow=True, arrowhead=2, arrowsize=0.8, arrowcolor="#0f172a",
                              bgcolor="#0f172a", borderpad=5, font=dict(color="#ffffff", size=11), text=f"<b>${price:,.2f}</b>")

        fig_fc.update_layout(
            template="plotly_white", height=310, margin=dict(l=8, r=135, t=18, b=16),
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#1e293b", family="Inter, sans-serif"), showlegend=False,
            xaxis=dict(showgrid=False, tickfont=dict(color="#64748b")),
            yaxis=dict(showgrid=True, gridcolor="#eef2f6", tickprefix="$", tickfont=dict(color="#64748b"))
        )
        st.plotly_chart(fig_fc, use_container_width=True, config=PLOT_CONFIG)

# ==========================================
# SEKCE 4: VNITŘNÍ HODNOTA (DCF) A FINANČNÍ ZDRAVÍ
# ==========================================
render_html("<div class='sec-kicker'><span class='sec-num'>4</span> VNITŘNÍ HODNOTA (DCF) A FINANČNÍ ZDRAVÍ</div>")

c_val1, c_val2 = st.columns([1.4, 1.0])
with c_val1:
    with st.container(border=True):
        render_html(f"<div class='card-title'>{ticker_input} Intrinsic Value (DCF)</div><div class='muted' style='margin-bottom:10px;'>Diskontovaný TTM volný peněžní tok (FCF) na 5 let + terminální hodnota</div>")

        hist_rev_cagr = calc_cagr(rev_s)
        est_g = info.get("revenueGrowth")
        base_g_auto = round(float(np.clip((est_g * 100 * 0.72) if est_g is not None else ((hist_rev_cagr or 14.0) * 0.6), 6.0, 25.0)) * 2) / 2
        beta = float(info.get("beta") or 1.15)
        base_wacc_auto = round(float(np.clip(7.5 + beta * 2.2, 8.5, 12.5)) * 2) / 2

        scenario = st.radio("Scénář", ["Bear Case", "Base Case", "Bull Case"], index=1, horizontal=True, label_visibility="collapsed")
        scen_map = {
            "Bear Case": {"g": max(base_g_auto * 0.6, 3.0), "wacc": min(base_wacc_auto + 1.5, 14.0), "tg": 2.5},
            "Base Case": {"g": base_g_auto, "wacc": base_wacc_auto, "tg": 3.0},
            "Bull Case": {"g": min(base_g_auto * 1.35, 35.0), "wacc": max(base_wacc_auto - 1.0, 7.5), "tg": 3.5},
        }
        with st.expander("⚙️ Upravit vstupy DCF modelu"):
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
            iv = max((pv_fcfs + term_val / ((1 + wacc) ** 5) - net_debt) / shares, 0.01)

            is_u = iv >= price
            dp = ((iv - price) / iv * 100) if is_u else ((price - iv) / iv * 100)
            b_html = f"<span class='pill-green'>Podhodnoceno o {dp:.0f}%</span>" if is_u else f"<span class='pill-red'>Nadhodnoceno o {dp:.0f}%</span>"
            max_b = max(iv, price)
            iv_w, pr_w = iv / max_b * 100, price / max_b * 100
            ov_w = min(iv_w, pr_w)

            render_html(f"""
            <div style="display:flex; justify-content:space-between; align-items:center; margin:10px 0 14px 0;">
                <div class="big-num">${iv:,.2f}</div>
                <div>{b_html}</div>
            </div>
            <div style="margin-bottom:8px; position:relative; height:32px; background:#f1f5f9; border-radius:8px; overflow:hidden;">
                <div style="width:{iv_w:.1f}%; height:100%; background:{'#5eead4' if is_u else '#64748b'};">
                    <div style="width:{(ov_w/iv_w*100) if iv_w>0 else 0:.1f}%; height:100%; background:#475569;"></div>
                </div>
                <div style="position:absolute; top:6px; left:12px; color:#fff; font-weight:700; font-size:0.8rem;">Vnitřní hodnota</div>
                <div style="position:absolute; top:6px; right:12px; color:#0f172a; font-weight:700; font-size:0.8rem;">${iv:,.2f}</div>
            </div>
            <div style="margin-bottom:14px; position:relative; height:32px; background:#f1f5f9; border-radius:8px; overflow:hidden;">
                <div style="width:{pr_w:.1f}%; height:100%; background:{'#94a3b8' if is_u else '#fca5a5'};">
                    <div style="width:{(ov_w/pr_w*100) if pr_w>0 else 0:.1f}%; height:100%; background:#94a3b8;"></div>
                </div>
                <div style="position:absolute; top:6px; left:12px; color:#fff; font-weight:700; font-size:0.8rem;">Tržní cena</div>
                <div style="position:absolute; top:6px; right:12px; color:#0f172a; font-weight:700; font-size:0.8rem;">${price:,.2f}</div>
            </div>
            <div class="grid-3">
                <div class="metric-tile"><div class="metric-tile-label">Férová cena</div><div class="metric-tile-val">${iv:,.2f}</div></div>
                <div class="metric-tile"><div class="metric-tile-label">Nákup (-15%)</div><div class="metric-tile-val" style="color:#0d9488 !important;">${iv*0.85:,.2f}</div></div>
                <div class="metric-tile"><div class="metric-tile-label">Sleva (-30%)</div><div class="metric-tile-val" style="color:#15803d !important;">${iv*0.70:,.2f}</div></div>
            </div>
            """)
        else:
            render_html("<div class='warn-box'>Firma má záporný TTM volný peněžní tok (FCF) – standardní DCF nelze spolehlivě spočítat.</div>")

with c_val2:
    prof_score = int(round(min(35, max(0, roic * 1.3)) + min(30, max(0, roe * 0.9)) + min(35, max(0, fcf_margin * 1.15))))
    int_cov = (ebit_ttm / int_exp_ttm) if int_exp_ttm > 0 else (99.0 if ebit_ttm > 0 else 0.0)
    curr_ratio = float(info.get("currentRatio") or ((ca / cl) if cl > 0 else 0.0))
    z_score = (1.2*((ca-cl)/ta) + 1.4*(re_val/ta) + 3.3*(ebit_ttm/ta) + 0.6*(mcap/tl) + 1.0*(rev_ttm/ta)) if (ta > 0 and tl > 0) else None
    solv_score = (35 if int_cov >= 10 else (22 if int_cov >= 3 else 6)) + \
                 (35 if (z_score and z_score >= 3.0) else (20 if (z_score and z_score >= 1.8) else 8)) + \
                 (30 if curr_ratio >= 1.5 else (18 if curr_ratio >= 1.0 else 6))
    sc_c = lambda sc: "#0d9488" if sc >= 70 else ("#d97706" if sc >= 45 else "#dc2626")

    pe = info.get("trailingPE") or ((mcap / net_ttm) if (mcap > 0 and net_ttm > 0) else None)
    f_pe = info.get("forwardPE")
    p_fcf = (mcap / fcf_ttm) if (mcap > 0 and fcf_ttm > 0) else None
    ev_eb = info.get("enterpriseToEbitda") or ((ev / ebitda_ttm) if (ev > 0 and ebitda_ttm > 0) else None)
    z_txt = f"{z_score:.2f}" if z_score is not None else "N/A"

    render_html(f"""
    <div class="pro-card" style="height:100%;">
        <div style="display:grid; grid-template-columns:1fr 1fr; gap:14px; margin-bottom:14px;">
            <div>
                <div style="font-size:1.7rem; font-weight:900; color:{sc_c(prof_score)}; line-height:1;">{prof_score}<span style="font-size:0.88rem; color:#64748b;">/100</span></div>
                <div style="font-size:0.72rem; font-weight:800; color:#475569; letter-spacing:0.04em; margin:4px 0 10px 0;">ZISKOVOST</div>
                <div class="check-item"><span>ROIC</span><b>{roic:.1f}%</b></div>
                <div class="check-item"><span>ROE</span><b>{roe:.1f}%</b></div>
                <div class="check-item"><span>FCF marže</span><b>{fcf_margin:.1f}%</b></div>
            </div>
            <div>
                <div style="font-size:1.7rem; font-weight:900; color:{sc_c(solv_score)}; line-height:1;">{solv_score}<span style="font-size:0.88rem; color:#64748b;">/100</span></div>
                <div style="font-size:0.72rem; font-weight:800; color:#475569; letter-spacing:0.04em; margin:4px 0 10px 0;">SOLVENTNOST</div>
                <div class="check-item"><span>Úrokové krytí</span><b>{int_cov:.1f}×</b></div>
                <div class="check-item"><span>Altman Z</span><b>{z_txt}</b></div>
                <div class="check-item"><span>Likvidita</span><b>{curr_ratio:.2f}</b></div>
            </div>
        </div>
        <div style="font-size:0.72rem; font-weight:800; color:#64748b; text-transform:uppercase; letter-spacing:0.04em; margin-bottom:7px;">Oceňovací násobky</div>
        <div class="grid-4">
            <div class="metric-tile" style="padding:9px 4px;"><div class="metric-tile-label">P/E</div><div class="metric-tile-val" style="font-size:1.02rem;">{f'{pe:.1f}×' if pe else 'N/A'}</div></div>
            <div class="metric-tile" style="padding:9px 4px;"><div class="metric-tile-label">Fwd P/E</div><div class="metric-tile-val" style="font-size:1.02rem;">{f'{f_pe:.1f}×' if f_pe else 'N/A'}</div></div>
            <div class="metric-tile" style="padding:9px 4px;"><div class="metric-tile-label">P/FCF</div><div class="metric-tile-val" style="font-size:1.02rem;">{f'{p_fcf:.1f}×' if p_fcf else 'N/A'}</div></div>
            <div class="metric-tile" style="padding:9px 4px;"><div class="metric-tile-label">EV/EBITDA</div><div class="metric-tile-val" style="font-size:1.02rem;">{f'{ev_eb:.1f}×' if ev_eb else 'N/A'}</div></div>
        </div>
    </div>
    """)

# ==========================================
# SEKCE 5: FINANČNÍ VÝKONNOST (MŘÍŽKA 3×2 – VŠECH 6 KARET)
# ==========================================
render_html("<div class='sec-kicker'><span class='sec-num'>5</span> FINANČNÍ VÝKONNOST (PŘEHLED 3×2)</div>")

freq = st.radio("Období:", ["Roční", "Kvartální", "Roční + TTM"], index=2, horizontal=True, label_visibility="collapsed")

def render_mini_fin_card(title, annual_s, quart_s, ttm_val=None, is_eps=False):
    with st.container(border=True):
        if freq == "Kvartální" and quart_s is not None and not quart_s.empty:
            s = quart_s.sort_index().tail(8)
            labels = [f"Q{(d.month-1)//3+1}'{str(d.year)[2:]}" for d in s.index]
            vals = list(s.values)
            headline = vals[-1]
            yoy = ((vals[-1] - vals[-5]) / abs(vals[-5]) * 100) if len(vals) >= 5 and vals[-5] != 0 else None
            g3 = ((vals[-1] - vals[0]) / abs(vals[0]) * 100) if len(vals) >= 4 and vals[0] > 0 and vals[-1] > 0 else None
        else:
            if annual_s is None or annual_s.empty:
                render_html(f"<div class='fin-label'>{title}</div><div class='muted' style='padding:45px 0;'>Data nejsou k dispozici</div>")
                return
            s = annual_s.sort_index()
            labels = [str(d.year) for d in s.index]
            vals = list(s.values)
            if freq == "Roční + TTM" and ttm_val is not None and ttm_val != 0:
                labels.append("TTM")
                vals.append(ttm_val)
            headline = vals[-1]
            yoy = ((vals[-1] - vals[-2]) / abs(vals[-2]) * 100) if len(vals) >= 2 and vals[-2] != 0 else None
            g3 = calc_cagr(s)

        val_str = f"${headline:.2f}" if is_eps else fmt_money(headline, short_small=True)
        yoy_html = f"<span class='{'pill-green-soft' if yoy>=0 else 'pill-red-soft'}'>{'▲' if yoy>=0 else '▼'} {yoy:+.0f}%</span>" if yoy is not None else ""

        render_html(f"""
        <div style="display:flex; justify-content:space-between; align-items:flex-start;">
            <div>
                <div class="fin-num">{val_str}</div>
                <div class="fin-label">{title}</div>
            </div>
            <div>{yoy_html}</div>
        </div>
        """)

        colors = ["#ef4444" if v < 0 else ("#38bdf8" if i == len(vals) - 1 else "#8ba3b8") for i, v in enumerate(vals)]
        hover_txt = [f"${v:.2f}" if is_eps else fmt_money(v) for v in vals]

        fig = go.Figure(go.Bar(
            x=labels, y=vals, marker_color=colors, customdata=hover_txt,
            hovertemplate="<b>%{x}</b><br>%{customdata}<extra></extra>"
        ))
        fig.update_layout(
            template="plotly_white", height=130, margin=dict(l=2, r=2, t=12, b=18),
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            xaxis=dict(type="category", showgrid=False, tickfont=dict(size=10, color="#64748b")),
            yaxis=dict(visible=False), bargap=0.35
        )
        st.plotly_chart(fig, use_container_width=True, config=PLOT_CONFIG)

        cagr_str = f"<span style='color:{'#0d9488' if g3>=0 else '#dc2626'};'>{g3:+.0f}%</span>" if g3 is not None else "–"
        yoy_str = f"<span style='color:{'#0d9488' if (yoy and yoy>=0) else '#dc2626'};'>{yoy:+.0f}%</span>" if yoy is not None else "–"
        render_html(f"<div style='margin-top:-6px;'><span class='growth-chip'>1Y {yoy_str}</span><span class='growth-chip'>CAGR {cagr_str}</span></div>")

r1c1, r1c2, r1c3 = st.columns(3)
with r1c1: render_mini_fin_card("Revenue (Tržby)", rev_s, q_rev_s, rev_ttm)
with r1c2: render_mini_fin_card("Operating Income", op_inc_s, q_op_s, ebit_ttm)
with r1c3: render_mini_fin_card("Net Income", net_inc_s, q_net_s, net_ttm)

r2c1, r2c2, r2c3 = st.columns(3)
with r2c1: render_mini_fin_card("Diluted EPS", eps_s, q_eps_s, eps_ttm, is_eps=True)
with r2c2: render_mini_fin_card("Operating Cash Flow", ocf_s, q_ocf_s, ocf_ttm)
with r2c3: render_mini_fin_card("Free Cash Flow", fcf_s, q_fcf_s, fcf_ttm)

# ==========================================
# SEKCE 6: VÝVOJ MARŽÍ VS. SKUTEČNÝ ROSTOUCÍ PRŮMĚR SEKTORU
# ==========================================
render_html("<div class='sec-kicker'><span class='sec-num'>6</span> VÝVOJ MARŽÍ V ČASE VS. PRŮMĚR SEKTORU</div>")

with st.container(border=True):
    render_html(f"<div class='card-title'>Marže {ticker_input} vs. reálný vývoj sektoru ({sector_cz})</div><div class='muted' style='margin-bottom:8px;'>Šedé čárkované křivky ukazují skutečný meziroční vývoj mediánu marží konkurentů v sektoru {sector_cz}</div>")

    if rev_s is not None and not rev_s.empty:
        rev_sorted = rev_s.sort_index()
        x_labels = [str(d.year) for d in rev_sorted.index] + ["TTM"]

        # Výpočet skutečného meziročního vývoje marží konkurentů v sektoru
        sec_gm_curve, sec_om_curve = [], []
        for idx_x, xl in enumerate(x_labels):
            if xl == "TTM":
                gm_vals = [r["Hrubá marže (%)"] for r in other_peers if r["Hrubá marže (%)"] is not None]
                om_vals = [r["Provozní marže (%)"] for r in other_peers if r["Provozní marže (%)"] is not None]
            else:
                gm_vals = [r["gm_by_yr"][xl] for r in other_peers if xl in r["gm_by_yr"]]
                om_vals = [r["om_by_yr"][xl] for r in other_peers if xl in r["om_by_yr"]]
                # Pokud u nejnovějšího fiskálního roku (např. 2026) ostatní firmy ještě rok neuzavřely, vezmeme jejich nejnovější uzavřený rok
                if len(gm_vals) < 2:
                    gm_vals = [list(r["gm_by_yr"].values())[-1] for r in other_peers if r["gm_by_yr"]]
                if len(om_vals) < 2:
                    om_vals = [list(r["om_by_yr"].values())[-1] for r in other_peers if r["om_by_yr"]]

            sec_gm_curve.append(round(float(np.median(gm_vals)), 1) if gm_vals else round(live_sec_gm, 1))
            sec_om_curve.append(round(float(np.median(om_vals)), 1) if om_vals else round(live_sec_om, 1))

        fig_m = go.Figure()

        # Dynamické šedé čárkované čáry sektoru
        fig_m.add_trace(go.Scatter(
            x=x_labels, y=sec_gm_curve, mode="lines+markers",
            name=f"Sektor ({sector_cz}) – Hrubá m.",
            line=dict(color="#94a3b8", width=2.2, dash="dash", shape="spline"),
            marker=dict(size=5, color="#94a3b8"),
            hovertemplate="Sektor – Hrubá marže (%{x}): <b>%{y:.1f}%</b><extra></extra>"
        ))
        fig_m.add_trace(go.Scatter(
            x=x_labels, y=sec_om_curve, mode="lines+markers",
            name=f"Sektor ({sector_cz}) – Provozní m.",
            line=dict(color="#64748b", width=2.0, dash="dot", shape="spline"),
            marker=dict(size=5, color="#64748b"),
            hovertemplate="Sektor – Provozní marže (%{x}): <b>%{y:.1f}%</b><extra></extra>"
        ))

        for label, s_data, ttm_m, color in [
            ("Hrubá marže", gross_s, gross_margin, "#0d9488"),
            ("Provozní marže", op_inc_s, op_margin, "#2563eb"),
            ("Čistá marže", net_inc_s, net_margin, "#7c3aed"),
            ("FCF marže", fcf_s, fcf_margin, "#f59e0b"),
        ]:
            if s_data is not None and not s_data.empty:
                aligned = s_data.reindex(rev_sorted.index)
                vals = list((aligned / rev_sorted * 100).round(1)) + [round(ttm_m, 1)]
                fig_m.add_trace(go.Scatter(
                    x=x_labels, y=vals, mode="lines+markers+text", name=label,
                    line=dict(color=color, width=3, shape="spline"),
                    marker=dict(size=7, line=dict(width=1.5, color="#ffffff")),
                    text=[f"{v:.0f}%" if pd.notna(v) else "" for v in vals],
                    textposition="top center", textfont=dict(size=10, color=color),
                    hovertemplate=f"<b>{label}</b> (%{{x}}): <b>%{{y:.1f}}%</b><extra></extra>"
                ))

        fig_m.add_hline(y=0, line_dash="solid", line_color="#cbd5e1", line_width=1)
        fig_m.update_layout(
            template="plotly_white", height=355, margin=dict(l=8, r=8, t=22, b=10),
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#1e293b", family="Inter, sans-serif"),
            xaxis=dict(type="category", showgrid=False, tickfont=dict(color="#334155", size=12)),
            yaxis=dict(showgrid=True, gridcolor="#eef2f6", ticksuffix="%", tickfont=dict(color="#334155", size=12)),
            legend=dict(orientation="h", y=-0.20, x=0.5, xanchor="center", font=dict(color="#1e293b", size=11))
        )
        st.plotly_chart(fig_m, use_container_width=True, config=PLOT_CONFIG)
    else:
        render_html("<div class='info-box'>Historická data pro výpočet marží nejsou dostupná.</div>")

# ==========================================
# SEKCE 7: KONKURENCE V SEKTORU (GRAFIKA + ČISTÁ TABULKA BEZ KÓDU)
# ==========================================
render_html("<div class='sec-kicker'><span class='sec-num'>7</span> KONKURENCE V SEKTORU (COMPETITIVE LANDSCAPE)</div>")

with st.container(border=True):
    render_html(f"<div class='card-title'>Porovnání {ticker_input} s konkurenty v sektoru {sector_cz}</div>")

    if not peers_df.empty and len(peers_df) >= 2:
        metric_choice = st.radio("Metrika:", ["Provozní marže (%)", "Hrubá marže (%)", "Růst tržeb (%)"], horizontal=True, label_visibility="collapsed")
        plot_df = peers_df.dropna(subset=[metric_choice, "MCap"]).copy()

        if not plot_df.empty:
            avg_peer = plot_df[metric_choice].mean()
            fig_p = go.Figure()
            fig_p.add_hline(
                y=avg_peer, line_dash="dash", line_color="#64748b", line_width=1.6,
                annotation_text=f"Průměr konkurentů: {avg_peer:.1f}%",
                annotation_position="top left", annotation_font=dict(color="#475569", size=11)
            )
            others = plot_df[plot_df["Ticker"] != ticker_input]
            target_r = plot_df[plot_df["Ticker"] == ticker_input]

            if not others.empty:
                fig_p.add_trace(go.Scatter(
                    x=others["MCap"], y=others[metric_choice], mode="markers+text",
                    marker=dict(size=18, color="#f8fafc", line=dict(width=2.5, color="#64748b")),
                    text=[f"<b>{r['Ticker']}</b> {r[metric_choice]:.0f}%" for _, r in others.iterrows()],
                    textposition="bottom center", textfont=dict(color="#334155", size=11),
                    customdata=others[["Název"]].values,
                    hovertemplate="<b>%{customdata[0]}</b><br>" + metric_choice + ": <b>%{y:.1f}%</b><extra></extra>"
                ))
            if not target_r.empty:
                fig_p.add_trace(go.Scatter(
                    x=target_r["MCap"], y=target_r[metric_choice], mode="markers+text",
                    marker=dict(size=24, color="#0d9488", line=dict(width=3, color="#ccfbf1")),
                    text=[f"<b>{r['Ticker']}</b> {r[metric_choice]:.0f}%" for _, r in target_r.iterrows()],
                    textposition="top center", textfont=dict(color="#0f172a", size=12),
                    hovertemplate=f"<b>{company_name}</b><br>{metric_choice}: <b>%{{y:.1f}}%</b><extra></extra>"
                ))

            fig_p.update_layout(
                template="plotly_white", height=320, margin=dict(l=8, r=18, t=24, b=18),
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                font=dict(color="#1e293b", family="Inter, sans-serif"), showlegend=False,
                xaxis=dict(type="log", title="Tržní kapitalizace (USD, větší firma →)", showgrid=True, gridcolor="#eef2f6", tickfont=dict(color="#64748b"), title_font=dict(color="#64748b", size=11)),
                yaxis=dict(title=metric_choice, ticksuffix="%", showgrid=True, gridcolor="#eef2f6", tickfont=dict(color="#64748b"), title_font=dict(color="#64748b", size=11))
            )
            st.plotly_chart(fig_p, use_container_width=True, config=PLOT_CONFIG)

        rows_list = []
        for _, r in peers_df.sort_values("MCap", ascending=False).iterrows():
            tk = r["Ticker"]
            cls = "highlight-row" if tk == ticker_input else ""
            desc = PEER_DESCRIPTIONS.get(tk, f"Konkurent v sektoru {sector_cz}.")
            rg = f"{r['Růst tržeb (%)']:+.1f}%" if pd.notna(r["Růst tržeb (%)"]) else "–"
            gm = f"{r['Hrubá marže (%)']:.1f}%" if pd.notna(r["Hrubá marže (%)"]) else "–"
            om = f"{r['Provozní marže (%)']:.1f}%" if pd.notna(r["Provozní marže (%)"]) else "–"
            pe_v = f"{r['P/E']:.1f}×" if pd.notna(r["P/E"]) else "–"
            rows_list.append(
                f"<tr class='{cls}'><td><b>{tk}</b></td><td>{r['Název']}</td><td>{fmt_money(r['MCap'])}</td>"
                f"<td>{rg}</td><td>{gm}</td><td>{om}</td><td>{pe_v}</td>"
                f"<td style='white-space:normal; min-width:230px; color:#475569;'>{desc}</td></tr>"
            )

        render_html(f"""
        <div class="clean-table-wrap">
            <table class="clean-table">
                <thead><tr><th>Ticker</th><th>Společnost</th><th>Tržní kap.</th><th>Růst tržeb</th><th>Hrubá m.</th><th>Provozní m.</th><th>P/E</th><th>Představení konkurenta</th></tr></thead>
                <tbody>{"".join(rows_list)}</tbody>
            </table>
        </div>
        """)
    else:
        render_html("<div class='info-box'>Data konkurentů v sektoru se nepodařilo načíst.</div>")

# ==========================================
# SEKCE 8: OPENINSIDER – ŽIVÉ TRANSAKCE MANAGEMENTU
# ==========================================
render_html("<div class='sec-kicker'><span class='sec-num'>8</span> INSIDER TRADING (OPENINSIDER.COM)</div>")

oi_body = ""
if oi_df is not None and not oi_df.empty:
    val_col = "Value" if "Value" in oi_df.columns else oi_df.columns[-1]
    type_col = "Trade Type" if "Trade Type" in oi_df.columns else oi_df.columns[6]
    vals_num = oi_df[val_col].apply(parse_float).fillna(0)
    is_buy = oi_df[type_col].astype(str).str.contains("Purchase", case=False, na=False)
    is_sell = oi_df[type_col].astype(str).str.contains("Sale", case=False, na=False)
    buy_sum, sell_sum = vals_num[is_buy].abs().sum(), vals_num[is_sell].abs().sum()
    buy_cnt, sell_cnt = int(is_buy.sum()), int(is_sell.sum())
    sig_txt = "Býčí (Nákupy)" if buy_cnt > 0 and buy_sum >= sell_sum else ("Smíšené" if buy_cnt > 0 else "Pouze prodeje")
    sig_col = "#0d9488" if "Býčí" in sig_txt else ("#d97706" if "Smíšené" in sig_txt else "#475569")

    keep_cols = [c for c in ["Trade Date", "Insider Name", "Title", "Trade Type", "Price", "Qty", "ΔOwn", "Value"] if c in oi_df.columns]
    disp_oi = oi_df[keep_cols].head(15)
    th_h = "".join([f"<th>{c}</th>" for c in disp_oi.columns])
    tr_list = []
    for _, row in disp_oi.iterrows():
        tds = []
        for col in disp_oi.columns:
            v = str(row[col])
            if col == "Trade Type":
                cls_p = "pill-green-soft" if "Purchase" in v else ("pill-red-soft" if "Sale" in v else "pill-gray")
                tds.append(f"<td><span class='{cls_p}'>{v}</span></td>")
            elif col == "Value":
                tds.append(f"<td style='font-weight:700; color:{'#0d9488' if v.startswith('+') else '#dc2626'};'>{v}</td>")
            else:
                tds.append(f"<td>{v}</td>")
        tr_list.append("<tr>" + "".join(tds) + "</tr>")

    oi_body = f"""
    <div class="grid-3" style="margin:14px 0 6px 0;">
        <div class="metric-tile"><div class="metric-tile-label">Nákupy insiderů ({buy_cnt}×)</div><div class="metric-tile-val" style="color:#0d9488 !important;">{fmt_money(buy_sum)}</div></div>
        <div class="metric-tile"><div class="metric-tile-label">Prodeje insiderů ({sell_cnt}×)</div><div class="metric-tile-val" style="color:#dc2626 !important;">{fmt_money(sell_sum)}</div></div>
        <div class="metric-tile"><div class="metric-tile-label">Signál (2 roky)</div><div class="metric-tile-val" style="color:{sig_col} !important; font-size:1.05rem;">{sig_txt}</div></div>
    </div>
    <div class="clean-table-wrap"><table class="clean-table"><thead><tr>{th_h}</tr></thead><tbody>{"".join(tr_list)}</tbody></table></div>
    """
elif yf_ins is not None and not yf_ins.empty:
    sc = [c for c in ["Start Date", "Insider", "Position", "Transaction", "Shares", "Value"] if c in yf_ins.columns]
    dyf = yf_ins[sc].head(12) if sc else yf_ins.head(12)
    th_h = "".join([f"<th>{c}</th>" for c in dyf.columns])
    tr_h = "".join(["<tr>" + "".join([f"<td>{row[c]}</td>" for c in dyf.columns]) + "</tr>" for _, row in dyf.iterrows()])
    oi_body = f"<div class='info-box' style='margin-top:10px;'>OpenInsider nemá záznamy (často u neamerických firem) – zobrazuji záložní data z Yahoo Finance.</div><div class='clean-table-wrap'><table class='clean-table'><thead><tr>{th_h}</tr></thead><tbody>{tr_h}</tbody></table></div>"
else:
    oi_body = "<div class='info-box' style='margin-top:12px;'>Pro tento ticker nebyly na OpenInsider.com nalezeny nedávné SEC Form 4 transakce (u zahraničních ADR akcií typu GRAB se v USA standardně nepodávají).</div>"

render_html(f"""
<div class="pro-card">
    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
        <div>
            <div class="card-title">Transakce managementu – {ticker_input}</div>
            <div class="muted">Přímé stažení SEC Form 4 hlášení z OpenInsider.com (nákupy = P, prodeje = S)</div>
        </div>
        <a href="{oi_url}" target="_blank" style="text-decoration:none; background:#f1f5f9; color:#1d4ed8; padding:7px 13px; border-radius:8px; font-weight:700; font-size:0.82rem; border:1px solid #cbd5e1;">Otevřít OpenInsider ↗</a>
    </div>
    {oi_body}
</div>
<div class="muted" style="text-align:center; padding:10px 0 20px 0;">AlphaTerminal PRO • Data: Yahoo Finance, StockAnalysis, OpenInsider • Vzdělávací a analytický nástroj, nikoliv investiční doporučení.</div>
""")
