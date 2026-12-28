import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { compareWatchSort } from "./watchSort.ts";

function order(values: Array<number | null>, direction: 1 | -1): Array<number | null> {
  return values
    .map((value, index) => ({ value, index }))
    .sort((a, b) => compareWatchSort(a.value, b.value, direction, a.index, b.index))
    .map((row) => row.value);
}

describe("watchlist percent-change sort", () => {
  it("puts the largest gains first and keeps missing quotes at the end", () => {
    assert.deepEqual(order([0.95, null, 2.87, -0.32, null, 1.4], -1), [2.87, 1.4, 0.95, -0.32, null, null]);
  });

  it("puts the largest losses first and keeps missing quotes at the end", () => {
    assert.deepEqual(order([0.95, null, 2.87, -0.32, null, 1.4], 1), [-0.32, 0.95, 1.4, 2.87, null, null]);
  });

  it("treats a flat 0% move as a real value", () => {
    assert.deepEqual(order([null, 0, -1.2, 0.4], -1), [0.4, 0, -1.2, null]);
    assert.deepEqual(order([null, 0, -1.2, 0.4], 1), [-1.2, 0, 0.4, null]);
  });
});
