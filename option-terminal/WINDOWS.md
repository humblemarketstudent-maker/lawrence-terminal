# Windows setup for IBKR

Option Terminal reads option quotes from Interactive Brokers on this PC. The default is Client Portal Gateway at `https://127.0.0.1:5000`. TWS is optional.

## Client Portal Gateway (preferred)

1. Install Java if `java -version` is not already available.
2. Download the Client Portal Gateway from Interactive Brokers and unzip it.
3. In that folder, run:

```bat
bin\run.bat root\conf.yaml
```

4. Open `https://localhost:5000` and log in. The browser warning is the gateway's local certificate.
5. Start Option Terminal on the same PC. Leave host `127.0.0.1` and port `5000`.
6. Live Hong Kong stock and derivative quotes need the matching IBKR market-data subscriptions.

If the gateway is stopped or not logged in, every option quote stays blank and the header says `IBKR DISCONNECTED`.

## TWS

1. Start TWS or IB Gateway and log in.
2. Open Global Configuration → API → Settings.
3. Enable ActiveX and Socket Clients.
4. Use port `7496` for a live session or `7497` for paper, unless you changed the socket port.
5. In Option Terminal, set transport to TWS, host `127.0.0.1`, and that port, then Apply.

Option Terminal connects read-only. It does not place orders.

## If Option Terminal runs in Docker on this PC

The container cannot use its own `127.0.0.1` to reach the gateway. Set the host to `host.docker.internal` and keep port `5000`.
