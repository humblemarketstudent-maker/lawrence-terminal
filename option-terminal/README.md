# Option Terminal

A separate dark workstation for eight Hong Kong underlyings:

1. HSI index options
2. HSCEI index options
3. HSTECH options
4. Tencent `0700.HK`
5. Alibaba `9988.HK`
6. Xiaomi `1810.HK`
7. Meituan `3690.HK`
8. HSBC `0005.HK`

This app is not Lawrence's Terminal. Bare codes `700`, `9988`, `1810`, `3690`, and `5` resolve to the Hong Kong listings above.

## What it shows

- Index names open an options view: expiries, calls, puts, strikes, and the prices HKEX actually printed.
- Stock names show the cash quote and the HKEX stock-option chain when that public chain is listed.
- Monthly and weekly expiries are listed together in date order in an expiry dropdown. A weekly expiry is marked `Weekly` so it is distinct from a monthly.
- For the selected expiry, a strike-versus-IV chart plots the implied volatility HKEX already printed on that chain. Calls and puts are separate series. A strike with no published IV is left off the chart.
- If a public chain is missing, the screen says it is unavailable. Strikes, prices, implied volatility, and open interest are never invented.

Quotes and chains come from HKEX public delayed market-data widgets. Weekly contracts use the HKEX weekly HKATS codes (`HSIW`, `HHIW`, `HTIW`, `TCHW`, `ALBW`, `MIUW`, `METW`, `HKBW`). Yahoo Finance is used only as a quote fallback. No API key is required. The page does not claim Bloomberg or Reuters data.

## Run locally

```bash
cd option-terminal/backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8751 --reload
```

```bash
cd option-terminal/frontend
npm install
npm run dev
```

Open [http://127.0.0.1:4318](http://127.0.0.1:4318).

## Docker

From `option-terminal/`:

```bash
docker build -t option-terminal .
docker run --rm -p 10000:10000 -e PORT=10000 option-terminal
```

The process binds `0.0.0.0:$PORT`. Health checks: `/api/health` and `/health`.

This folder is meant to be its own Render web service. Creating that service is a separate step.

## Tests

```bash
cd option-terminal/backend && .venv/bin/pytest
cd option-terminal/frontend && npx tsc -b --noEmit
```
