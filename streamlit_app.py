# streamlit_app.py  —  run met:  streamlit run streamlit_app.py
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import streamlit as st

# ---------- CSS: ruime tabelbreedte + rechter marge ----------
st.markdown("""
<style>
.block-container { padding-right: 3rem; }
[data-testid="stDataFrame"] { width: 100%; }
[data-testid="stDataFrame"] > div { padding-right: 24px; }
tr.markt-totaal-row td { border-top: 3px double #444 !important; }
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

st.title("Transparent Insurance Market")

# ---------- Sidebar ----------
N = st.sidebar.number_input("N (verzekeraars)", value=10, min_value=1, step=1)
P = st.sidebar.number_input("P (ware premie = verwachte schade)", value=1000.0)
s = st.sidebar.number_input("s (standaardafwijking)", value=150.0)
b = st.sidebar.number_input("b (top-b goedkoopste)", value=3, min_value=1, step=1)
t = st.sidebar.number_input("t (herhalingen/klanten)", value=1000, min_value=1, step=1)
Sn = st.sidebar.number_input("Seed Sn (premies)", value=42, step=1)
Sb = st.sidebar.number_input("Seed Sb (keuzes)", value=7, step=1)

st.sidebar.subheader("Risico-opslag per verzekeraar (%)")
opslagen = [st.sidebar.slider(f"Verzekeraar {m+1}", 0, 30, 10, 1) / 100.0
            for m in range(int(N))]

# ---------- Simulatie ----------
prem, schade, polissen = simulate(
    int(N), P, s, int(b), int(t), int(Sn), int(Sb), opslagen)
resultaat = prem - schade

# ---------- Hoofdtabel ----------
df = pd.DataFrame({
    "Verzekeraar": np.arange(1, int(N) + 1),
    "Risico-opslag (%)": (np.array(opslagen) * 100).round(0).astype(int),
    "Aantal polissen": polissen.astype(int),
    "Premie gesloten": prem.round(2),
    "Verwachte schade": schade.round(2),
    "Resultaat": resultaat.round(2),
    "Winst/verlies %": np.where(prem > 0, (100 * resultaat / prem).round(2), np.nan),
})

# ---------- Markt-totaalrij (gewogen gemiddelde risico-opslag) ----------
tot_prem = prem.sum()
tot_schade = schade.sum()
tot_resultaat = tot_prem - tot_schade
tot_winst_pct = 100 * tot_resultaat / tot_prem if tot_prem > 0 else np.nan

if tot_prem > 0:
    gem_opslag = float(np.average(np.array(opslagen), weights=prem) * 100)
else:
    gem_opslag = float(np.mean(opslagen) * 100)

markt_totaal = pd.DataFrame([{
    "Verzekeraar": "Markt-totaal",
    "Risico-opslag (%)": round(gem_opslag, 2),
    "Aantal polissen": int(polissen.sum()),
    "Premie gesloten": round(tot_prem, 2),
    "Verwachte schade": round(tot_schade, 2),
    "Resultaat": round(tot_resultaat, 2),
    "Winst/verlies %": round(tot_winst_pct, 2),
}])

tabel = pd.concat([df, markt_totaal], ignore_index=True)

# Dubbele lijn boven de markt-totaalrij
def mark_row(row):
    if row["Verzekeraar"] == "Markt-totaal":
        return ["border-top: 3px double #444; font-weight: bold"] * len(row)
    return [""] * len(row)

st.subheader("Overzicht per verzekeraar + markt-totaal")
st.dataframe(
    tabel.style.apply(mark_row, axis=1),
    use_container_width=True,
    hide_index=True,
    column_config={
        "Verzekeraar":       st.column_config.TextColumn(width="medium"),
        "Risico-opslag (%)": st.column_config.NumberColumn(width="medium", format="%.2f"),
        "Aantal polissen":   st.column_config.NumberColumn(width="small"),
        "Premie gesloten":   st.column_config.NumberColumn(width="large", format="%.2f"),
        "Verwachte schade":  st.column_config.NumberColumn(width="large", format="%.2f"),
        "Resultaat":         st.column_config.NumberColumn(width="large", format="%.2f"),
        "Winst/verlies %":   st.column_config.NumberColumn(width="large", format="%.2f"),
    },
)

# ---------- Grafiek ----------
fig, ax = plt.subplots(figsize=(8, 4))
x = np.arange(1, int(N) + 1); w = 0.38
ax.bar(x - w/2, prem, width=w, label="Premie gesloten")
ax.bar(x + w/2, schade, width=w, label="Verwachte schade")
for xi, r in zip(x, opslagen):
    ax.annotate(f"{r*100:.0f}%", (xi, 0), textcoords="offset points",
                xytext=(0, -14), ha="center", fontsize=8)
ax.set_xticks(x); ax.set_xlabel("Verzekeraar (risico-opslag eronder)")
ax.set_ylabel("Bedrag"); ax.legend(); ax.grid(axis="y", alpha=0.3)
ax.set_title(f"Transparent Insurance Market (N={int(N)}, P={P}, s={s}, b={int(b)}, t={int(t)})")
st.pyplot(fig)

# ---------- Ranglijst op resultaat (beste eerst, geen tie-break) ----------
ranglijst = df.copy()
ranglijst = ranglijst.sort_values("Resultaat", ascending=False).reset_index(drop=True)
ranglijst.insert(0, "Rang", np.arange(1, len(ranglijst) + 1))
ranglijst = ranglijst[["Rang", "Verzekeraar", "Premie gesloten",
                       "Verwachte schade", "Winst/verlies %", "Resultaat"]]

st.subheader("Ranglijst op resultaat (beste resultaat bovenaan)")
st.dataframe(
    ranglijst,
    use_container_width=True,
    hide_index=True,
    column_config={
        "Rang":             st.column_config.NumberColumn(width="small"),
        "Verzekeraar":      st.column_config.TextColumn(width="medium"),
        "Premie gesloten":  st.column_config.NumberColumn(width="large", format="%.2f"),
        "Verwachte schade": st.column_config.NumberColumn(width="large", format="%.2f"),
        "Winst/verlies %":  st.column_config.NumberColumn(width="large", format="%.2f"),
        "Resultaat":        st.column_config.NumberColumn(width="large", format="%.2f"),
    },
)
