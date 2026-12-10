import { createCodexRoutingReminder } from "../routing-block.mjs";
import { createToolNamer } from "../core/tool-naming.mjs";

process.stdout.write(createCodexRoutingReminder(createToolNamer("codex")) + "\n");
