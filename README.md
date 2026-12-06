# Insurance-Market-Simulation
Game in Dutch that simulates the expected profitability and market share of insurers in the market based on varying pricing assumptions.

# Verzekeringsmarkt Simulatie 

Een interactief simulatiespel dat inzicht geeft in de dynamiek van een transparante verzekeringsmarkt. 

> **Let op:** Dit is een **educatief leerspel** en geen voorspellend rekenmodel.

## Wat kun je simuleren?
Door te variëren met verschillende marktvariabelen ontdek je direct hoe premie-inschattingen, concurrentie, marktaandeel en financiële resultaten elkaar beïnvloeden. 

Je kunt zelf de volgende parameters aanpassen:
* **Marktstructuur:** Het aantal actieve verzekeraars.
* **Prijsstelling:** Het basispremieniveau en de risico-opslagen van verzekeraars.
* **Onzekerheid:** De onzekerheid bij het vaststellen van de juiste premie.
* **Klantgedrag:** De wijze waarop klanten kiezen tussen de goedkoopste aanbieders.


## Wat het spel doet

Het spel start met het kiezen van een aantal verzekeraars. Elke verzekeraar maakt een inschatting van de precies dekkende premie voor een risico. Die inschatting is random normaal verdeeld rondom de ware (precies dekkende) premie, met een instelbare standaardafwijking. Het proces herhaalt zich een aantal keren, op basis van het aantal ingestelde herhalingen; bij elke herhaling kiest een klant automatisch en willekeurig voor een van de goedkoopste verzekeraars.

Per herhaling:

1. **Premie-inschatting** — elke verzekeraar schat de premie in rondom de ware premie.
2. **Aangeboden premie** — elke verzekeraar past een eigen procentuele risico-opslag toe op die inschatting.
3. **Klantkeuze** — de klant kiest uniform random één verzekeraar uit de goedkoopste aanbieders.

Na alle herhalingen heeft elke verzekeraar een aantal gewonnen polissen, een premieomzet en een verwachte schade. Het verschil tussen premieomzet en verwachte schade is het resultaat (winst of verlies).

## Wat je leert

- Een **hogere risico-opslag** verkleint de kans om in de goedkoopste groep te vallen (minder polissen), maar verhoogt de marge per polis.
- Een **lagere risico-opslag** levert meer marktaandeel op, tegen een lagere marge.
- De **spreiding** van de premie-inschatting bepaalt hoe vaak een verzekeraar toevallig in de goedkoopste groep valt.
- Iedere **individuele verzekeraar** draait afhankelijk van de gekozen risico-opslag en de nauwkeurigheid in de premiebepaling, winst of verlies.
- De **markt als geheel** kan afhankelijk van de parameterinstellingen zowel winst als verlies draaien.
- De **kunst van het verzekeren** bestaat uit het bepalen van die risico-opslag die het marktaandeel en/of winst van de verzekeraar maximaliseert.

## Parameters

| Parameter | Betekenis |
|---|---|
| `N` | Aantal verzekeraars |
| `P` | Zuivere risicopremie en verwachte schade per polis (`P > 0`) |
| `s` | Absolute standaardafwijking van de premie-inschatting (`s >= 0`) |
| `b` | Aantal goedkoopste verzekeraars waaruit de klant kiest (`1 <= b <= N`) |
| `t` | Aantal herhalingen en dus het aantal klanten/polissen |
| `S_n` | Seed voor de premie-inschattingen |
| `S_b` | Seed voor de klantkeuzes |
| `r_m` | Risico-opslag van verzekeraar `m` (standaard 10%, bereik 0–30%) |

De standaardafwijking `s` is absoluut en heeft dezelfde eenheid als `P`. De risico-opslag is een fractie: bijvoorbeeld `0,10` staat voor 10%.

## Uitkomsten

Per verzekeraar, na `t` herhalingen:

- **Aantal polissen** — het aantal gewonnen klanten.
- **Premie gesloten** — de totale premieomzet.
- **Verwachte schade** — het aantal polissen maal de ware premie.
- **Resultaat** — premieomzet minus verwachte schade (winst of verlies).
- **Winst/verlies %** — resultaat als percentage van de premie.
- **Marktaandeel** — aandeel in de totale premieomzet in de markt.

Daarnaast toont de app een markt-totaal (inclusief gewogen gemiddelde risico-opslag), een ranglijst op resultaat, een staafgrafiek van premie versus schade, een pie-chart van het marktaandeel en een scatter van marktaandeel versus procentueel resultaat.

## Reproduceerbaarheid

De simulatie is volledig deterministisch gegeven de invoer en de seeds. Dezelfde invoer levert altijd dezelfde tabellen en grafieken. Dit maakt het spel geschikt voor onderwijs en demonstraties: sla een scenario op en reproduceer het later exact.

De uitkomst wordt bepaald door de invoer `N`, `P`, `s`, `b`, `t`, de seeds `S_n` en `S_b`, en de risico-opslagen `r_1` tot en met `r_N`. Dezelfde invoer geeft dezelfde uitkomst, mits dezelfde implementatie en random number generator worden gebruikt.

## Wiskundige onderbouwing

De volledige modelbeschrijving, inclusief definities, formules, verwachtingswaarden, aannames en beperkingen, staat in het afzonderlijke document:

[**Mathematical Documentation (PDF)**](docs/Mathematical_Documentation.pdf)

## Disclaimer

Dit spel is **uitsluitend educatief**. Het model bevat onder meer geen werkelijke schadeverdelingen, klantheterogeniteit, klantloyaliteit, herverzekering of solvabiliteitsmodellering. De verwachte schade per polis is in het model gelijk aan `P`, maar de geselecteerde premie-inschattingen zijn niet noodzakelijk gemiddeld gelijk aan `P`. Daarom mag niet zonder nadere analyse worden aangenomen dat de markt of iedere verzekeraar gemiddeld break-even draait. **De uitkomsten zijn illustratief en niet voorspellend voor werkelijke verzekeringsmarkten.**

## Installatie en gebruik

```bash
pip install -r requirements.txt
streamlit run streamlit_app.py

