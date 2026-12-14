import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { countsTowardBreadth } from "./breadth.ts";

const NON_CARET = ["000001.SS", "399001.SZ", "399006.SZ", "000688.SS", "000905.SS", "HSTECH.HK", "PSEI.PS", "ASEAN40.FGI"];

describe("book breadth", () => {
  it("does not count Asia indices that are not tagged as indexes", () => {
    for (const symbol of NON_CARET) {
      assert.equal(countsTowardBreadth(symbol, "equity"), false);
    }
    assert.equal(countsTowardBreadth("^HSI", "equity"), false);
    assert.equal(countsTowardBreadth("AAPL", "equity"), true);
    assert.equal(countsTowardBreadth("7203.T", "equity"), true);
  });
});
