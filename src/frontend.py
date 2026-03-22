import os
import json
from datetime import datetime
import streamlit as st
import requests
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
import numpy as np
from dotenv import load_dotenv

load_dotenv()
API_URL = os.getenv("API_URL", "http://localhost:7860")

st.set_page_config(page_title="FedSignal", page_icon="📡", layout="wide")

# ── Font constants (single source of truth) ────────────────────────────────────
FONT_SANS  = "'IBM Plex Sans', -apple-system, sans-serif"
FONT_MONO  = "'JetBrains Mono', 'Courier New', monospace"
MPL_SANS   = "DejaVu Sans"       # matplotlib fallback for IBM Plex Sans
MPL_MONO   = "DejaVu Sans Mono"  # matplotlib fallback for JetBrains Mono

plt.rcParams.update({
    "font.family":      "monospace",
    "font.monospace":   [MPL_MONO, "Courier New", "monospace"],
    "font.sans-serif":  [MPL_SANS, "DejaVu Sans", "sans-serif"],
    "axes.unicode_minus": False,
})

COUNTRY_FILES = {
    "Australia": "australia_statements.json",
    "Pakistan":  "pakistan_statements.json",
    "UK":        "united_kingdom_statements.json",
    "US":        "united_states_statements.json",
}

MONTH_ORDER = ["January","February","March","April","May","June",
               "July","August","September","October","November","December"]

@st.cache_data
def load_all_statements():
    data = {}
    base = os.path.dirname(__file__)
    for country, fname in COUNTRY_FILES.items():
        path = os.path.join(base, fname)
        try:
            with open(path) as f:
                d = json.load(f)
            nested = {}
            for date_str, text in d["statements"].items():
                try:
                    dt = datetime.strptime(date_str[:10], "%Y-%m-%d")
                    yr = str(dt.year)
                    mo = dt.strftime("%B")
                    nested.setdefault(yr, {})[mo] = text
                except Exception:
                    pass
            data[country] = nested
        except Exception:
            data[country] = {}
    return data

STATEMENTS = load_all_statements()

# ── Global styles ──────────────────────────────────────────────────────────────
st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500;600;700&display=swap');
html, body, [class*="css"], .stMarkdown, .stTextArea textarea,
.stSelectbox, .stNumberInput, .stButton, p, span, div {{
    font-family: {FONT_SANS} !important;
}}
code, pre, .mono {{ font-family: {FONT_MONO} !important; }}
#MainMenu, footer, header {{ visibility: hidden; }}
.block-container {{ padding-top: 0rem !important; max-width: 1080px; }}
button[data-testid="StyledFullScreenButton"] {{ display: none !important; }}
</style>
""", unsafe_allow_html=True)

SAMPLES = {
    "Jan 2026 (Hold)": {
        "text": "Available indicators suggest that economic activity has been expanding at a solid pace. Job gains have remained low, and the unemployment rate has shown some signs of stabilization. Inflation remains somewhat elevated. The Committee seeks to achieve maximum employment and inflation at the rate of 2 percent over the longer run. Uncertainty about the economic outlook remains elevated. The Committee is attentive to the risks to both sides of its dual mandate. In support of its goals, the Committee decided to maintain the target range for the federal funds rate at 3-1/2 to 3-3/4 percent. In considering the extent and timing of additional adjustments to the target range for the federal funds rate, the Committee will carefully assess incoming data, the evolving outlook, and the balance of risks. The Committee is strongly committed to supporting maximum employment and returning inflation to its 2 percent objective. In assessing the appropriate stance of monetary policy, the Committee will continue to monitor the implications of incoming information for the economic outlook. The Committee would be prepared to adjust the stance of monetary policy as appropriate if risks emerge that could impede the attainment of the Committee's goals. The Committee's assessments will take into account a wide range of information, including readings on labor market conditions, inflation pressures and inflation expectations, and financial and international developments.",
        "country": "US",
    },
    "Jan 2022 (Pre-Hike)": {
        "text": "Indicators of economic activity and employment have continued to strengthen. The sectors most adversely affected by the pandemic have improved in recent months but are being affected by the recent sharp rise in COVID-19 cases. Job gains have been solid in recent months, and the unemployment rate has declined substantially. Supply and demand imbalances related to the pandemic and the reopening of the economy have continued to contribute to elevated levels of inflation. Overall financial conditions remain accommodative, in part reflecting policy measures to support the economy and the flow of credit to U.S. households and businesses. The path of the economy continues to depend on the course of the virus. Progress on vaccinations and an easing of supply constraints are expected to support continued gains in economic activity and employment as well as a reduction in inflation. Risks to the economic outlook remain, including from new variants of the virus. The Committee seeks to achieve maximum employment and inflation at the rate of 2 percent over the longer run. In support of these goals, the Committee decided to keep the target range for the federal funds rate at 0 to 1/4 percent. With inflation well above 2 percent and a strong labor market, the Committee expects it will soon be appropriate to raise the target range for the federal funds rate. The Committee decided to continue to reduce the monthly pace of its net asset purchases, bringing them to an end in early March. The Federal Reserve's ongoing purchases and holdings of securities will continue to foster smooth market functioning and accommodative financial conditions, thereby supporting the flow of credit to households and businesses.",
        "country": "US",
    },
    "Sep 2024 (First Cut)": {
        "text": "Recent indicators suggest that economic activity has continued to expand at a solid pace. Job gains have slowed, and the unemployment rate has moved up but remains low. Inflation has made further progress toward the Committee's 2 percent objective but remains somewhat elevated. The Committee seeks to achieve maximum employment and inflation at the rate of 2 percent over the longer run. The Committee has gained greater confidence that inflation is moving sustainably toward 2 percent, and judges that the risks to achieving its employment and inflation goals are roughly in balance. The economic outlook is uncertain, and the Committee is attentive to the risks to both sides of its dual mandate. In light of the progress on inflation and the balance of risks, the Committee decided to lower the target range for the federal funds rate by 1/2 percentage point to 4-3/4 to 5 percent. In considering additional adjustments to the target range for the federal funds rate, the Committee will carefully assess incoming data, the evolving outlook, and the balance of risks. The Committee will continue reducing its holdings of Treasury securities and agency debt and agency mortgage-backed securities. The Committee is strongly committed to supporting maximum employment and returning inflation to its 2 percent objective.",
        "country": "US",
    },
}


# ── Centralised colour palette ─────────────────────────────────────────────────
C = {
    "hawkish":   "#DC2626",
    "lean_hawk": "#F87171",
    "neutral":   "#6B7280",
    "lean_dove": "#60A5FA",
    "dovish":    "#2563EB",
    "rising":    "#DC2626",
    "falling":   "#2563EB",
    "text":      "#E0E0E0",
    "subtext":   "#9CA3AF",
    "muted":     "#4B5563",
    "bg":        "#0a0a1a",
    "card":      "#111128",
    "border":    "rgba(255,255,255,0.07)",
}


def get_tag(score):
    if score >= 0.7:   return "HAWKISH",   C["hawkish"],   "▲"
    if score >= 0.55:  return "Lean Hawk", C["lean_hawk"], "△"
    if score <= 0.3:   return "DOVISH",    C["dovish"],    "▼"
    if score <= 0.45:  return "Lean Dove", C["lean_dove"], "▽"
    return "Neutral", C["neutral"], "—"


def draw_gauge(score):
    fig, ax = plt.subplots(figsize=(5, 3))
    fig.patch.set_facecolor(C["bg"])
    ax.set_facecolor(C["bg"])
    ax.set_xlim(-1.4, 1.4)
    ax.set_ylim(-0.35, 1.25)
    ax.set_aspect("equal")
    ax.axis("off")

    n = 150
    for i in range(n):
        t  = i / n
        a0 = np.pi * (1 - t)
        a1 = np.pi * (1 - (i + 1) / n)
        ro, ri = 1.0, 0.70
        xs = [ro*np.cos(a0), ri*np.cos(a0), ri*np.cos(a1), ro*np.cos(a1)]
        ys = [ro*np.sin(a0), ri*np.sin(a0), ri*np.sin(a1), ro*np.sin(a1)]
        t2 = t * 2 if t < 0.5 else (t - 0.5) * 2
        if t < 0.5:
            c = (37/255 + (107-37)/255*t2, 99/255 + (114-99)/255*t2, 235/255 + (128-235)/255*t2)
        else:
            c = (107/255 + (220-107)/255*t2, 114/255 + (38-114)/255*t2, 128/255 + (38-128)/255*t2)
        ax.fill(xs, ys, color=c)

    angle = np.pi * (1 - score)
    nx, ny = 0.60 * np.cos(angle), 0.60 * np.sin(angle)
    ax.annotate("", xy=(nx, ny), xytext=(0, 0),
                arrowprops=dict(arrowstyle="-|>", color="white", lw=2.5, mutation_scale=16))
    ax.plot(0, 0, "o", color="white", markersize=8, zorder=6)

    label, color_hex, _ = get_tag(score)
    ax.text(0, 0.38, label, color=color_hex, fontsize=12, fontfamily=MPL_MONO,
            fontweight="bold", ha="center", va="center",
            bbox=dict(boxstyle="round,pad=0.2", facecolor=C["bg"], edgecolor="none", alpha=0.85))
    ax.text(0, 0.18, f"{score:.3f}", color="#D1D5DB", fontsize=9,
            fontfamily=MPL_MONO, ha="center", va="center",
            bbox=dict(boxstyle="round,pad=0.15", facecolor=C["bg"], edgecolor="none", alpha=0.85))
    ax.text(-1.3, -0.25, "DOVE", color=C["dovish"], fontsize=9,
            fontfamily=MPL_MONO, fontweight="bold", ha="left")
    ax.text(1.3, -0.25, "HAWK", color=C["hawkish"], fontsize=9,
            fontfamily=MPL_MONO, fontweight="bold", ha="right")
    plt.tight_layout(pad=0)
    return fig


def draw_forecast_bar(pred):
    change, lower, upper = pred["change"], pred["lower"], pred["upper"]
    dir_color = C["rising"] if change > 0 else C["falling"]

    # Convert to basis points for the axis
    c_bps, l_bps, u_bps = change * 100, lower * 100, upper * 100
    pad  = max(abs(u_bps - l_bps) * 0.6, 20)
    vmin = min(l_bps, 0) - pad
    vmax = max(u_bps, 0) + pad
    span = vmax - vmin

    fig, ax = plt.subplots(figsize=(9, 2.0))
    fig.patch.set_facecolor(C["card"])
    ax.set_facecolor(C["card"])

    BAR_Y, BAR_H = 0.0, 0.20

    ax.barh(BAR_Y, span,             left=vmin,  height=BAR_H, color="#1a1a30",  zorder=1)
    ax.barh(BAR_Y, u_bps - l_bps,   left=l_bps, height=BAR_H, color=dir_color,  alpha=0.18, zorder=2)
    ax.axvline(l_bps,  color=dir_color, lw=1.0, alpha=0.4, ls="--", zorder=3)
    ax.axvline(u_bps,  color=dir_color, lw=1.0, alpha=0.4, ls="--", zorder=3)
    ax.axvline(0,      color=C["text"],  lw=2.5, zorder=4)
    ax.axvline(c_bps,  color=dir_color,  lw=3.5, zorder=5)

    label_y = BAR_H / 2 + 0.12
    off = span * 0.012
    sign = "+" if c_bps >= 0 else ""

    if c_bps >= 0:
        ax.text(-off, label_y, "Baseline\n0 bps",
                ha="right", va="bottom", fontsize=8.5,
                color=C["text"], fontfamily=MPL_MONO)
        ax.text(c_bps + off, label_y, f"Est.\n{sign}{c_bps:.0f} bps",
                ha="left", va="bottom", fontsize=8.5,
                color=dir_color, fontfamily=MPL_MONO, fontweight="bold")
    else:
        ax.text(off, label_y, "Baseline\n0 bps",
                ha="left", va="bottom", fontsize=8.5,
                color=C["text"], fontfamily=MPL_MONO)
        ax.text(c_bps - off, label_y, f"Est.\n{c_bps:.0f} bps",
                ha="right", va="bottom", fontsize=8.5,
                color=dir_color, fontfamily=MPL_MONO, fontweight="bold")

    ax.set_xlim(vmin, vmax)
    ax.set_ylim(-0.40, 0.60)
    ax.set_yticks([])
    ax.tick_params(colors=C["muted"], labelsize=8.5, which="both")
    for sp in ax.spines.values():
        sp.set_edgecolor("#1a1a30")
    for lbl in ax.get_xticklabels():
        lbl.set_fontfamily(MPL_MONO)
        lbl.set_color(C["muted"])
    ax.set_xlabel("basis points (60-day change)", fontsize=8, color=C["muted"],
                  fontfamily=MPL_MONO)
    plt.tight_layout(pad=0.4)
    return fig


def sentence_table_html(scored):
    max_dev = max((abs(s["score"] - 0.5) for s in scored), default=0.01)
    rows = ""
    for i, s in enumerate(scored):
        lbl, col, icon = get_tag(s["score"])
        dev   = s["score"] - 0.5
        bar_w = int(abs(dev) / max_dev * 100)
        border = "border-bottom:1px solid rgba(255,255,255,0.04);" if i < len(scored) - 1 else ""

        if dev > 0:
            bar = f"""<div style="display:flex;align-items:center;width:110px;height:7px">
                        <div style="flex:1"></div>
                        <div style="width:2px;height:11px;background:#374151;flex-shrink:0"></div>
                        <div style="flex:1"><div style="width:{bar_w}%;height:7px;background:{col};border-radius:0 3px 3px 0;min-width:2px"></div></div>
                      </div>"""
        else:
            bar = f"""<div style="display:flex;align-items:center;width:110px;height:7px">
                        <div style="flex:1;display:flex;justify-content:flex-end"><div style="width:{bar_w}%;height:7px;background:{col};border-radius:3px 0 0 3px;min-width:2px"></div></div>
                        <div style="width:2px;height:11px;background:#374151;flex-shrink:0"></div>
                        <div style="flex:1"></div>
                      </div>"""

        rows += f"""
        <div style="padding:11px 18px;display:grid;grid-template-columns:108px 120px 1fr;
                    gap:14px;align-items:center;{border}cursor:default">
            <span style="font-size:10.5px;font-weight:600;font-family:'JetBrains Mono',monospace;
                         color:{col};background:rgba(255,255,255,0.03);border:1px solid {col}35;
                         padding:3px 8px;border-radius:4px;display:inline-block;white-space:nowrap">
                {icon} {lbl}</span>
            {bar}
            <span style="font-size:13px;line-height:1.65;color:#D1D5DB;
                         font-family:'IBM Plex Sans',sans-serif">{s['text']}.</span>
        </div>"""

    return f"""<div style="background:#0d0d1f;border:1px solid rgba(255,255,255,0.07);border-radius:12px;overflow:hidden">
  <div style="padding:13px 18px;border-bottom:1px solid rgba(255,255,255,0.07);
              display:flex;justify-content:space-between;align-items:center">
    <span style="font-size:10px;color:#6B7280;text-transform:uppercase;letter-spacing:1.2px;
                 font-family:'JetBrains Mono',monospace">Sentence-Level Analysis</span>
    <div style="display:flex;align-items:center;gap:10px;font-size:10px;
                font-family:'JetBrains Mono',monospace;color:#4B5563">
      <span>← DOVE</span>
      <div style="width:55px;height:3px;border-radius:2px;
                  background:linear-gradient(to right,{C['dovish']},{C['neutral']},{C['hawkish']})"></div>
      <span>HAWK →</span>
    </div>
  </div>
  {rows}
</div>"""


# ── Header ─────────────────────────────────────────────────────────────────────
st.markdown(f"""
<div style="display:flex;align-items:center;justify-content:space-between;
            padding:18px 0 20px;border-bottom:1px solid {C['border']};margin-bottom:24px">
  <div style="display:flex;align-items:center;gap:14px">
    <div style="width:40px;height:40px;border-radius:10px;flex-shrink:0;
                background:linear-gradient(135deg,{C['hawkish']},{C['dovish']});
                display:flex;align-items:center;justify-content:center;
                font-size:20px;font-weight:700;color:white;font-family:{FONT_MONO}">F</div>
    <div>
      <div style="font-size:21px;font-weight:700;letter-spacing:-0.5px;color:white;
                  line-height:1.1;font-family:{FONT_SANS}">FedSignal</div>
      <div style="font-size:11px;color:#6B7280;letter-spacing:1px;text-transform:uppercase;
                  font-family:{FONT_MONO}">Statement Analyzer &amp; Yield Predictor</div>
    </div>
  </div>
</div>
""", unsafe_allow_html=True)

# ── Country (single, top-level) ────────────────────────────────────────────────
country_options = list(STATEMENTS.keys())
default_country = st.session_state.get("fed_country", "US")
country_idx     = country_options.index(default_country) if default_country in country_options else 0
country = st.selectbox("Country", country_options, index=country_idx)
if country != st.session_state.get("fed_country"):
    st.session_state["fed_country"] = country

st.markdown(f"<hr style='border:none;border-top:1px solid {C['border']};margin:14px 0'>",
            unsafe_allow_html=True)

# ── Historical statement loader ────────────────────────────────────────────────
st.markdown(f"<div style='font-size:10px;color:#6B7280;text-transform:uppercase;letter-spacing:1.2px;font-family:{FONT_MONO};margin-bottom:10px'>Load Historical Statement</div>", unsafe_allow_html=True)

hc1, hc2, hc3 = st.columns([2, 2, 1])

years = sorted(STATEMENTS.get(country, {}).keys(), reverse=True)
with hc1:
    hist_year = st.selectbox("Year", years if years else ["—"],
                             key="hist_year", label_visibility="collapsed")

months_avail = []
if hist_year and hist_year != "—":
    months_avail = sorted(
        STATEMENTS[country].get(hist_year, {}).keys(),
        key=lambda m: MONTH_ORDER.index(m) if m in MONTH_ORDER else 99,
        reverse=True,
    )
with hc2:
    hist_month = st.selectbox("Month", months_avail if months_avail else ["—"],
                              key="hist_month", label_visibility="collapsed")

with hc3:
    load_hist = st.button("Load →", use_container_width=True)

if load_hist and hist_month and hist_month != "—":
    st.session_state["fed_statement"] = STATEMENTS[country][hist_year][hist_month]
    st.rerun()

st.markdown(f"<hr style='border:none;border-top:1px solid {C['border']};margin:14px 0'>",
            unsafe_allow_html=True)

# ── Sample buttons ─────────────────────────────────────────────────────────────
st.markdown(f"<div style='font-size:10px;color:#6B7280;text-transform:uppercase;letter-spacing:1.2px;font-family:{FONT_MONO};margin-bottom:8px'>Load Sample Statement</div>", unsafe_allow_html=True)
s_cols = st.columns(len(SAMPLES))
for i, (name, data) in enumerate(SAMPLES.items()):
    if s_cols[i].button(name, key=f"sample_{i}", use_container_width=True):
        st.session_state["fed_statement"] = data["text"]
        st.session_state["fed_country"]   = data["country"]
        st.rerun()

st.markdown(f"<hr style='border:none;border-top:1px solid {C['border']};margin:14px 0'>",
            unsafe_allow_html=True)

statement = st.text_area(
    "Statement",
    value=st.session_state.get("fed_statement", ""),
    height=165,
    placeholder="Paste a central bank statement here...",
)

analyze_clicked = st.button("Analyze & Predict →", type="primary", use_container_width=True)

st.write("")

# ── Results ────────────────────────────────────────────────────────────────────
if analyze_clicked:
    with st.spinner("Analyzing statement..."):
        try:
            resp = requests.post(
                f"{API_URL}/analyze",
                json={"country": country, "statement": statement},
                timeout=120,
            )
            resp.raise_for_status()
            r = resp.json()

            avg    = r["avg_score"]
            scored = r["scored_sentences"]
            total  = r["total_sentences"]
            hawk_n = r["hawk_count"]
            dove_n = r["dove_count"]
            neut_n = r["neutral_count"]
            pred   = r.get("prediction")

            # ── Yield Forecast ────────────────────────────────────────────────
            if pred:
                arr     = "↑" if pred["direction"] == "RISING" else "↓"
                chg_bps = int(pred["change"] * 100)
                low_bps = int(pred["lower"]  * 100)
                hi_bps  = int(pred["upper"]  * 100)
                sign    = "+" if chg_bps >= 0 else ""

                st.markdown(f"<div style='font-size:16px;font-weight:700;color:white;font-family:{FONT_SANS};margin-bottom:12px'>60-Day Yield Forecast</div>", unsafe_allow_html=True)
                f1, f2 = st.columns(2)
                f1.metric("Direction",        f"{arr} {pred['direction']}")
                f2.metric("Predicted Change", f"{sign}{chg_bps} bps")

                st.pyplot(draw_forecast_bar(pred), use_container_width=True)

                e1, e2, e3 = st.columns(3)
                e1.metric("Low Estimate",   f"{low_bps} bps")
                e2.metric("Point Estimate", f"{sign}{chg_bps} bps")
                e3.metric("High Estimate",  f"{'+' if hi_bps >= 0 else ''}{hi_bps} bps")

            st.write("")

            # ── Tone + Breakdown ──────────────────────────────────────────────
            st.markdown(f"<div style='font-size:16px;font-weight:700;color:white;font-family:{FONT_SANS};margin-bottom:12px'>Overall Tone</div>", unsafe_allow_html=True)
            gc, bc = st.columns(2)

            with gc:
                st.pyplot(draw_gauge(avg), use_container_width=True)

            with bc:
                st.markdown(f"<div style='font-size:12px;font-weight:600;color:{C['subtext']};font-family:{FONT_MONO};text-transform:uppercase;letter-spacing:1px;margin-bottom:14px'>Sentence Breakdown</div>", unsafe_allow_html=True)
                for lbl, cnt, col in [("Hawkish", hawk_n, C["hawkish"]),
                                      ("Neutral",  neut_n, C["neutral"]),
                                      ("Dovish",   dove_n, C["dovish"])]:
                    pct = int(cnt / total * 100) if total else 0
                    st.markdown(f"""
                    <div style="margin-bottom:14px">
                      <div style="display:flex;justify-content:space-between;margin-bottom:5px">
                        <span style="color:{col};font-family:{FONT_MONO};font-size:12px;font-weight:600">{lbl}</span>
                        <span style="color:{C['subtext']};font-family:{FONT_MONO};font-size:12px">{cnt}/{total}</span>
                      </div>
                      <div style="height:6px;background:rgba(255,255,255,0.06);border-radius:3px">
                        <div style="height:100%;width:{pct}%;background:{col};border-radius:3px"></div>
                      </div>
                    </div>
                    """, unsafe_allow_html=True)
                st.metric("Sentences Analyzed", total)

            st.write("")

            # ── Sentence table ────────────────────────────────────────────────
            st.markdown(f"<div style='font-size:16px;font-weight:700;color:white;font-family:{FONT_SANS};margin-bottom:12px'>Sentence-Level Analysis</div>", unsafe_allow_html=True)
            st.html(sentence_table_html(scored))

        except requests.exceptions.ConnectionError:
            st.error("Could not connect to the API. Make sure the server is running.")
        except requests.exceptions.Timeout:
            st.error("Request timed out — the model may still be loading. Try again in a moment.")
        except Exception as e:
            st.error(f"Error: {e}")
