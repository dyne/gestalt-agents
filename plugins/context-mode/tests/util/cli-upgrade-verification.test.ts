import { describe, test, expect } from "vitest";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

describe("Gestalt context-mode startup", () => {
  test("uses the prepared local runtime without repairing other plugin registries", () => {
    const start = readFileSync(resolve(__dirname, "../../start.mjs"), "utf8");
    expect(start).toContain("verifyPreparedRuntime(");
    expect(start).not.toMatch(/healInstalledPlugins|installed_plugins\.json|heal-installed-plugins/);
  });
});
