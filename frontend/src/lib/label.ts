import { ASIA_INDEX_SYMBOLS } from "./breadth.ts";

const ASIA_INDEX = new Set<string>(ASIA_INDEX_SYMBOLS);

const SUFFIX_EXCHANGE: Record<string, string> = {
  HK: "HK",
  L: "LN",
  AS: "NA",
  DE: "GR",
  PA: "FP",
  T: "JP",
  SS: "CG",
  SZ: "CS",
  NS: "IN",
  BO: "IB",
  TO: "CT",
  SW: "SE",
  AX: "AU",
  TW: "TT",
  KS: "KP",
  KQ: "KQ",
  MI: "IM",
  SR: "AB",
  MC: "SM",
  SI: "SP",
  ST: "SS",
  BR: "BB",
  SA: "BS",
  MX: "MM",
  CO: "DC",
  F: "GF",
  OL: "NO",
  VN: "VN",
  AE: "DH",
  BK: "TB",
  VI: "AV",
  HE: "FH",
};

export function deskLabel(symbol: string): string {
  if (ASIA_INDEX.has(symbol) || symbol.startsWith("^")) {
    const core = symbol.startsWith("^") ? symbol.slice(1) : symbol;
    return `${core} Index`;
  }
  if (symbol.endsWith("=X")) return `${symbol.slice(0, -2)} Curncy`;
  if (symbol.endsWith("=F")) return `${symbol.slice(0, -2)} Comdty`;
  if (symbol.endsWith("-USD")) return `${symbol.slice(0, -4)} Curncy`;
  const dot = symbol.lastIndexOf(".");
  if (dot > 0) {
    const root = symbol.slice(0, dot);
    const suffix = symbol.slice(dot + 1);
    const code = SUFFIX_EXCHANGE[suffix];
    if (code) {
      const printed = suffix === "HK" ? root.replace(/^0+/, "") || "0" : root;
      return `${printed} ${code}`;
    }
  }
  return `${symbol} US`;
}
