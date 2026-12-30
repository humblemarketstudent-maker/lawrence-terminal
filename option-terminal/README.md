# Option Terminal

A separate dark workstation for eight Hong Kong underlyings:

1. HSI index options — IBKR conid `1328298` on HKFE
2. HSCEI / HHI index options — IBKR conid `26792275`
3. HSTECH options — IBKR conid `439670885`
4. Tencent `0700.HK` — IBKR conid `152791428`
5. Alibaba `9988.HK` — IBKR conid `391638829`
6. Xiaomi `1810.HK` — IBKR conid `323608988`
7. Meituan `3690.HK` — IBKR conid `332623976`
8. HSBC `0005.HK` — IBKR conid `1616390`

This app is not Lawrence's Terminal. Bare codes `700`, `9988`, `1810`, `3690`, and `5` resolve to the Hong Kong listings above.

## What it shows

- The main screen shows one underlying's option chain. An underlying dropdown switches among HSI, HSCEI, HSTECH, Tencent, Alibaba, Xiaomi, Meituan, and HSBC.
- Only the selected underlying is loaded. The underlying price and the listed strikes appear first, then option quotes fill in as IBKR returns them.
- When IBKR returns a current underlying price, the chain shows strikes from 10% below that price through 10% above it. The range is recalculated from the latest IBKR underlying price each time the chain loads. The price is the underlying's IBKR last trade. A previous close is used only when IBKR returns no current underlying price. Strikes outside that range are not quoted. If IBKR returns no underlying price, the chain does not invent a spot or a strike range.
- HSCEI option quotes use IBKR contract 26792275. IBKR names that contract HHI.HK. The trading class remains HHI.
- The chain keeps calls on the left, strike and expiry in the middle, and puts on the right. On both sides the columns are Bid, Ask, Last, Volume, OI, IV. A field stays blank when IBKR does not return it.
- IV is the implied volatility IBKR returns with the option quote. The terminal does not calculate IV. A missing IV stays blank.
- The expiry dropdown lists monthly and weekly expiries from IBKR inside a rolling three-month window from today. Expiries that have passed, and expiries after today plus three months, are left out. On 30 Dec 2026 that keeps expiries through 30 Mar 2027. On the next day the window moves forward, drops the passed expiry, and includes a newly listed expiry only when IBKR returns it inside the new window. Weeklies are marked `Weekly`. Quotes are not requested for the excluded expiries.
- The graph under the chain is Strike versus implied volatility for the selected expiry. It is larger than a compact strip: strike is across the bottom and IV is up the side. Calls and puts are drawn separately. Enlarge graph opens that same graph in its own panel. Back to option chain returns to the chain. The chart plots only implied volatility IBKR printed for that strike. A missing IV is left off the chart.
- Chart, news, info opens the underlying chart, news, info, and recent trading. Stock views also show fundamentals and short-sell figures.
- Short-sell figures come from the live HKEX daily short-selling turnover report, the stock's HKEX daily turnover, and the SFC weekly aggregated short-position CSV. Each figure keeps its report date. If today's HKEX short-selling page is not published yet, the latest published daily report is shown with that report's date.

## Quotes

Option bid, ask, last, volume, open interest, and implied volatility come from IBKR Trader Workstation or Client Portal Gateway on the Windows PC. The default target is TWS paper trading at `127.0.0.1:7497`. Live TWS port `7496` and Client Portal Gateway port `5000` can be selected in the header.

When Trader Workstation is not connected, quotes stay blank and the screen says **NOT CONNECTED**. It does not claim the data is live or delayed. Until live market data is turned on, the terminal shows the delayed IBKR quotes TWS returns and labels the chain screen and the underlying view **DELAYED**. If IBKR reports `DELAYED` or `FROZEN_DELAYED`, the label is **DELAYED**. When IBKR marks the quotes `REALTIME`, the label is **LIVE**. There is no delayed HKEX option-quote fallback. Prices, implied volatility, and open interest are never invented.

A portable Windows zip can be built with `python3 option-terminal/windows/build_portable.py`. Unzip it and double-click `Start Option Terminal.bat`. That package needs no administrator install and no separate Python or Node install.

Underlying chart, news, fundamentals, and short-sell reports use public sources and are labeled as such. They are not option quotes.

Windows setup notes are in [WINDOWS.md](WINDOWS.md).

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

Optional environment variables:

- `IBKR_TRANSPORT` — `tws` (default) or `cpgateway`
- `IBKR_HOST` — default `127.0.0.1`
- `IBKR_PORT` — default `7497` for TWS paper trading, or `5000` when transport is `cpgateway`. Live TWS usually uses `7496`.
- `IBKR_CLIENT_ID` — TWS client id, default `19`
- `IBKR_SCHEME` — `https` (default) or `http`

## Docker

From `option-terminal/`:

```bash
docker build -t option-terminal .
docker run --rm -p 10000:10000 -e PORT=10000 -e IBKR_HOST=host.docker.internal -e IBKR_PORT=5000 option-terminal
```

The process binds `0.0.0.0:$PORT`. Health checks: `/api/health` and `/health`.

This folder is meant to be its own Render web service. Creating that service is a separate step. A hosted container cannot see Client Portal Gateway on your Windows PC unless that gateway is reachable from the container, which it normally is not. Run Option Terminal on the same Windows PC as Gateway or TWS.

## Tests

```bash
cd option-terminal/backend && .venv/bin/pytest
cd option-terminal/frontend && npx tsc -b --noEmit
```
