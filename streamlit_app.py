# streamlit_app.py  —  run met:  streamlit run streamlit_app.py
import math
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Transparent Insurance Market", layout="wide", page_icon="📊")

# ---------- CSS (header niet afknippen) ----------
st.markdown("""
<style>
.block-container { padding-top: 1.4rem; padding-bottom: 2rem; padding-right: 2rem; }
[data-testid="stDataFrame"] th {
    white-space: pre-line !important;
    line-height: 1.25 !important;
    overflow: visible !important;
    padding-top: 6px !important;
}
</style>
""", unsafe_allow_html=True)

# ---------- NL-opmaak ----------
def nl_eur(x):
    if pd.isna(x): return "—"
    s = f"{x:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"€ {s}"

def nl_pct(x):
    if pd.isna(x): return "—"
    return f"{x:,.1f}".replace(",", "X").replace(".", ",").replace("X", ".") + "%"

def nl_int(x):
    if pd.isna(x): return "—"
    return f"{int(round(x)):,}".replace(",", ".")

def nl_num(v):
    """NL-getalnotatie voor de y-as: punt duizendtal, komma decimaal."""
    if abs(v - round(v)) < 1e-9:
        s = f"{int(round(v)):,}"
    else:
        s = f"{v:,.1f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")

def nice_ticks(vmin, vmax, n=6):
    """'Mooie' tickwaarden tussen vmin en vmax (0-basis)."""
    vmin = min(0, vmin); vmax = max(0, vmax)
    if vmax == vmin: vmax = vmin + 1
    span = vmax - vmin
    raw = span / max(n - 1, 1)
    mag = 10 ** math.floor(math.log10(raw))
    for m in (1, 2, 2.5, 5, 10):
        step = m * mag
        if raw <= step: break
    start = math.floor(vmin / step) * step
    end = math.ceil(vmax / step) * step
    ticks, v = [], start
    while v <= end + step * 0.5:
        ticks.append(round(v, 10)); v += step
    return ticks

# ---------- Simulatie ----------
def simulate(N, P, s, b, t, Sn, Sb, opslagen):
    opslagen = np.asarray(opslagen, dtype=float)
    rng_n = np.random.default_rng(Sn)
    premies_ruw = np.maximum(rng_n.normal(P, s, size=(t, N)), 0.0)
    premies_aangeboden = premies_ruw * (1.0 + opslagen)
    rng_b = np.random.default_rng(Sb)
    keuzes = np.empty(t, dtype=int)
    for j in range(t):
        top_b = np.argsort(premies_aangeboden[j], kind="stable")[:b]
        keuzes[j] = rng_b.choice(top_b)
    X = np.zeros((t, N)); X[np.arange(t), keuzes] = 1.0
    polissen = X.sum(axis=0)
    premie_gesloten = (X * premies_aangeboden).sum(axis=0)
    verwachte_schade = polissen * P
    return premie_gesloten, verwachte_schade, polissen

# ---------- Sidebar ----------
st.sidebar.header("⚙️ Parameters")
N = st.sidebar.number_input("N (verzekeraars)", value=10, min_value=1, step=1)
P = st.sidebar.number_input("P (ware premie)", value=1000.0)
s = st.sidebar.number_input("s (standaardafwijking)", value=150.0)
b = st.sidebar.number_input("b (top-b goedkoopste)", value=3, min_value=1, step=1)
t = st.sidebar.number_input("t (herhalingen/klanten)", value=1000, min_value=1, step=1)
Sn = st.sidebar.number_input("Seed Sn (premies)", value=42, step=1)
Sb = st.sidebar.number_input("Seed Sb (keuzes)", value=7, step=1)

st.sidebar.subheader("Risico-opslag per verzekeraar (%)")
opslagen = [st.sidebar.slider(f"Verzekeraar {m+1}", 0, 30, 10, 1) / 100.0
            for m in range(int(N))]

# ---------- Berekening ----------
prem, schade, polissen = simulate(int(N), P, s, int(b), int(t), int(Sn), int(Sb), opslagen)
resultaat = prem - schade

df = pd.DataFrame({
    "Verzekeraar": np.arange(1, int(N) + 1),
    "Risico-opslag\n(%)": (np.array(opslagen) * 100).round(1),
    "Aantal\npolissen": polissen.astype(int),
    "Premie\ngesloten": prem,
    "Verwachte\nschade": schade,
    "Resultaat": resultaat,
    "Winst/verlies\n(% van premie)": np.where(prem > 0, 100 * resultaat / prem, np.nan),
})

tot_prem = prem.sum(); tot_schade = schade.sum(); tot_res = tot_prem - tot_schade
tot_pct = 100 * tot_res / tot_prem if tot_prem > 0 else np.nan
gem_opslag = (np.average(np.array(opslagen), weights=prem) * 100) if tot_prem > 0 \
             else np.mean(opslagen) * 100

markt_totaal = pd.DataFrame([{
    "Verzekeraar": "Markt-totaal",
    "Risico-opslag\n(%)": round(gem_opslag, 1),
    "Aantal\npolissen": int(polissen.sum()),
    "Premie\ngesloten": tot_prem,
    "Verwachte\nschade": tot_schade,
    "Resultaat": tot_res,
    "Winst/verlies\n(% van premie)": tot_pct,
}])

tabel = pd.concat([df, markt_totaal], ignore_index=True)

# Opgemaakte tekstversie (NL-stijl)
tabel_txt = tabel.copy()
tabel_txt["Verzekeraar"] = tabel_txt["Verzekeraar"].astype(str)
tabel_txt["Risico-opslag\n(%)"] = tabel_txt["Risico-opslag\n(%)"].map(nl_pct)
tabel_txt["Aantal\npolissen"] = tabel_txt["Aantal\npolissen"].map(nl_int)
for c in ["Premie\ngesloten", "Verwachte\nschade", "Resultaat"]:
    tabel_txt[c] = tabel_txt[c].map(nl_eur)
tabel_txt["Winst/verlies\n(% van premie)"] = tabel_txt["Winst/verlies\n(% van premie)"].map(nl_pct)

def mark_row(row):
    if row["Verzekeraar"] == "Markt-totaal":
        return ["border-top: 3px double #333; font-weight: 700; background: rgba(0,0,0,0.04)"] * len(row)
    return [""] * len(row)

styled = (tabel_txt.style
          .apply(mark_row, axis=1)
          .set_properties(**{"text-align": "right"})
          .set_properties(subset=["Verzekeraar"], **{"text-align": "left"}))

# ---------- Tabel 1 (herstelde titel + bredere laatste kolom) ----------
HEADER_PX = 72          # ruimte voor twee-regelige kop
ROW_PX    = 35          # hoogte per datarij

st.subheader("📋 Overzicht per verzekeraar + markt-totaal")
st.dataframe(
    styled,
    use_container_width=False,
    hide_index=True,
    height=HEADER_PX + ROW_PX * len(tabel_txt),   # ruim genoeg voor 2-regelige kop
    column_config={
        "Verzekeraar":                  st.column_config.TextColumn(width=150),
        "Risico-opslag\n(%)":           st.column_config.TextColumn(width=150),
        "Aantal\npolissen":             st.column_config.TextColumn(width=110),
        "Premie\ngesloten":             st.column_config.TextColumn(width=150),
        "Verwachte\nschade":            st.column_config.TextColumn(width=150),
        "Resultaat":                    st.column_config.TextColumn(width=150),
        "Winst/verlies\n(% van premie)": st.column_config.TextColumn(width=200),  # breder
    },
)

# ---------- Plotly-grafiek (as + hover in NL-stijl) ----------
x = [f"V{m}" for m in range(1, int(N) + 1)]

prem_hover  = [nl_eur(v) for v in prem]
schade_hover = [nl_eur(v) for v in schade]

fig = go.Figure()
fig.add_bar(
    x=x, y=prem, name="Premie gesloten", marker_color="#2f6db3",
    customdata=prem_hover,
    hovertemplate="<b>%{x}</b><br>Premie gesloten: %{customdata}<extra></extra>",
)
fig.add_bar(
    x=x, y=schade, name="Verwachte schade", marker_color="#e08a2e",
    customdata=schade_hover,
    hovertemplate="<b>%{x}</b><br>Verwachte schade: %{customdata}<extra></extra>",
)

# Tweede x-asregel met risico-opslagen
fig.add_trace(go.Scatter(
    x=x, y=[0] * len(x), mode="text",
    text=[f"{r*100:.0f}%" for r in opslagen],
    textposition="bottom center", textfont=dict(size=10, color="#666"),
    showlegend=False, hoverinfo="skip",
    xaxis="x2", yaxis="y",
))

# Y-as ticks in NL-stijl
y_ticks = nice_ticks(0, max(prem.max(), schade.max()))
y_ticktext = [nl_num(v) for v in y_ticks]

fig.update_layout(
    barmode="group",
    title=dict(
        text=f"Transparent Insurance Market · N={int(N)}, P=€ {nl_num(P)}, "
             f"s=€ {nl_num(s)}, b={int(b)}, t={int(t)}",
        x=0.01, xanchor="left", font=dict(size=14),
    ),
    xaxis=dict(title="Verzekeraar", showgrid=False),
    xaxis2=dict(overlaying="x", side="bottom", tickvals=x, ticktext=x,
                showticklabels=False, showgrid=False, range=[-0.5, len(x) - 0.5]),
    yaxis=dict(
        title="Bedrag (€)",
        gridcolor="#e8e8e8", zeroline=False,
        tickmode="array", tickvals=y_ticks, ticktext=y_ticktext,
        range=[min(y_ticks), max(y_ticks)],
    ),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    margin=dict(l=70, r=30, t=90, b=80),
    plot_bgcolor="white", paper_bgcolor="white",
    height=430,
)
st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

# ---------- Ranglijst ----------
rang = df.copy()
rang = rang.sort_values("Resultaat", ascending=False).reset_index(drop=True)
rang.insert(0, "Rang", np.arange(1, len(rang) + 1))
rang = rang[["Rang", "Verzekeraar", "Premie\ngesloten", "Verwachte\nschade",
             "Winst/verlies\n(% van premie)", "Resultaat"]]

rang_txt = rang.copy()
rang_txt["Rang"] = rang_txt["Rang"].astype(int).astype(str)
rang_txt["Verzekeraar"] = rang_txt["Verzekeraar"].astype(str)
for c in ["Premie\ngesloten", "Verwachte\nschade", "Resultaat"]:
    rang_txt[c] = rang_txt[c].map(nl_eur)
rang_txt["Winst/verlies\n(% van premie)"] = rang_txt["Winst/verlies\n(% van premie)"].map(nl_pct)

st.subheader("🏆 Ranglijst op resultaat (beste bovenaan)")
st.dataframe(
    rang_txt.style
        .set_properties(**{"text-align": "right"})
        .set_properties(subset=["Verzekeraar"], **{"text-align": "left"}),
    use_container_width=False,
    hide_index=True,
    height=HEADER_PX + ROW_PX * len(rang_txt),
    column_config={
        "Rang":                          st.column_config.TextColumn(width=150),
        "Verzekeraar":                   st.column_config.TextColumn(width=150),
        "Premie\ngesloten":              st.column_config.TextColumn(width=150),
        "Verwachte\nschade":             st.column_config.TextColumn(width=150),
        "Winst/verlies\n(% van premie)": st.column_config.TextColumn(width=200),  # breder
        "Resultaat":                     st.column_config.TextColumn(width=150),
    },
)
