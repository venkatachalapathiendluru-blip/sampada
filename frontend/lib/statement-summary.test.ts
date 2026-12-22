import assert from "node:assert/strict";
import { test } from "node:test";

import { formatStatementSummary } from "./statement-summary.ts";

test("formats an object summary into labelled text", () => {
  assert.equal(
    formatStatementSummary({ opening_balance: "0.00", closingBalance: "12500.50", count: 3 }),
    "Opening Balance: 0.00 · Closing Balance: 12500.50 · Count: 3",
  );
});

test("formats nested objects and arrays without crashing", () => {
  assert.equal(
    formatStatementSummary({
      totals: { verified_amount: "5000.00" },
      notes: ["first", "second"],
    }),
    "Totals: Verified Amount: 5000.00 · Notes: first, second",
  );
});

test("handles empty, null, and primitive summaries", () => {
  assert.equal(formatStatementSummary({}), "—");
  assert.equal(formatStatementSummary(null), "—");
  assert.equal(formatStatementSummary(undefined), "—");
  assert.equal(formatStatementSummary("  "), "—");
  assert.equal(formatStatementSummary("Plain text"), "Plain text");
  assert.equal(formatStatementSummary(42), "42");
});

test("drops empty nested values", () => {
  assert.equal(formatStatementSummary({ closing_balance: "", count: 0 }), "Count: 0");
});
