import assert from "node:assert/strict";
import { test } from "node:test";

import { computePlan } from "./calculator.ts";
import { formatINR, formatINRPrecise } from "./format.ts";

const DENOMINATIONS = [
  10000, 50000, 100000, 200000, 500000, 1000000, 1500000, 2000000, 5000000, 7500000, 10000000,
];

test("computes 24 instalments for each denomination with exact total", () => {
  for (const amount of DENOMINATIONS) {
    const plan = computePlan(amount, 24, 1, "2026-01-01");
    assert.equal(plan.count, 24);
    assert.equal(plan.schedule.length, 24);
    const sum = plan.schedule.reduce((acc, row) => acc + Math.round(row.amount * 100), 0);
    assert.equal(sum, Math.round(amount * 100));
    assert.equal(Math.round(plan.total * 100), Math.round(amount * 100));
    // final instalment absorbs rounding
    const monthlyPaise = Math.round((amount * 100) / 24);
    const expectedFinal = amount * 100 - monthlyPaise * 23;
    assert.equal(Math.round(plan.final * 100), expectedFinal);
    assert.equal(Math.round(plan.monthly * 100), monthlyPaise);
  }
});

test("10 lakh example matches expected rounding", () => {
  const plan = computePlan(1000000, 24, 1, "2026-01-01");
  assert.equal(plan.monthly, 41666.67);
  assert.equal(plan.final, 41666.59);
  assert.equal(plan.total, 1000000);
  assert.equal(plan.schedule[0].amount, 41666.67);
  assert.equal(plan.schedule[22].amount, 41666.67);
  assert.equal(plan.schedule[23].amount, 41666.59);
});

test("schedule uses cooling period and monthly dates", () => {
  const plan = computePlan(100000, 24, 1, "2026-01-15");
  // computePlan normalizes to first-of-month for stable schedules
  assert.equal(plan.schedule[0].due_date, "2026-02-01");
  assert.equal(plan.schedule[1].due_date, "2026-03-01");
  assert.equal(plan.schedule[23].due_date, "2028-01-01");
});

test("indian currency formatting", () => {
  assert.equal(formatINR(100000), "₹1,00,000");
  assert.equal(formatINR(10000000), "₹1,00,00,000");
  assert.equal(formatINRPrecise(41666.67), "₹41,666.67");
  assert.equal(formatINRPrecise(41666.59), "₹41,666.59");
  assert.equal(formatINRPrecise(1000000), "₹10,00,000.00");
});
