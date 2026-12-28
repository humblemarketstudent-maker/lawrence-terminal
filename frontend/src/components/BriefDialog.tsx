import { useState } from "react";
import { useTerminal } from "../context/TerminalContext.tsx";
import { Button } from "./ui/button.tsx";
import { Modal } from "./ui/dialog.tsx";

export function BriefDialog() {
  const { briefOpen, setBriefOpen, brief, briefLoading, openBrief } = useTerminal();
  const [copied, setCopied] = useState(false);
  return (
    <Modal open={briefOpen} onOpenChange={setBriefOpen} title="MORNING BRIEF">
      <div className="flex items-center gap-2 border-b border-border px-3 py-2">
        <Button variant="amber" onClick={() => void openBrief()} disabled={briefLoading}>
          {briefLoading ? "Generating" : "Regenerate"}
        </Button>
        <Button
          variant="outline"
          onClick={() => {
            if (!brief) return;
            void navigator.clipboard.writeText(brief.markdown).then(() => {
              setCopied(true);
              window.setTimeout(() => setCopied(false), 1200);
            });
          }}
        >
          {copied ? "Copied" : "Copy"}
        </Button>
        {brief?.sample ? <span className="text-[10px] text-amber">Includes fixture data</span> : <span className="text-[10px] text-up">Desk cache</span>}
      </div>
      <pre className="whitespace-pre-wrap px-4 py-3 text-[12px] leading-relaxed text-foreground">{brief?.markdown ?? "Generating the note…"}</pre>
    </Modal>
  );
}

export function HelpDialog() {
  const { helpOpen, setHelpOpen } = useTerminal();
  const rows = [
    ["/", "Focus the command bar"],
    ["Enter", "Run the highlighted command, or the text you typed"],
    ["Tab", "Complete the highlighted command"],
    ["F2", "DES company view"],
    ["F3", "GP chart"],
    ["F4", "FA financials"],
    ["F5", "N news"],
    ["F6", "DVD dividends"],
    ["F7", "EE earnings estimates"],
    ["F8", "ANR analyst recommendations"],
    ["F9", "ECO calendar, on the right of the command bar"],
    ["OMON", "Options chain for the typed ticker. Bare Hong Kong codes such as 700 map to 0700.HK."],
    ["WMI", "World cash equity index monitor across Asia and other regions"],
    ["CB COT", "Bottom panel: central banks, CFTC positioning. They do not change the company function."],
    ["1 2 3 4", "Switch workspace layout"],
    ["R", "Force-refresh feeds"],
    ["Esc", "Close the reader, brief, or help"],
    ["?", "Show this card"],
    ["Find", "Watchlist Find: type a ticker or name, arrows move, Enter opens, Esc clears"],
    ["Sort", "Watchlist headers sort ticker, last, change, volume, and market cap. Click Chg% to toggle high-to-low and low-to-high percent change. Names with no quote stay at the end. Cap sorts in USD. The printed cap is in the quote currency. Book restores list order."],
    ["CSV", "Watchlist CSV exports the rows on screen, including a filtered Find."],
    ["Breadth", "ADV, DEC, UNC, and average percent change cover quoted equities in the book."],
    ["Recents", "Symbols you opened. Click one to reopen it in the current function."],
    ["MKT", "Benchmarks, equity movers, and G10 FX sit under the function strip"],
  ];
  return (
    <Modal open={helpOpen} onOpenChange={setHelpOpen} title="KEYS">
      <table className="w-full text-[12px]">
        <tbody>
          {rows.map(([key, help]) => (
            <tr key={key} className="border-b border-border">
              <td className="px-3 py-2 text-amber">{key}</td>
              <td className="px-3 py-2 text-muted">{help}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </Modal>
  );
}
