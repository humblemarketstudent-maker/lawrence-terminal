/** Null quotes stay after every real value, in both sort directions. */
export function compareWatchSort(
  left: number | string | null,
  right: number | string | null,
  direction: 1 | -1,
  bookIndexLeft: number,
  bookIndexRight: number,
): number {
  if (left == null && right == null) return bookIndexLeft - bookIndexRight;
  if (left == null) return 1;
  if (right == null) return -1;
  if (typeof left === "string" && typeof right === "string") {
    const compared = left.localeCompare(right) * direction;
    return compared || bookIndexLeft - bookIndexRight;
  }
  const compared = (Number(left) - Number(right)) * direction;
  return compared || bookIndexLeft - bookIndexRight;
}
