import { createHash, randomUUID } from "node:crypto";
import {
  lstatSync,
  readFileSync,
  realpathSync,
  unlinkSync,
} from "node:fs";
import { basename, dirname, isAbsolute, join } from "node:path";
import { readPlan, projection } from "./org-plan-parser.mjs";
import { MODEL_POLICY_CAPABILITY } from "./org-plan-model-schema.mjs";
import { ensureManagedRoot, writePrivateFile } from "./org-plan-storage.mjs";

// Trusted host assertions are independent: schema support does not prove model
// availability or effective launch settings. Legacy consumers ignore metadata.
export function requireConsumerCapabilities(plan, { consumerAttached = false, consumerCapabilities } = {}) {
  const destination = process.env.GESTALT_MOBILE_ORG_PLAN_STATUS_DIRECTORY ||
    process.env.GESTALT_MOBILE_ORG_PLAN_STATUS_FILE;
  if (!destination && !consumerAttached && consumerCapabilities === undefined) return;
  if (consumerCapabilities !== undefined &&
      (!Array.isArray(consumerCapabilities) || consumerCapabilities.some((value) => typeof value !== "string")))
    fail("consumerCapabilities must be an explicit capability array");
  const capabilities = consumerCapabilities === undefined
    ? (process.env.GESTALT_MOBILE_ORG_PLAN_CAPABILITIES ?? "").split(",")
    : consumerCapabilities;
  if (plan.modelPolicyVersion !== null && !capabilities.includes(MODEL_POLICY_CAPABILITY))
    fail(`Mobile consumer requires ${MODEL_POLICY_CAPABILITY} capability; no plan or status written`);
  const suspended = plan.items.filter((item) => item.level === 1 && item.state === "SUSPENDED");
  if (suspended.length && !capabilities.includes("suspension-v1"))
    fail("Mobile consumer requires suspension-v1 capability; no plan or status written");
  if (suspended.length > 1 && !capabilities.includes("nested-suspension-v1"))
    fail("Mobile consumer requires nested-suspension-v1 capability; no plan or status written");
}

// Preserve the exported compatibility entrypoint used by existing hosts.
export const requireSuspensionCapability = requireConsumerCapabilities;

import {
  chmodThroughPath,
  fail,
  renameStatusThroughPath,
  resolvePlanPath,
} from "./org-plan-files.mjs";

function safeStatusDirectory(path) {
  try {
    const canonicalPath = realpathSync(path);
    // Mobile publishes to <workspace>/.gestalt/status/<sha256(sessionId)>.
    // Other destinations retain the managed directory policy throughout.
    const workspace = dirname(dirname(dirname(canonicalPath)));
    const session = basename(canonicalPath);
    const mobileStatus = /^[a-f0-9]{64}$/.test(session) &&
      canonicalPath === join(workspace, ".gestalt", "status", session);
    ensureManagedRoot(canonicalPath, {
      privateMode: false, create: false,
      workspaceRoot: mobileStatus ? workspace : undefined,
    });
    return canonicalPath;
  } catch (error) {
    if (
      error instanceof Error &&
      error.message === "unsafe status file directory"
    ) {
      throw error;
    }
    fail("unsafe status file directory");
  }
}

function validateStatusTarget(path) {
  try {
    const status = lstatSync(path);
    if (status.isSymbolicLink()) fail("status file must not be a symlink");
    if (!status.isFile()) fail("status file must be a regular file");
  } catch (error) {
    if (!(error && typeof error === "object" && error.code === "ENOENT"))
      throw error;
  }
}

function retainsSupervisionStart(path, planPath) {
  try {
    return readFileSync(path, "utf8") === `${planPath}\n`;
  } catch {
    return false;
  }
}

export function publishStatus(path, reason, options = {}) {
  const directoryInput = process.env.GESTALT_MOBILE_ORG_PLAN_STATUS_DIRECTORY;
  const legacyFile = process.env.GESTALT_MOBILE_ORG_PLAN_STATUS_FILE;
  if (!directoryInput && !legacyFile)
    return { attempted: false, published: false };

  try {
    const planPath = resolvePlanPath(path);
    const plan = readPlan(planPath);
    requireConsumerCapabilities(plan, options);
    projection(plan);
    let directory;
    let targetName;
    let supervisionMarker;
    if (directoryInput) {
      if (!isAbsolute(directoryInput))
        fail("status directory must be absolute");
      directory = safeStatusDirectory(directoryInput);
      const planHash = createHash("sha256").update(planPath).digest("hex");
      targetName = `${planHash}.plan-status.json`;
      if (options.preserveExisting === true)
        supervisionMarker = join(
          directory,
          `${planHash}.supervision-started`,
        );
    } else {
      if (!isAbsolute(legacyFile)) fail("status file must be absolute");
      directory = safeStatusDirectory(dirname(legacyFile));
      targetName = basename(legacyFile);
    }

    const target = join(directory, targetName);
    validateStatusTarget(target);
    if (supervisionMarker) validateStatusTarget(supervisionMarker);
    if (
      supervisionMarker &&
      retainsSupervisionStart(supervisionMarker, planPath)
    ) {
      return {
        attempted: true,
        published: true,
        changed: false,
        path: target,
      };
    }
    const temporary = join(directory, `.${targetName}.tmp.${randomUUID()}`);
    try {
      const record = {
        schemaVersion: 1,
        planPath,
        reason,
        updatedAt: new Date().toISOString(),
        ...(plan.modelPolicyVersion === null ? {} : {
          modelPolicyVersion: plan.modelPolicyVersion,
          requiredCapabilities: [MODEL_POLICY_CAPABILITY],
        }),
      };
      writePrivateFile(temporary, `${JSON.stringify(record)}\n`);
      chmodThroughPath(temporary, 0o600);
      renameStatusThroughPath(temporary, target);
      if (supervisionMarker) {
        const markerTemporary = join(
          directory,
          `.${basename(supervisionMarker)}.tmp.${randomUUID()}`,
        );
        try {
          writePrivateFile(markerTemporary, `${planPath}\n`);
          chmodThroughPath(markerTemporary, 0o600);
          renameStatusThroughPath(markerTemporary, supervisionMarker);
        } catch (error) {
          try {
            unlinkSync(markerTemporary);
          } catch {}
          throw error;
        }
      }
    } catch (error) {
      try {
        unlinkSync(temporary);
      } catch {}
      throw error;
    }
    return { attempted: true, published: true, changed: true, path: target };
  } catch (error) {
    return {
      attempted: true,
      published: false,
      warning: error instanceof Error ? error.message : String(error),
    };
  }
}
