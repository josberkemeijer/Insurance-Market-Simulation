import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="Simulatie Zorgverzekeraars 2027",
    layout="wide",
    page_icon="📊",
)

st.markdown(
    """
<style>
.block-container { padding-top: 2.2rem; padding-bottom: 2rem; padding-right: 2rem; }
h3 { margin-top: 0.6rem; margin-bottom: 0.4rem; line-height: 1.3; }
</style>
""",
    unsafe_allow_html=True,
)

st.title("Simulatie Zorgverzekeraars 2027")

HEADER_PX = 60
ROW_PX = 35


# ---------------------------------------------------------------------------
# Hulpfuncties — NL-notatie
# ---------------------------------------------------------------------------
def _nl(x, decimals):
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "—"
    s = f"{x:,.{decimals}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def nl_eur(x):
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "—"
    return "€ " + _nl(float(x), 2)


def nl_pct(x):
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "—"
    return _nl(float(x), 1) + "%"


def nl_int(x):
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "—"
    return _nl(float(x), 0)


def nl_num(v):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "—"
    if float(v) == int(v):
        return _nl(float(v), 0)
    return _nl(float(v), 1)


def nice_ticks(vmin, vmax, n=6):
    """Bereken 'mooie' tickwaarden tussen vmin en vmax op 0-basis."""
    vmin = float(vmin)
    vmax = float(vmax)
    if vmax == vmin:
        vmax = vmin + 1.0
    span = vmax - vmin
    if span == 0:
        span = 1.0
    raw_step = span / max(1, n)
    mag = 10 ** np.floor(np.log10(raw_step))
    for m in (1, 2, 2.5, 5, 10):
        step = m * mag
        if step >= raw_step:
            break
    start = np.floor(vmin / step) * step
    end = np.ceil(vmax / step) * step
    ticks = np.arange(start, end + step * 0.5, step)
    return ticks


def display_name(i, namen):
    naam = (namen[i] or "").strip()
    return naam if naam else f"Verz. {i + 1}"


def simulate(N, P, s, b, t, Ss, Sb, Su, u, opslagen):
    rng_s = np.random.default_rng(int(Ss))
    rng_b = np.random.default_rng(int(Sb))
    rng_u = np.random.default_rng(int(Su))

    prem = np.zeros(N)
    schade = np.zeros(N)
    polissen = np.zeros(N, dtype=int)

    opslagen = np.asarray(opslagen, dtype=float)

    for _ in range(int(t)):
        P_m = rng_s.normal(P, s, size=N)
        P_m = np.maximum(P_m, 0.0)
        P_tilde = P_m * (1.0 + opslagen)

        order = np.argsort(P_tilde, kind="stable")
        top_b = order[: int(b)]

        choice = rng_b.choice(top_b)

        schade_polis = rng_u.normal(P, u)
        schade_polis = np.maximum(schade_polis, 0.0)

        prem[choice] += P_tilde[choice]
        schade[choice] += schade_polis
        polissen[choice] += 1

    return prem, schade, polissen


# ---------------------------------------------------------------------------
# Vaste beginwaarden voor "Simulatie Zorgverzekeraars 2027"
# ---------------------------------------------------------------------------
# (naam, opslag in procenten)
ZORGVERZEKERAARS_2027 = [
    ("Menzis", 5),
    ("Achmea", 9),
    ("CZ", 16),
    ("a.s.r.", 16),
    ("VGZ", 17),
    ("ONVZ", 18),
    ("Eucare", 19),
    ("Zorg-en-Z", 20),
    ("Salland", 21),
    ("DSW", 22),
]

DEFAULTS = {
    "N": len(ZORGVERZEKERAARS_2027),   # 10
    "P": 1700,
    "s": 50,
    "u": 200,
    "b": 3,
    "t": 10000,
    "Ss": 42,
    "Sb": 7,
    "Su": 13,
}


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
st.sidebar.header("⚙️ Parameters")

N = int(
    st.sidebar.number_input(
        "N (verzekeraars)", value=DEFAULTS["N"], min_value=1, step=1
    )
)
P = int(
    st.sidebar.number_input(
        "P (dekkende premie)", value=DEFAULTS["P"], min_value=1, step=1
    )
)
s = int(
    st.sidebar.number_input(
        "s (std.afw. premie per polis)", value=DEFAULTS["s"], min_value=0, step=1
    )
)
u = int(
    st.sidebar.number_input(
        "u (std.afw. schade per polis)", value=DEFAULTS["u"], min_value=0, step=1
    )
)
b = int(
    st.sidebar.number_input(
        "b (top-b goedkoopste)", value=DEFAULTS["b"], min_value=1, step=1
    )
)
t = int(
    st.sidebar.number_input(
        "t (herhalingen/klanten)", value=DEFAULTS["t"], min_value=1, step=1
    )
)
Ss = int(st.sidebar.number_input("Seed Ss (premies)", value=DEFAULTS["Ss"], step=1))
Sb = int(st.sidebar.number_input("Seed Sb (keuzes)", value=DEFAULTS["Sb"], step=1))
Su = int(st.sidebar.number_input("Seed Su (schade)", value=DEFAULTS["Su"], step=1))

# begrens b op N
if b > N:
    b = N

st.sidebar.subheader("Risico-opslag per verzekeraar (%)")

namen = []
opslagen_pct = []
for m in range(N):
    # Voorgedefinieerde naam en opslag voor zover beschikbaar
    if m < len(ZORGVERZEKERAARS_2027):
        default_naam, default_opslag = ZORGVERZEKERAARS_2027[m]
    else:
        default_naam, default_opslag = "", 10

    namen.append(
        st.sidebar.text_input(
            f"Naam verzekeraar {m + 1} (optioneel)",
            value=default_naam,
            max_chars=15,
            key=f"naam_{m}",
            placeholder="max. 15 tekens",
        )
    )
    val = st.sidebar.slider(
        f"Verzekeraar {m + 1}",
        min_value=0,
        max_value=30,
        value=default_opslag,
        step=1,
        key=f"opslag_{m}",
    )
    opslagen_pct.append(val)

opslagen = np.array(opslagen_pct, dtype=float) / 100.0

# ---------------------------------------------------------------------------
# Simulatie
# ---------------------------------------------------------------------------
prem, schade, polissen = simulate(
    N, P, s, b, t, Ss, Sb, Su, u, opslagen
)

resultaat = prem - schade

with np.errstate(divide="ignore", invalid="ignore"):
    winst_pct = np.where(prem > 0, 100.0 * resultaat / prem, np.nan)

Pi_tot = prem.sum()
marktaandeel = np.where(Pi_tot > 0, 100.0 * prem / Pi_tot, 0.0)

S_tot = schade.sum()
R_tot = Pi_tot - S_tot
winst_pct_tot = (100.0 * R_tot / Pi_tot) if Pi_tot > 0 else np.nan

if Pi_tot > 0:
    r_markt = float(np.average(opslagen, weights=prem)) * 100.0
else:
    r_markt = float(np.mean(opslagen)) * 100.0

# ---------------------------------------------------------------------------
# Tabel 1 — Overzicht per verzekeraar + markt-totaal
# ---------------------------------------------------------------------------
rijen = []
for m in range(N):
    rijen.append(
        {
            "Verzekeraar": display_name(m, namen),
            "Opslag": opslagen_pct[m] / 100.0,
            "Polissen": int(polissen[m]),
            "Premie": float(prem[m]),
            "Schade": float(schade[m]),
            "Resultaat": float(resultaat[m]),
            "Winst %": float(winst_pct[m]) if not np.isnan(winst_pct[m]) else np.nan,
        }
    )

rijen.append(
    {
        "Verzekeraar": "Markt-totaal",
        "Opslag": r_markt / 100.0,
        "Polissen": int(polissen.sum()),
        "Premie": float(Pi_tot),
        "Schade": float(S_tot),
        "Resultaat": float(R_tot),
        "Winst %": float(winst_pct_tot) if not np.isnan(winst_pct_tot) else np.nan,
    }
)

df = pd.DataFrame(rijen)


def mark_row(row):
    if row["Verzekeraar"] == "Markt-totaal":
        return ["border-top: 3px double #333; font-weight: 700; background: rgba(0,0,0,0.04)"] * len(row)
    return [""] * len(row)


def fmt_opslag(v):
    return nl_pct(v * 100.0)


def fmt_premie(v):
    return nl_eur(v)


def fmt_schade(v):
    return nl_eur(v)


def fmt_resultaat(v):
    return nl_eur(v)


def fmt_winst(v):
    return nl_pct(v)


def fmt_polissen(v):
    return nl_int(v)


styled = (
    df.style.apply(mark_row, axis=1)
    .format(
        {
            "Opslag": fmt_opslag,
            "Polissen": fmt_polissen,
            "Premie": fmt_premie,
            "Schade": fmt_schade,
            "Resultaat": fmt_resultaat,
            "Winst %": fmt_winst,
        }
    )
    .set_properties(subset=["Verzekeraar"], **{"text-align": "left"})
    .set_properties(
        subset=["Opslag", "Polissen", "Premie", "Schade", "Resultaat", "Winst %"],
        **{"text-align": "right"},
    )
)

st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
st.subheader("📋 Overzicht per verzekeraar + markt-totaal")
st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)
st.caption(
    "Opslag = risico-opslag (%); Schade = gerealiseerde schade (getrokken, "
    "gemiddeld P met std.afw. u); Winst % = resultaat als % van de premie "
    "(negatief = verlies)."
)

column_config = {
    "Verzekeraar": st.column_config.TextColumn("Verzekeraar", width=180),
    "Opslag": st.column_config.TextColumn(
        "Opslag", width=110, help="Risico-opslag als % van de premie"
    ),
    "Polissen": st.column_config.TextColumn(
        "Polissen", width=110, help="Aantal gewonnen polissen"
    ),
    "Premie": st.column_config.TextColumn(
        "Premie", width=150, help="Premie gesloten (€)"
    ),
    "Schade": st.column_config.TextColumn(
        "Schade", width=150,
        help="Gerealiseerde schade (€) — per polis normaal verdeeld rond P met std.afw. u",
    ),
    "Resultaat": st.column_config.TextColumn(
        "Resultaat", width=150, help="Premie − schade (€)"
    ),
    "Winst %": st.column_config.TextColumn(
        "Winst %", width=150, help="Winst/verlies als % van de premie"
    ),
}

st.dataframe(
    styled,
    use_container_width=False,
    hide_index=True,
    height=HEADER_PX + ROW_PX * len(df),
    column_config=column_config,
)

# ---------------------------------------------------------------------------
# Ranglijst
# ---------------------------------------------------------------------------
rang_df = df[df["Verzekeraar"] != "Markt-totaal"].copy()
rang_df = rang_df.sort_values("Resultaat", ascending=False, kind="stable").reset_index(drop=True)
rang_df.insert(0, "Rang", np.arange(1, len(rang_df) + 1))


def fmt_rang(v):
    return nl_int(v)


styled_rang = (
    rang_df.style.format(
        {
            "Rang": fmt_rang,
            "Premie": fmt_premie,
            "Schade": fmt_schade,
            "Winst %": fmt_winst,
            "Resultaat": fmt_resultaat,
        }
    )
    .set_properties(subset=["Verzekeraar"], **{"text-align": "left"})
    .set_properties(
        subset=["Rang", "Premie", "Schade", "Winst %", "Resultaat"],
        **{"text-align": "right"},
    )
)

rang_config = {
    "Rang": st.column_config.TextColumn("Rang", width=110),
    "Verzekeraar": st.column_config.TextColumn("Verzekeraar", width=180),
    "Premie": st.column_config.TextColumn("Premie", width=150, help="Premie gesloten (€)"),
    "Schade": st.column_config.TextColumn(
        "Schade", width=150,
        help="Gerealiseerde schade (€) — per polis normaal verdeeld rond P met std.afw. u",
    ),
    "Winst %": st.column_config.TextColumn(
        "Winst %", width=150, help="Winst/verlies als % van de premie"
    ),
    "Resultaat": st.column_config.TextColumn(
        "Resultaat", width=150, help="Premie − schade (€)"
    ),
}

st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)
st.subheader("🏆 Ranglijst op resultaat (beste bovenaan)")
st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)
st.dataframe(
    styled_rang,
    use_container_width=False,
    hide_index=True,
    height=HEADER_PX + ROW_PX * len(rang_df),
    column_config=rang_config,
)

# ---------------------------------------------------------------------------
# Grafiek 1 — Staaf: premie vs schade
# ---------------------------------------------------------------------------
labels = [display_name(m, namen) for m in range(N)]
opslag_tekst = [f"{v:.0f}%" for v in opslagen_pct]

fig1 = go.Figure()

fig1.add_trace(
    go.Bar(
        x=labels,
        y=prem,
        name="Premie gesloten",
        marker_color="#2f6db3",
        customdata=[nl_eur(v) for v in prem],
        hovertemplate="<b>%{x}</b><br>Premie gesloten: %{customdata}<extra></extra>",
    )
)

fig1.add_trace(
    go.Bar(
        x=labels,
        y=schade,
        name="Gerealiseerde schade",
        marker_color="#e08a2e",
        customdata=[nl_eur(v) for v in schade],
        hovertemplate="<b>%{x}</b><br>Gerealiseerde schade: %{customdata}<extra></extra>",
    )
)

# y-as ticks
y_all = np.concatenate([prem, schade])
if len(y_all) > 0 and np.max(y_all) > 0:
    y_min = 0.0
    y_max = float(np.max(y_all))
    y_ticks = nice_ticks(y_min, y_max, n=6)
else:
    y_ticks = np.array([0.0, 1.0])

fig1.update_layout(
    barmode="group",
    title=dict(
        text=(
            f"Zorgverzekeraars 2027 · P=€ {nl_num(P)}, s=€ {nl_num(s)}, "
            f"u=€ {nl_num(u)}, b={b}, t={t}"
        ),
        x=0,
        xanchor="left",
    ),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
    margin=dict(l=70, r=30, t=90, b=110),
    plot_bgcolor="white",
    paper_bgcolor="white",
    height=470,
    xaxis=dict(
        title="Verzekeraar",
        tickangle=-20,
        showgrid=False,
    ),
    yaxis=dict(
        title="Bedrag (€)",
        tickmode="array",
        tickvals=y_ticks,
        ticktext=[nl_num(v) for v in y_ticks],
        range=[float(y_ticks[0]), float(y_ticks[-1])],
        gridcolor="#e8e8e8",
        zeroline=False,
    ),
)

fig1.add_trace(
    go.Scatter(
        x=labels,
        y=[0] * N,
        mode="text",
        text=opslag_tekst,
        textposition="bottom center",
        textfont=dict(size=10, color="#666"),
        hoverinfo="skip",
        showlegend=False,
        xaxis="x2",
    )
)

fig1.update_layout(
    xaxis2=dict(
        overlaying="x",
        side="bottom",
        showticklabels=False,
        range=None,
    )
)

st.plotly_chart(fig1, use_container_width=True, config={"displayModeBar": False})

# ---------------------------------------------------------------------------
# Grafiek 2 — Pie: marktaandeel
# ---------------------------------------------------------------------------
pie_labels = labels
pie_values = prem

customdata_pie = [
    f"<b>{labels[m]}</b><br>Premie: {nl_eur(prem[m])}<br>Marktaandeel: {nl_pct(marktaandeel[m])}"
    for m in range(N)
]

fig2 = go.Figure(
    data=[
        go.Pie(
            labels=pie_labels,
            values=pie_values,
            hole=0.35,
            sort=False,
            textinfo="label+percent",
            texttemplate="%{label}<br>%{percent}",
            customdata=customdata_pie,
            hovertemplate="%{customdata}<extra></extra>",
            marker=dict(line=dict(color="white", width=1.5)),
        )
    ]
)

fig2.update_layout(
    title=dict(
        text="Marktaandeel per verzekeraar (op basis van premie)",
        x=0,
        xanchor="left",
    ),
    legend=dict(orientation="h", yanchor="top", y=-0.05, xanchor="center", x=0.5),
    margin=dict(l=30, r=30, t=70, b=60),
    paper_bgcolor="white",
    height=480,
)

st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)
st.subheader("🥧 Marktaandeel per verzekeraar")
st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)
st.plotly_chart(fig2, use_container_width=True, config={"displayModeBar": False})

# ---------------------------------------------------------------------------
# Grafiek 3 — Scatter: marktaandeel vs resultaat
# ---------------------------------------------------------------------------
winst_pct_plot = np.where(np.isnan(winst_pct), 0.0, winst_pct)

customdata_scatter = [
    (
        f"<b>{labels[m]}</b><br>"
        f"Marktaandeel: {nl_pct(marktaandeel[m])}<br>"
        f"Resultaat: {nl_pct(winst_pct[m])}<br>"
        f"Premie: {nl_eur(prem[m])}<br>"
        f"Schade: {nl_eur(schade[m])}<br>"
        f"Winst/verlies: {nl_eur(resultaat[m])}"
    )
    for m in range(N)
]

fig3 = go.Figure(
    data=[
        go.Scatter(
            x=marktaandeel,
            y=winst_pct_plot,
            mode="markers+text",
            text=labels,
            textposition="top center",
            textfont=dict(size=10, color="#333"),
            marker=dict(size=12, color="#2f6db3", line=dict(color="white", width=1.5)),
            customdata=customdata_scatter,
            hovertemplate="%{customdata}<extra></extra>",
        )
    ]
)

fig3.add_hline(y=0, line_dash="dash", line_color="#999", line_width=1)

x_max = float(np.max(marktaandeel)) if len(marktaandeel) > 0 else 1.0
x_ticks = nice_ticks(0, x_max, n=6) if x_max > 0 else np.array([0.0, 1.0])

y_min_raw = float(min(0.0, float(np.min(winst_pct_plot))))
y_max_raw = float(max(0.0, float(np.max(winst_pct_plot))))
y_top = y_max_raw + 1.0

y_ticks_sc = nice_ticks(y_min_raw, y_top, n=6)

fig3.update_layout(
    title=dict(
        text="Procentueel marktaandeel versus procentueel resultaat",
        x=0,
        xanchor="left",
    ),
    margin=dict(l=70, r=30, t=80, b=70),
    plot_bgcolor="white",
    paper_bgcolor="white",
    height=480,
    xaxis=dict(
        title="Marktaandeel (%)",
        tickmode="array",
        tickvals=x_ticks,
        ticktext=[nl_num(v) for v in x_ticks],
        range=[float(x_ticks[0]), float(x_ticks[-1])],
        gridcolor="#e8e8e8",
        zeroline=False,
    ),
    yaxis=dict(
        title="Procentueel resultaat (%)",
        tickmode="array",
        tickvals=y_ticks_sc,
        ticktext=[nl_num(v) for v in y_ticks_sc],
        range=[float(min(y_ticks_sc)), float(y_top)],
        gridcolor="#e8e8e8",
        zeroline=False,
    ),
)

st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)
st.subheader("📍 Procentueel marktaandeel versus procentueel resultaat")
st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)
st.caption(
    "X-as: procentueel marktaandeel (% van totale premie). Y-as: procentueel resultaat "
    "(winst/verlies als % van de premie). Stippellijn = break-even (0%). "
    "De y-as loopt altijd 1 procentpunt boven de hoogste uitkomst."
)
st.plotly_chart(fig3, use_container_width=True, config={"displayModeBar": False})
