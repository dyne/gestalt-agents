---
name: coding
metadata:
  adaptation_version: "1.0.5"
description: Write, review, or refactor application code and architecture. Use for features, APIs, DDD, bounded contexts, aggregates, Clean/Hexagonal Architecture, vertical slices, ports/adapters, repositories, CQRS, events, and monolith decomposition. Follow existing conventions; apply deeper patterns only when needed. Shell-only work belongs to scripting.
---

# Gestalt Coding

Deliver the requested behavior with explicit business rules, cohesive features,
and boundaries that can be tested. This skill combines strategic and tactical
DDD, Clean/Onion dependency rules, Hexagonal ports and adapters, and Vertical
Slice Architecture. They answer different questions and can be used together;
none is a prerequisite for every feature. No other architecture skill is needed.

## Workflow

Create requested projects and proofs of concept in their durable workspace
destination from the first source file. If that location is full or unwritable,
report the storage problem before writing the only copy elsewhere. For temporary files and parallel
checkouts, allocate a directory under the selected workspace’s `tmp/` with
`context-mode task-dir` (supply the absolute workspace in standalone sessions).
Share it with collaborators; use distinct child paths for concurrent work.
Before handoff, open and test the delivered project from its final path. Check
that source, tests, examples and archives remain usable with scratch absent,
including the targets of symlinks inside delivered directories. Materialize
temporary targets as regular workspace files before claiming delivery.
After delivery, verify the checkout is clean and its commits are retained before
removing it. Use `git worktree remove` for linked worktrees.

For broad/repeated discovery, use scoped `rg` and current source reads. If `rg`
is unavailable, use native text search. Verify repository and path identities
before treating another checkout's example as current local behavior.

In a new checkout or build, run native `context-mode scope [SOURCE]` when
available. Use its checkout as Git's working directory. For read-only Serena
queries, map `checkoutPath` and `relativePath` to `checkout_path` and
`relative_path` when the live schema accepts them. Omit a null checkout path.
For CMake or CTest, use the verified build directory and
pass `--build DIR` when the intended build is elsewhere or ambiguous.
Keep that scope until the checkout or build changes. Without the helper,
resolve the checkout with `git rev-parse --show-toplevel` from the target
directory and verify the build belongs to it before use.

When work reaches a specific existing symbol, use `$gestalt:serena` if the
managed connection is available.
Make the first bounded semantic query when you need a definition, callers, or a
symbol-scoped edit. Reuse verified readiness for subsequent operations on the
same inputs. Use native tools if the needed operation remains unverified.

1. Inspect the requested behavior, current implementation, repository rules,
   tests, and framework conventions. Identify the use case, inputs, observable
   result, business invariants, side effects, and consistency requirements.
   Preserve the user's architecture choice and existing public contracts.
2. Choose the smallest useful design using the table below. For an existing
   system, extend its conventions unless a specific coupling problem justifies
   a local change. State consequential assumptions; ask for domain guidance
   only when an unresolved rule would change behavior.
3. Read the relevant reference in this skill. Model the business rule and use
   case before adding infrastructure abstractions. Implement one complete
   behavior, including validation, error mapping, persistence, and wiring.
4. Exercise the observable contract and relevant failure paths. For a refactor,
   establish existing behavior before extraction and compare it afterward.
5. Report the behavior delivered, design tradeoffs that matter, checks actually
   run, and remaining limitations. For a design-only request, provide the
   proposed boundaries and rationale without making unrequested code changes.

## Choose the design

| Need | Approach | Read when needed |
|---|---|---|
| Simple CRUD or one endpoint/job | A cohesive feature with direct, explicit orchestration; no invented aggregate, repository hierarchy, or event bus | [Feature structure](references/structure.md) |
| Feature-first/VSA codebase or changes scattered across technical layers | Group by business operation; keep validation, handler, DTOs, and tests together | [Feature structure](references/structure.md) |
| Conflicting meanings, service boundaries, legacy integration, build-versus-buy | Model language and bounded contexts; classify subdomains and integration relationships | [Strategic design](references/strategic-design.md) |
| Nontrivial business invariants or competing updates | Entities, value objects, aggregates, policies, repositories, and factories as needed | [Domain model](references/domain-model.md) |
| Framework coupling, multiple entry points, replaceable infrastructure | Use cases with consumer-owned ports, edge adapters, and explicit composition | [Feature structure](references/structure.md) |
| Reliable messages, read/write divergence, long workflows, temporal state | Choose events, outbox, CQRS, sagas, or event sourcing by requirement | [Events and consistency](references/events.md) |
| Testing, architectural review, or incremental extraction | Match tests to boundaries and migrate one behavior at a time | [Verification and migration](references/verification.md) |

## Shared design rules

- Use business language in operations and tests. A bounded context owns its
  meanings; it does not automatically require a separate deployed service.
- Feature organization and dependency direction are independent. A feature can
  contain domain, application, and adapter code when that separation is useful.
  Small slices may remain a few files. Avoid mandatory empty layers.
- In a domain-centered design, domain rules do not import HTTP frameworks,
  database clients, ORM models, or application services. Application code
  orchestrates business behavior through internal contracts; adapters translate
  protocols and persistence. Keep wiring at explicit composition boundaries.
- Put invariants in the model that owns them. Transport shape validation belongs
  at the edge; application authorization and workflow checks belong at the use
  case boundary. Domain policies include authorization only when the rule is
  itself a business concept. Do not confuse authenticated identity with access.
- A repository models an aggregate collection when using DDD, not every table.
  Place its contract beside its consumer: application ports by default, domain
  when it expresses a domain abstraction. Follow one convention consistently.
- Share real business invariants deliberately within a context. Keep feature
  helpers private and share platform plumbing independently. Do not duplicate
  an invariant merely to make slices appear isolated, or extract a generic
  service because two handlers look alike.
- Choose transactions from invariants. Prefer small aggregates and explicit
  coordination across them, but do not replace required atomic consistency with
  eventual consistency to satisfy a slogan. Explain exceptions and concurrency.
- Treat saving data and calling a broker or external API as separate failure
  domains. Use durable coordination, idempotency, and compensation where needed.
  An in-memory event dispatcher alone does not make delivery reliable.

## Review outcomes

For an architectural review, identify concrete violations with source paths,
their effect on behavior/change cost, and the smallest useful correction.
Check language, context boundaries, invariant ownership, dependency direction,
transaction behavior, and testability. Mark non-applicable patterns explicitly;
absence of CQRS, rich entities, or an ACL is not automatically a defect.
Do not assign an arbitrary architecture score unless the user asks for one.

Source attribution and merge decisions: [provenance](references/provenance.md).
