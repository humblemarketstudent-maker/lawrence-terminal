import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { periodMove } from "./period.ts";

describe("GP period return", () => {
  it("measures first close to last close and the period range", () => {
    const move = periodMove([
      { time: 1, open: 10, high: 12, low: 9, close: 10, volume: 1 },
      { time: 2, open: 10, high: 15, low: 8, close: 11, volume: 1 },
    ]);
    assert.equal(move.change, 1);
    assert.equal(move.changePct, 10);
    assert.equal(move.high, 15);
    assert.equal(move.low, 8);
  });

  it("returns blanks when history is missing", () => {
    assert.deepEqual(periodMove([]), { change: null, changePct: null, high: null, low: null });
    assert.deepEqual(periodMove(null), { change: null, changePct: null, high: null, low: null });
  });
});
