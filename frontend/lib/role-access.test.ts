import assert from "node:assert/strict";
import { test } from "node:test";

import { roleCanAccessPath } from "./role-access.ts";

test("admin paths are limited to the roles shown for each workspace section", () => {
  assert.equal(roleCanAccessPath("SALES", "/admin/purchases"), true);
  assert.equal(roleCanAccessPath("SALES", "/admin/inventory"), false);
  assert.equal(roleCanAccessPath("ACCOUNTS", "/admin/payments/42"), true);
  assert.equal(roleCanAccessPath("ACCOUNTS", "/admin/agents"), false);
  assert.equal(roleCanAccessPath("DOCUMENTS", "/admin/documents"), true);
  assert.equal(roleCanAccessPath("DOCUMENTS", "/admin/purchases"), false);
  assert.equal(roleCanAccessPath("OWNER", "/admin/audit"), true);
});

test("public routes remain available to every signed-in role", () => {
  assert.equal(roleCanAccessPath("CUSTOMER", "/projects"), true);
});
