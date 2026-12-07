export function deskLabel(symbol: string): string {
  if (symbol.endsWith(".HK")) {
    const core = symbol.slice(0, -3).replace(/^0+/, "") || "0";
    return `${core} HK`;
  }
  if (symbol.endsWith(".L")) return `${symbol.slice(0, -2)} LN`;
  if (symbol.endsWith(".AS")) return `${symbol.slice(0, -3)} NA`;
  if (symbol.endsWith(".DE")) return `${symbol.slice(0, -3)} GR`;
  if (symbol.endsWith(".PA")) return `${symbol.slice(0, -3)} FP`;
  if (symbol.endsWith(".T")) return `${symbol.slice(0, -2)} JP`;
  if (symbol.startsWith("^")) return `${symbol.slice(1)} Index`;
  if (symbol.endsWith("=X")) return `${symbol.slice(0, -2)} Curncy`;
  if (symbol.endsWith("=F")) return `${symbol.slice(0, -2)} Comdty`;
  if (symbol.endsWith("-USD")) return `${symbol.slice(0, -4)} Curncy`;
  return `${symbol} US`;
}
