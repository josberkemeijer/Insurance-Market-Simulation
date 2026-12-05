# streamlit_app.py  —  run met:  streamlit run streamlit_app.py
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import streamlit as st

# ---------- Pagina-instelling ----------
st.set_page_config(page_title="Transparent Insurance Market",
                   layout="wide", page_icon="📊")

# ---------- CSS: compacte, nette tabellen ----------
st.markdown("""
<style>
.block-container { padding-top: 1.5rem; padding-bottom: 2rem; padding-right: 2rem; }
[data-testid="stDataFrame"] { width: 100% !important; }
[data-testid="stDataFrame"] > div { padding-right: 8px; }
/* kolomkoppen: twee regels toestaan, nette uitlijning */
[data-testid="stDataFrame"] th { white-space: pre-line !important; line-height: 1.15; }
/* subtiele zebra + dubbele lijn markt-totaal */
tbody tr:nth-child(even) td { background: rgba(0,0,0,0.025); }
tr.markt-totaal-row td { border-top: 3px double #333 !important; font-weight: 700; }
</style>
""", unsafe_allow_html=True)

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
prem, schade, polissen = simulate(
    int(N), P, s, int(b), int(t), int(Sn), int(Sb), opslagen)
resultaat = prem - schade

df = pd.DataFrame({
    "Verzekeraar": np.arange(1, int(N) + 1),
    "Risico-\nopslag (%)": (np.array(opslagen) * 100).round(0).astype(int),
    "Aantal\npolissen": polissen.astype(int),
    "Premie\ngesloten": prem.round(2),
    "Verwachte\nschade": schade.round(2),
    "Resultaat": resultaat.round(2),
    "Winst/\nverlies %": np.where(prem > 0, (100 * resultaat / prem).round(1), np.nan),
})

tot_prem = prem.sum(); tot_schade = schade.sum(); tot_res = tot_prem - tot_schade
tot_pct = 100 * tot_res / tot_prem if tot_prem > 0 else np.nan
gem_opslag = (np.average(np.array(opslagen), weights=prem) * 100) if tot_prem > 0 \
             else np.mean(opslagen) * 100

markt_totaal = pd.DataFrame([{
    "Verzekeraar": "Markt-totaal",
    "Risico-\nopslag (%)": round(gem_opslag, 1),
    "Aantal\npolissen": int(polissen.sum()),
    "Premie\ngesloten": round(tot_prem, 2),
    "Verwachte\nschade": round(tot_schade, 2),
    "Resultaat": round(tot_res, 2),
    "Winst/\nverlies %": round(tot_pct, 1),
}])

tabel = pd.concat([df, markt_totaal], ignore_index=True)

def mark_row(row):
    if row["Verzekeraar"] == "Markt-totaal":
        return ["border-top: 3px double #333; font-weight: 700; background: rgba(0,0,0,0.04)"] * len(row)
    return [""] * len(row)

# ---------- Opmaakfuncties ----------
def fmt_eur(x):
    return f"€ {x:,.2f}".replace(",", ".").replace(".", ",", 1) if False else f"€ {x:,.2f}"

# Eenvoudige, consistente weergave (punt als duizendtal, komma decimaal NL-stijl)
styled = (tabel.style
          .apply(mark_row, axis=1)
          .format({
              "Risico-\nopslag (%)": "{:.1f}",
              "Aantal\npolissen": "{:,.0f}",
              "Premie\ngesloten": "€ {:,.2f}",
              "Verwachte\nschade": "€ {:,.2f}",
              "Resultaat": "€ {:,.2f}",
              "Winst/\nverlies %": "{:.1f}%",
          }, na_rep="—")
          .set_properties(**{"text-align": "right"})
          .set_properties(subset=["Verzekeraar"], **{"text-align": "left"}))

# ---------- Tabel ----------
st.subheader("📋 Overzicht per verzekeraar + markt-totaal")
st.dataframe(
    styled,
    use_container_width=False,
    hide_index=True,
    height=min(38 * (len(tabel) + 1) + 38, 560),   # compacte hoogte
    column_config={
        "Verzekeraar":          st.column_config.TextColumn(width="small"),
        "Risico-\nopslag (%)":  st.column_config.NumberColumn(width="small"),
        "Aantal\npolissen":     st.column_config.NumberColumn(width="small"),
        "Premie\ngesloten":     st.column_config.NumberColumn(width="medium"),
        "Verwachte\nschade":    st.column_config.NumberColumn(width="medium"),
        "Resultaat":            st.column_config.NumberColumn(width="medium"),
        "Winst/\nverlies %":    st.column_config.NumberColumn(width="small"),
    },
)

# ---------- Grafiek ----------
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10,
    "axes.edgecolor": "#888", "axes.linewidth": 0.8,
    "axes.grid": True, "grid.color": "#e5e5e5", "grid.linewidth": 0.8,
})
fig, ax = plt.subplots(figsize=(10, 4.2), dpi=140)
x = np.arange(1, int(N) + 1); w = 0.38
b1 = ax.bar(x - w/2, prem,  width=w, label="Premie gesloten", color="#2f6db3", edgecolor="white")
b2 = ax.bar(x + w/2, schade, width=w, label="Verwachte schade", color="#e08a2e", edgecolor="white")

# waarden boven balken (alleen als niet te veel verzekeraars)
if int(N) <= 15:
    for bars in (b1, b2):
        for bar in bars:
            h = bar.get_height()
            ax.annotate(f"{h:,.0f}", (bar.get_x() + bar.get_width()/2, h),
                        xytext=(0, 2), textcoords="offset points",
                        ha="center", va="bottom", fontsize=7, color="#333")
# opslaglabels onder x-as
for xi, r in zip(x, opslagen):
    ax.annotate(f"{r*100:.0f}%", (xi, 0), textcoords="offset points",
                xytext=(0, -18), ha="center", fontsize=7, color="#555")

ax.set_xticks(x); ax.set_xticklabels([f"V{m}" for m in x])
ax.yaxis.set_major_formatter(mtick.FuncFormatter(lambda v, _: f"{v:,.0f}"))
ax.set_xlabel("Verzekeraar (risico-opslag eronder)", labelpad=14)
ax.set_ylabel("Bedrag (€)")
ax.set_title(f"Transparent Insurance Market  ·  N={int(N)}, P=€{P:,.0f}, s=€{s:,.0f}, b={int(b)}, t={int(t)}",
             fontsize=11, pad=10)
ax.legend(frameon=False, loc="upper right", ncol=2)
ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
ax.margins(x=0.02)
plt.tight_layout()
st.pyplot(fig, use_container_width=False)

# ---------- Ranglijst (beste eerst, geen tie-break) ----------
ranglijst = df.copy()
ranglijst = ranglijst.sort_values("Resultaat", ascending=False).reset_index(drop=True)
ranglijst.insert(0, "Rang", np.arange(1, len(ranglijst) + 1))
ranglijst = ranglijst[["Rang", "Verzekeraar", "Premie\ngesloten",
                       "Verwachte\nschade", "Winst/\nverlies %", "Resultaat"]]

st.subheader("🏆 Ranglijst op resultaat (beste bovenaan)")
st.dataframe(
    ranglijst.style
        .format({"Premie\ngesloten": "€ {:,.2f}", "Verwachte\nschade": "€ {:,.2f}",
                 "Resultaat": "€ {:,.2f}", "Winst/\nverlies %": "{:.1f}%"})
        .set_properties(**{"text-align": "right"})
        .set_properties(subset=["Verzekeraar"], **{"text-align": "left"}),
    use_container_width=False,
    hide_index=True,
    height=min(38 * (len(ranglijst) + 1) + 38, 560),
    column_config={
        "Rang":            st.column_config.NumberColumn(width="small"),
        "Verzekeraar":     st.column_config.TextColumn(width="small"),
        "Premie\ngesloten": st.column_config.NumberColumn(width="medium"),
        "Verwachte\nschade": st.column_config.NumberColumn(width="medium"),
        "Winst/\nverlies %": st.column_config.NumberColumn(width="small"),
        "Resultaat":       st.column_config.NumberColumn(width="medium"),
    },
)
