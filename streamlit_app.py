import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st


def simulate(N, P, s, b, t, Sn, Sb, opslagen):
    opslagen = np.asarray(opslagen, dtype=float)
    # Stap A: premie-trekkingen (seed Sn)
    rng_n = np.random.default_rng(Sn)
    premies_ruw = np.maximum(rng_n.normal(P, s, size=(t, N)), 0.0)
    premies_aangeboden = premies_ruw * (1.0 + opslagen)
    # Stap B: klantkeuzes op aangeboden premie (seed Sb)
    rng_b = np.random.default_rng(Sb)
    keuzes = np.empty(t, dtype=int)
    for j in range(t):
        top_b = np.argsort(premies_aangeboden[j], kind="stable")[:b]
        keuzes[j] = rng_b.choice(top_b)
    # Uitkomsten
    X = np.zeros((t, N))
    X[np.arange(t), keuzes] = 1.0
    polissen = X.sum(axis=0)
    premie_gesloten = (X * premies_aangeboden).sum(axis=0)
    verwachte_schade = polissen * P
    resultaat = premie_gesloten - verwachte_schade
    df = pd.DataFrame({
        "Verzekeraar": np.arange(1, N + 1),
        "Risico-opslag (%)": (opslagen * 100).round(0).astype(int),
        "Aantal polissen": polissen.astype(int),
        "Premie gesloten": premie_gesloten.round(2),
        "Verwachte schade": verwachte_schade.round(2),
        "Resultaat": resultaat.round(2),
    })
    totaal = pd.DataFrame({
        "Verzekeraar": ["Totaal"],
        "Risico-opslag (%)": [""],
        "Aantal polissen": [int(polissen.sum())],
        "Premie gesloten": [round(premie_gesloten.sum(), 2)],
        "Verwachte schade": [round(verwachte_schade.sum(), 2)],
        "Resultaat": [round(resultaat.sum(), 2)],
    })
    return pd.concat([df, totaal], ignore_index=True), premie_gesloten, verwachte_schade, opslagen


st.title("Transparent Insurance Market")
N = st.sidebar.number_input("N", value=10, min_value=1)
P = st.sidebar.number_input("P", value=1000.0)
s = st.sidebar.number_input("s", value=150.0)
b = st.sidebar.number_input("b", value=3, min_value=1)
t = st.sidebar.number_input("t", value=1000, min_value=1)
Sn = st.sidebar.number_input("Seed Sn", value=42)
Sb = st.sidebar.number_input("Seed Sb", value=7)

st.sidebar.subheader("Risico-opslag per verzekeraar (%)")
opslagen = [st.sidebar.slider(f"Verzekeraar {m+1}", 0, 30, 10, 1) / 100.0 for m in range(int(N))]

tabel, prem, schade, ops = simulate(int(N), P, s, int(b), int(t), int(Sn), int(Sb), opslagen)
st.dataframe(tabel, use_container_width=True, hide_index=True)

fig, ax = plt.subplots(figsize=(8, 4))
x = np.arange(1, int(N) + 1)
w = 0.38
ax.bar(x - w / 2, prem, width=w, label="Premie gesloten")
ax.bar(x + w / 2, schade, width=w, label="Verwachte schade")
ax.set_xticks(x)
ax.legend()
ax.grid(axis="y", alpha=0.3)
st.pyplot(fig)
