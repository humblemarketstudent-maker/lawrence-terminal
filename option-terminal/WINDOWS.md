# Start Option Terminal on Windows

This copy runs on the same Windows PC as Trader Workstation. It does not need an administrator, and it does not need Python or Node installed.

## Start

1. Unzip the Option Terminal folder.
2. Open Trader Workstation and log in to the paper trading account. Leave it open.
3. Double-click **Start Option Terminal.bat**.
4. This start file closes an older Option Terminal on port 8751. If 8751 stays busy, it starts on port 8765.
5. Chrome opens Option Terminal. Keep the black window open while you use it. Do not click inside the black window.

The terminal looks for Trader Workstation paper trading on this PC at `127.0.0.1` port `7497`.

If quotes stay blank, turn on the Trader Workstation socket:

1. In Trader Workstation, open **File**, then **Global Configuration**, then **API**, then **Settings**.
2. Tick **Enable ActiveX and Socket Clients**.
3. Leave the socket port at `7497` for paper trading.
4. Untick **Read-Only API** only if Trader Workstation refuses the connection. Option Terminal itself never places orders.
5. Click OK, then refresh Option Terminal.

## Other ports

- Live Trader Workstation usually uses port `7496`. Change the port in the Option Terminal header and click Apply.
- Client Portal Gateway uses port `5000`. Choose Client Portal Gateway in the header and click Apply.

## What the screen means

- **NOT CONNECTED** means Trader Workstation is not connected. Option quotes stay blank. The screen does not say LIVE or DELAYED.
- Until live market data is turned on, Option Terminal shows the delayed IBKR quotes Trader Workstation returns and labels the screen **DELAYED**. Those quotes stay visible. They are not hidden and they are not called live.
- If IBKR reports **DELAYED** or **FROZEN_DELAYED**, the screen says **DELAYED**.
- When Trader Workstation marks the quotes **REALTIME**, the screen labels them **LIVE**.
- The main screen shows one underlying. Use the underlying dropdown to switch. Only that chain is loaded.
- When IBKR returns the underlying price, the chain shows strikes within 10% of that latest price and requests quotes only for those strikes. The range moves when the underlying price moves.
- The expiry dropdown keeps a rolling three-month window from today. Passed expiries and later expiries are left out, and quotes are not requested for them.
- The graph under the chain is Strike versus IV for the selected expiry. It is larger than a compact strip. Strike is across the bottom and IV is up the side. Calls and puts use separate colors. Enlarge graph opens that graph in its own panel, large enough to read on Windows Chrome. Back to option chain returns to the chain. The graph uses only IV that IBKR returned.
- Option Terminal does not use delayed HKEX option quotes, and it does not invent prices, strikes, implied volatility, or open interest.
- Short-sell figures are skipped if those public reports do not load. The rest of the screen still opens.
