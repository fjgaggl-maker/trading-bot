# Trading-Bot (MVP)

Ein Daytrading-Bot in Python zum **Lernen und Testen**: Er läuft Kerze für Kerze durch Kursdaten, erkennt Signale, prüft Risikoregeln und simuliert Trades mit Gebühren und Slippage.

> ⚠️ **Nur Simulation.** Dieses MVP handelt **kein echtes Geld**. Live-Trading ist absichtlich nicht enthalten. Backtest-Ergebnisse sind keine Garantie für Gewinne, und die meisten Daytrader verlieren Geld.

## Funktionen

- **Strategie:** EMA-Cross (9/21) mit Trendfilter (EMA 50) und RSI-Filter, Stop-Loss über ATR, Take-Profit mit Chance-Risiko 2:1
- **Risikomanagement (nicht abschaltbar):** max. 1 % Risiko pro Trade, Stopp bei -3 % Tagesverlust, max. 3 offene Positionen, max. 10 Trades pro Tag, alle Positionen schließen vor Handelsschluss
- **Backtest** mit Aufteilung in Trainings- und Testzeitraum (zeigt Overfitting) und Equity-Kurve als PNG
- **Paper-Modus** mit Log jedes Trades
- **Kill-Switch:** Liegt eine Datei `STOP` im Projektordner, startet der Bot nicht
- **Broker-Schnittstelle** (`Broker`), damit später echte Broker-Anbindungen ergänzt werden können

## Installation

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Nutzung

```bash
python main.py sample      # Zufalls-Beispieldaten erzeugen (data/sample.csv)
python main.py backtest    # Backtest + reports/equity_test.png
python main.py paper       # Paper-Simulation mit Trade-Log
pytest                     # Tests
```

Eigene Daten: CSV mit den Spalten `timestamp,open,high,low,close,volume` und den Pfad in `config.yaml` unter `data.csv_path` eintragen.

## Konfiguration

Alle Werte stehen in `config.yaml` (Strategie, Risiko, Gebühren). API-Schlüssel gehören **nur** in eine lokale `.env` (Vorlage: `.env.example`). Die `.env` ist in `.gitignore` eingetragen und wird nie hochgeladen.

## Projektstruktur

```
main.py                 Einstiegspunkt (CLI)
config.yaml             Einstellungen
src/tradingbot/
  indicators.py         EMA, RSI, ATR
  strategy.py           Signale
  risk.py               Positionsgröße und Limits
  broker.py             Broker-Schnittstelle + PaperBroker
  engine.py             Simulation und Kennzahlen
  data.py               CSV laden, Beispieldaten erzeugen
tests/                  pytest-Tests
```

## Ideen für später

- Echte Kursdaten per API (z. B. Alpaca oder ccxt)
- Weitere Strategien (Breakout mit Support/Resistance)
- Chart-Analyse per Claude-Vision als Zweitmeinung
- Telegram-Benachrichtigungen und Tagesreport

## Lizenz

MIT, siehe [LICENSE](LICENSE).
