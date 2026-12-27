# Chapter 9: Naming, Structure, and Size of a Spec

Picture a release readiness meeting at Meridian where someone asks a question that should have a one-word answer: "Which spec is current for tiered subscription upgrades?" Three people answer at once, and no two answers match. The engineer who built the feature points to a shared document titled "Subscription Upgrade — Design v3," last edited eight months ago, before two rounds of scope changes that never made it back into the document. The product manager points to a wiki page called "Billing Tiers Overview," which states the business rule correctly but has never mentioned an error code in its life. The on-call engineer, the one who actually has to answer a page about this feature at two in the morning, points to a file in the repository, `specs/modules/billing/SPEC-BILL-017-tiered-subscription-upgrade.md`, and admits that it has not been updated since before the feature's last two production incidents.

All three documents are, in some sense, real. None of them is authoritative, because authority was never assigned to any single one of them, and a specification with no fixed location, no stable identity, and no way to tell a stale copy from a current one is not a specification a team can build a discipline around — it is three opinions wearing the same subject line. The meeting spends its first fifteen minutes reconciling the three documents by hand before it can spend a single minute discussing whether the release is actually ready.

Every convention in this chapter exists to make that fifteen minutes impossible to need. A specification needs an identity that survives edits, a location every tool and every person can find without asking, a header that states its own status and version without anyone having to infer them from a modification date, a fixed shape so a reader always knows which section holds which kind of statement, and a size limit that keeps any one document from becoming its own reconciliation problem. None of this is bureaucracy for its own sake. It is the minimum structure that makes "which spec is current" a question a filename and three lines of front matter can answer, rather than a question that needs a meeting.

## 9.1 Spec identifiers

Every specification in this book carries an identifier of the form `SPEC-<DOMAIN>-<NNN>`: a three-to-five-letter uppercase domain code, and a zero-padded three-digit number scoped to that domain. `SPEC-PAY-042` is the forty-second specification assigned within the Payments domain; `SPEC-ACCT-003` is the third within Accounts. The domain code maps to a bounded context, usually the same boundary a team owns, and it is exactly the boundary Chapter 8's Single Responsibility Spec principle already argued a specification should never cross.

The identifier, once assigned, is immutable in two distinct senses, and both matter. First, the pairing between an ID and its subject never changes: `SPEC-PAY-042` will mean "Transaction Confirmation Notifications" for as long as the document exists in any form, including deprecated. Nobody repurposes an old ID for an unrelated new specification, the way nobody reissues a retired jersey number to a different player on the same team — the number carries history, and reusing it would make every old reference ambiguous. Second, and just as important, retiring a specification retires its number along with it: the next new specification in the Payments domain gets the next number in the sequence, never a second attempt at an old one, even if the old one was deprecated the same week it was written. An identifier is a permanent name for a permanent slot in history, not a reusable label.

That permanence is what makes section addressing possible, and section addressing is the payoff that justifies the whole scheme. `SPEC-PAY-042 §3` names one thing, forever, as long as the document's section numbering does not change — and 9.4 fixes that numbering for the whole book specifically so it never has to. A review comment, a commit message, or a failed test can cite `SPEC-ACCT-003 §4` the way a legal brief cites a section of a statute, and the citation stays valid across every future edit to the surrounding prose, because the target is a number, not a sentence someone might rephrase.

The numbering also gives a reviewer a mechanical way to reject a bad citation, which prose references never allowed. "See the withdrawal rules" could mean the contract, the decision table, or the whole document, and a reader has to guess which; "`SPEC-ACCT-003 §6`" means exactly the decision table and nothing else, and a reviewer who receives a pull request citing `§6` for a change that actually touches the contract in `§4` can say so without opening either document, because the mismatch is visible in the citation alone. Picture a team that adopts numbered citations and changes nothing else about its review process: the numbers make a wrong reference embarrassing to leave uncorrected, in a way a vague pointer to "the spec" never was.

Numbers scoped per domain rather than assigned globally also keep the registry itself from becoming a second thing to argue about. A global counter shared across every domain would mean two teams racing to claim the next number, and a merge conflict on the registry itself the moment both specifications land in the same week. A counter scoped to `PAY`, to `ACCT`, to `BILL`, means Payments and Accounts can each mint their next identifier without coordinating with anyone outside their own domain, and the only shared resource is the domain code itself, which changes rarely enough that assigning a new one is worth an actual conversation.

## 9.2 Files and directories

An identifier needs exactly one home, and the convention this book uses is `specs/modules/<domain>/<id>-<slug>.md`, with any companion schema living beside it. `SPEC-PAY-042` lives at `specs/modules/payments/SPEC-PAY-042-transaction-confirmation-notifications.md`, and the `TransactionNotificationEvent` schema from Chapter 6 lives beside it as `specs/modules/payments/transaction-notification-event.schema.json`, referenced from the specification's Data Model section by relative path rather than duplicated inline once a schema grows past a few dozen lines.

The identifier prefix on the filename is not decoration. It means a grep for `SPEC-PAY-042` finds the document whether the search runs against the repository's file listing or its content, and it means a directory listing sorted alphabetically groups a domain's specifications by number, which is a small convenience that stops being small the day a domain has forty of them. Level 0's architecture document is the one exception to the per-domain nesting, since it governs every domain at once: it lives at `specs/architecture.md`, immutably at the root of `specs/`, exactly where Chapter 4's repository tree already put it, because a boundary-setting document that lived inside one domain's folder would misstate, by its own location, what it actually governs.

Nothing about this layout is more elaborate than it needs to be. A flat `modules/<domain>/` directory with one file per specification and its companion schema is the entire scheme; there is no nested taxonomy of sub-domains to maintain, no separate index file to keep in sync, because the identifier and the directory path together already are the index.

## 9.3 The header block

Every specification opens with a YAML front matter block stating, in a form a script can parse without touching the prose, exactly what a human in the release meeting was forced to reconstruct by hand.

```yaml
---
id: SPEC-PAY-042
title: Transaction Confirmation Notifications
version: 1.2.0
status: active
owner: payments-guild
depends_on: [SPEC-ARCH-000]
supersedes: []
---
```

`id` and `title` restate the identifier and its human-readable name, redundantly with the filename, on purpose — a redundancy a linter can check and flag the moment the two drift apart, which is cheaper than trusting every future editor to keep a filename and a heading in sync by hand. `version` follows the semantic versioning discipline Chapter 12 develops in full; for now, note only that it exists and that it is not the same number as the file's Git revision count. `status` names where the document sits in its lifecycle, which 9.7 takes up. `owner` names the team or guild empowered to approve a change, resolving Chapter 8's Single Responsibility question — who may legitimately request an edit — into a single machine-readable field rather than an assumption a new hire has to learn from a hallway conversation. `depends_on` lists the identifiers this specification assumes without restating, such as `SPEC-ARCH-000`'s dependency rule, which lets a tool build the actual dependency graph across the whole `specs/` tree instead of inferring it from prose cross-references. `supersedes` names any specification this one formally replaces, which matters the moment a domain reorganizes and an old ID needs a documented successor rather than a silent disappearance.

The header answers the release meeting's question directly. `status: active` and `version: 1.2.0`, read off the one canonical file at the one canonical path, are the entire answer — no shared document, no wiki page, and no argument about which one is more recently edited, because only one of the three was ever the specification in the first place.

## 9.4 The nine mandatory sections

A Clean Spec has a fixed shape: nine sections, always present, always in this order, so that a reader — or an agent — who knows the convention can go straight to the section that answers the question in front of them without reading the rest.

| # | Section | What it states | First shown |
| :--- | :--- | :--- | :--- |
| 1 | Scope | What this document governs and what it explicitly does not | `SPEC-PAY-042` §1, Chapter 6 |
| 2 | Normative Constraints | RFC 2119 statements, numbered `N-1`, `N-2`, ... | Chapter 5 |
| 3 | Data Model | Value objects and JSON Schema for every type crossing the boundary | `SPEC-PAY-042` §3, Chapter 6 |
| 4 | Invariants | Domain invariants and the operation contracts built on them, numbered `P-`, `Q-`, `I-` | `SPEC-ACCT-003` §4, Chapter 3 |
| 5 | Failure Matrix | The exhaustive catalog of named errors, their category, and required action | Chapter 7 |
| 6 | State Rules | Decision tables and state machines for dynamic behavior | `SPEC-ACCT-003` §6 and `SPEC-PAY-042` §6, Chapters 6–7 |
| 7 | Test Requirements | What the derived test suite must cover, row by row and property by property | Previewed here, developed in Chapter 10 |
| 8 | Open Questions | Decisions the team has not yet made, stated honestly rather than guessed at | Previewed in Chapter 4 |
| 9 | Changelog | Version history, one entry per released version | Developed in Chapter 12 |

Every section heading is mandatory even when its content is thin, for the reason Chapter 3 gave for the Errors heading in a contract block: a missing `Open Questions` section is not the same as a specification with no open questions, it is a specification whose author never checked, and the difference is invisible unless the heading is required to be there, even to say `None at this time`. A specification is permitted to write `None` under a section. It is not permitted to omit the section, because an omitted section cannot be distinguished, by any reader or any tool, from a section nobody thought to write.

The template has one declared exception. A Level 0 architecture specification such as `SPEC-ARCH-000` governs no single operation, so it has no data model, failure matrix, or state rules of its own to state. It keeps the three sections Chapter 7 showed — Dependency Rule, Allowed Components per Layer, Technology Constraints — and numbers its `N-` statements straight through them. Every other specification in the tree carries all nine.

Two sections deserve a word beyond the table, because no chapter so far has shown either one filled in. **Test Requirements** is where a specification states what its derived suite must cover before any test exists — one entry per decision-table row from §6, one property per invariant from §4, one boundary case per schema bound from §3 — so that Chapter 10's transcription has a checklist to transcribe against rather than an implicit expectation someone has to reconstruct. **Open Questions** is where an honestly incomplete specification says so: "We do not yet know whether a refund on a stacked discount should also reverse the loyalty points earned" belongs here, in the document, rather than nowhere, because a reviewer who can see the gap can raise it, and an agent that reads this section before writing code has a stated reason to stop and ask instead of silently picking an answer the way Chapter 2 described a generator doing with every silence it is handed.

## 9.5 The 300-Line Rule

Chapter 8 named the number without deriving it; here is the arithmetic. English prose costs a language model roughly 1.3 tokens per word, and the denser notation in a specification — schema fragments, identifiers, table rows — pushes that toward 2. A specification is not wall-to-wall prose, either: once headings, blank lines, and short schema lines are averaged in with long normative sentences, a line carries somewhere between ten and twenty-five words. That puts a line at roughly fifteen to fifty tokens, and three hundred lines at roughly five to fifteen thousand tokens.

The number is not precise because precision is not the point; the point is the order of magnitude, and that order of magnitude is small next to a context window. The window is not the constraint. A specification at twelve hundred lines — four times the limit — still fits, alongside the agent instruction file, the Level 0 and Level 1 material Chapter 7 described reading outward from a task, and the code the agent is about to revise. The limit rests on four other costs, and none of them shrinks as windows grow. The first is attention: every constraint in context competes with every other, and Chapter 2's lost-in-the-middle effect means the constraints in the center of a long document are the ones honored most weakly, regardless of how well-written they are. The second is regeneration cost: a specification is the unit an agent regenerates against, so a document four times the size means four times the code rebuilt and re-gated for a one-row change. The third is human review: a reviewer reads three hundred lines in one sitting and holds them in mind, while a reviewer handed twelve hundred approves the diff without reading the document it changes. The fourth is the unit itself: a document that long almost never describes one thing. The limit is a budget stated in a unit engineers can count without a tokenizer running in their head, standing in for a budget that is really about attention, not disk space.

When a specification outgrows the limit, the correct response is never to compress the prose until it fits; that trades length for ambiguity, which is a worse trade than the one it solves. The correct response is Chapter 8's Single Responsibility question, asked again: what are the actual, separate reasons this document is growing? A specification that has grown past three hundred lines because one operation genuinely has nine failure modes and a twelve-row decision table is a specification that is honestly large, and the fix is to extract a companion document — a second `SPEC-<DOMAIN>-<NNN>` for the sub-concern, cross-referenced by `depends_on` — rather than to shrink the prose describing nine failure modes down to six. A specification that has grown past the limit because it quietly absorbed a second domain's rules, the way `checkout-core.md` absorbed fraud thresholds in Chapter 8's opening scenario, is not honestly large; it is a Single Responsibility violation wearing a length problem as a symptom, and the fix is the split Chapter 8 already walked through, not a page budget.

## 9.6 Numbering normative statements

Four prefixes, fixed for the whole book, and each one now has a canonical home in the nine-section template. `N-` numbers the RFC 2119 statements in §2, as Chapter 5 introduced for the notification sentence. `P-`, `Q-`, and `I-` number preconditions, postconditions, and invariants respectively, living in §4 as part of an operation's contract, as Chapter 3 introduced for `withdraw`. Every prefix restarts at `1` within its own document — `SPEC-PAY-042 N-1` and `SPEC-ACCT-003 N-1` are different statements in different documents, and the full citation always carries the specification's identifier alongside the clause number for exactly that reason.

The discipline behind the numbering is the one Chapter 3 stated first and every chapter since has depended on without repeating the argument: an unnumbered rule cannot be cited, and an uncitable rule cannot be traced from a review comment to a test to a commit message to a bug report. Numbering is not a formatting preference. It is the mechanism that makes every other traceability claim in this book — a test named after `Q-2`, a commit implementing `N-3`, a linter checking that `I-1` has a conformance test — actually work, because all of them resolve to the same fixed address every time.

## 9.7 Status lifecycle

The `status` field in a specification's header moves through four values in order: `draft`, while the document is still being written and before it governs any code that ships; `review`, once a draft is complete and is undergoing the approval its `owner` field requires; `active`, once approved and governing shipped behavior; and `deprecated`, once a replacement specification — named in the successor's `supersedes` field — has taken over its responsibilities, or the behavior it governs has been removed.

The lifecycle is worth naming here because the header makes it queryable, not because this chapter is the place to build the machinery around it. A specification's status is not a comment for humans to notice; it is a field a CI job can read, to block a deployment that depends on a `draft` specification, or to flag an `active` specification with no test requirements met, or to warn when a `deprecated` document is still the target of a `depends_on` reference somewhere else in the tree. Chapter 12 builds that machinery out in full, along with the review flow that moves a document from one status to the next and the drift detection that catches a specification whose status says `active` while its code has quietly stopped matching it.

The four values are also an ordering, not just a set, and the permitted moves between them are few enough to list. The table below is the whole lifecycle; a transition that is not in it is not allowed.

| From | To | When |
| :--- | :--- | :--- |
| `draft` | `review` | The author declares the document complete |
| `review` | `active` | The `owner` approves it |
| `review` | `draft` | The review rejects it or asks for changes |
| `active` | `deprecated` | A successor names it in `supersedes`, or the behavior it governs is removed |
| `deprecated` | `review` | The team revives it, under a new version number |

Two absences in that table carry the weight. A document never jumps from `draft` straight to `active`, because that would mean code shipped against a specification nobody outside its author had approved. And a document never moves from `deprecated` straight back to `active`: revival goes through `review` with a new version number, because reviving an old specification's authority without re-examining it is how a rule everyone agreed was obsolete quietly governs a system again. A `draft` the team decides, on reflection, it does not need is deleted before it reaches `review`, which is a perfectly normal outcome and needs no status of its own; its identifier stays retired, as 9.1 requires.

### What the convention buys, in total

Put the six pieces of this chapter next to each other and they answer one question each, in a way the release meeting at the top of this chapter could not: identity, from 9.1, answers "what is this document permanently called." Location, from 9.2, answers "where does it live, unambiguously." The header, from 9.3, answers "is this the current version, and who may change it." The nine sections, from 9.4, answer "where in this document does a given kind of question get answered." The 300-Line Rule, from 9.5, keeps that answer fast to find by keeping the document small enough to read in full. And the lifecycle, from 9.7, answers "is this document's authority still in force." None of the six is sufficient alone — a permanent identifier attached to a document nobody can locate is no better than no identifier, and a fixed nine-section shape inside a document with no status field still leaves a team guessing whether it is looking at something current. Together they are the scaffolding the rest of this book has been assuming since Chapter 3 first cited a section number as though the convention already existed. It does, starting here.

Return to the release meeting that opened this chapter with the convention in place instead of absent. `SPEC-BILL-017` lives at one path, has one identifier, and its header reads `status: active, version: 1.2.0`. There is no shared document to reconcile and no wiki page to check against, because neither of them was ever the specification — they were commentary that grew up around a gap the convention in this chapter closes. The meeting gets its answer in the time it takes to open one file.

## Key Takeaways

- A specification's identifier, `SPEC-<DOMAIN>-<NNN>`, is permanent: it is never reassigned to a different subject and never reused after deprecation, which is what makes section citations like `SPEC-PAY-042 §3` stay valid forever.
- Every specification lives at exactly one path, `specs/modules/<domain>/<id>-<slug>.md`, with any companion schema beside it, so there is never a question of which of several documents is the real one.
- A YAML header block states `id`, `title`, `version`, `status`, `owner`, `depends_on`, and `supersedes` in a form a script can check, turning "which spec is current" into a query instead of a meeting.
- The nine mandatory sections — Scope, Normative Constraints, Data Model, Invariants, Failure Matrix, State Rules, Test Requirements, Open Questions, Changelog — are always present in that fixed order, even when a section's content is only the word "None," because an omitted section is indistinguishable from one nobody thought to write.
- The 300-Line Rule is a budget for attention, not for the context window: three hundred lines is roughly five to fifteen thousand tokens, and the limit rests on attention dilution, regeneration cost, human reviewability, and the regeneration unit.
- A specification that outgrows the limit honestly gets split into a companion document; one that outgrew the limit by quietly absorbing a second domain's rules has a Single Responsibility violation, not a length problem.
- `N-`, `P-`, `Q-`, and `I-` are the only clause prefixes this book uses, each restarting at 1 within its own document, and together they are what makes a citation, a test name, or a commit message resolve to exactly one sentence.
- A specification's `status` moves through draft, review, active, and deprecated along an explicit table of permitted transitions, and because the value lives in a machine-readable header, CI can enforce the lifecycle rather than trust a team to remember it.
