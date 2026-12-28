import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { recentTicker } from "./command.ts";

describe("recentTicker", () => {
  it("keeps a bare ticker", () => {
    assert.equal(recentTicker("9988.HK"), "9988.HK");
    assert.equal(recentTicker("NVDA"), "NVDA");
    assert.equal(recentTicker("^GSPC"), "^GSPC");
    assert.equal(recentTicker("0700 HK"), "0700 HK");
  });

  it("drops a trailing function code", () => {
    assert.equal(recentTicker("9988.HK N"), "9988.HK");
    assert.equal(recentTicker("NVDA DES"), "NVDA");
    assert.equal(recentTicker("9988.HK <N>"), "9988.HK");
  });

  it("drops a leading function code", () => {
    assert.equal(recentTicker("DES ^GSPC"), "^GSPC");
    assert.equal(recentTicker("N 0700.HK"), "0700.HK");
    assert.equal(recentTicker("<DES> ^GSPC"), "^GSPC");
  });

  it("keeps a single token even when it matches a function code", () => {
    assert.equal(recentTicker("N"), "N");
    assert.equal(recentTicker("DES"), "DES");
  });
});
