import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { deskLabel } from "./label.ts";

describe("desk labels", () => {
  it("does not tag non-US listings as US", () => {
    assert.equal(deskLabel("LICI.NS"), "LICI IN");
    assert.equal(deskLabel("UCB.VI"), "UCB AV");
    assert.equal(deskLabel("SUNPHARMA.NS"), "SUNPHARMA IN");
    assert.equal(deskLabel("688235.SS"), "688235 CG");
    assert.equal(deskLabel("AAPL"), "AAPL US");
    assert.equal(deskLabel("0700.HK"), "700 HK");
  });

  it("keeps indices and FX off the US equity label", () => {
    assert.equal(deskLabel("^HSI"), "HSI Index");
    assert.equal(deskLabel("HSTECH.HK"), "HSTECH.HK Index");
    assert.equal(deskLabel("000001.SS"), "000001.SS Index");
    assert.equal(deskLabel("USDJPY=X"), "USDJPY Curncy");
  });
});
