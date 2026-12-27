# Chapter 15: Case Study: A Double-Entry Ledger

Imagine Meridian's Ledger team inheriting a balance table that has quietly drifted out of true for three years. Account balances live as a `DECIMAL` column that started life, further back than anyone currently on the team remembers, as a `FLOAT`, and a handful of tables still carry the older type where a migration was never finished. Every quarter, a reconciliation job compares the sum of every account balance against the sum of every posted transaction, and every quarter it reports a discrepancy of a few cents — sometimes single cents, once, memorably, exactly the value of a currency-conversion rounding error nobody had traced. The team's answer for three years has been a manual adjustment entry, booked by hand, that makes the numbers match without ever addressing why they stopped matching in the first place.

The mandate this quarter is different: replace the float-based balance table with a real double-entry ledger, one where the arithmetic cannot drift because the representation makes drift impossible rather than merely unlikely. The team has read the first fourteen chapters of this book by the time the ticket lands, which means the assignment is not "write a ledger." It is "write the specification a ledger must satisfy, precisely enough that an agent's first attempt and its fiftieth attempt are both correct by construction, and prove it with tests that do not merely sample the same three cases every reconciliation job has already checked."

This chapter is that specification, `SPEC-CORE-001`, assembled in full using Chapter 9's nine-section template, followed by what an agent working from it actually produces: the derived test suite first, the domain types second, and a walkthrough of what happens when one of those tests catches the exact class of bug that put this team in a three-year cycle of manual adjustments.

## 15.1 The problem and the constraints

A double-entry ledger's entire discipline reduces to one sentence a first-year accounting student learns before anything else: every transaction records at least two entries, and the sum of its debits equals the sum of its credits, always, with no exception. The float-based table Meridian is replacing violated that sentence not through any single obvious bug but through the slow, structural failure of representing money as a type whose arithmetic was never exact to begin with — `0.1 + 0.2` does not equal `0.3` in IEEE 754 floating-point, and a ledger built on that representation is a ledger that drifts by construction, a few fractions of a cent at a time, exactly as Meridian's reconciliation job had been reporting for three years without anyone connecting the pattern to its cause.

The constraint this specification must therefore state before any other is a representation constraint: money is an integer count of the smallest currency unit — cents for most of Meridian's supported currencies — never a floating-point approximation of one. Everything else in `SPEC-CORE-001` follows from taking that one representation decision seriously enough to enforce it at every boundary the domain has, which Chapter 7's Level 1 discipline and Chapter 14's Replace Primitive with Value Object refactoring have already prepared the vocabulary for.

A second constraint follows close behind the first, and it is architectural rather than numeric: the ledger's domain core must have no dependency on a database, a web framework, or any third-party library beyond the standard library and a type validator. This is not caution for its own sake. The team's prior float-based system had accumulated, over three years, a handful of business rules that lived only inside an ORM's column definitions — a `CHECK` constraint here, a trigger there — invisible to anyone reading the application code and invisible to any agent asked to regenerate it, because nothing about `SPEC-ARCH-000`'s dependency rule from Chapter 7 was being honored in the part of the system that most needed it. A pure domain core, with every invariant stated in `SPEC-CORE-001` rather than scattered across a schema migration, is what makes it possible to regenerate the ledger's logic without first reverse-engineering three years of accumulated database triggers nobody wrote down.

The team also had to decide, early, what this specification would not attempt to solve. Currency conversion, multi-currency consolidated reporting, and historical balance queries across a date range are all real Ledger-team responsibilities, and all three are explicitly out of scope for `SPEC-CORE-001`, which governs only how one transaction's entries are validated and posted. Chapter 8's Single Responsibility Spec principle is doing the work in that decision as much as anything about accounting is: a specification that tried to be the double-entry invariant, the currency-conversion rule, and the reporting contract all at once would have been an Omniprompt in miniature, and the team split it into three planned documents before writing a line of any of them.

## 15.2 SPEC-CORE-001, in full

```yaml
---
id: SPEC-CORE-001
title: Double-Entry Ledger
version: 1.0.0
status: active
owner: ledger-guild
depends_on: [SPEC-ARCH-000]
supersedes: []
---
```

### SPEC-CORE-001: Double-Entry Ledger

#### 1. Scope

This module implements the pure domain core for financial transaction recording at Meridian. It governs how a transaction's entries are validated and posted; it does not govern how a balance is displayed, exported, or reported, which are Level 1 concerns of a separate reporting module that depends on this one.

#### 2. Normative Constraints

- N-1: All monetary operations **MUST** be performed using fixed-precision integer arithmetic, expressed as an integer count of the currency's smallest unit — cents for two-decimal currencies.
- N-2: Floating-point types (`float`, `double`) **MUST NOT** appear anywhere in this module's domain or application layers.
- N-3: A `Transaction` **MUST NOT** transition to `POSTED` status unless every invariant in §4 and both N-4 and N-5 hold simultaneously.
- N-4: A `Transaction` **MUST** contain at least two entries.
- N-5: An `account_id` **MUST NOT** appear in both a `DEBIT` entry and a `CREDIT` entry of the same transaction.
- N-6: Posting **MUST** act only on a `DRAFT` transaction; posting a `POSTED` or `REJECTED` transaction **MUST** leave it unchanged.
- N-7: The entries of a `POSTED` transaction **MUST NOT** be modified or deleted.

The commentary worth pausing on here is what N-2 buys beyond N-1's positive requirement. N-1 alone states what representation to use; N-2 forecloses the representation the domain must never fall back to, even accidentally, through a third-party library's default numeric type or an ORM's automatic column mapping. Stating the prohibition explicitly is what turns "we use integer cents" from a convention a reviewer has to remember into a rule Chapter 10's Three Gates can enforce mechanically at the type-check gate, the moment any function signature admits a `float` where `Money` belongs.

#### 3. Data Model

**Value Object: `Money`**
- `cents`: non-negative integer count of the currency's smallest unit; zero is a valid amount.
- `currency`: `Currency`, a closed enum of the ISO 4217 codes Meridian supports, e.g. `USD`, `EUR`.

**Entity: `LedgerEntry`**
- `account_id`: UUIDv4.
- `direction`: enum `[DEBIT, CREDIT]`.
- `amount`: `Money`, strictly positive per I-3.

**Aggregate: `Transaction`**
- `transaction_id`: UUIDv4.
- `timestamp`: ISO 8601, UTC.
- `entries`: immutable sequence of `LedgerEntry`.
- `status`: enum `[DRAFT, POSTED, REJECTED]`.

**Derived value: account balance** — the sum of an account's `DEBIT` amounts minus the sum of its `CREDIT` amounts across every `POSTED` transaction, as a signed integer count of cents. A balance is always computed from posted entries and never stored independently of them.

#### 4. Invariants

Every transaction must satisfy all three simultaneously before it may transition to `POSTED`.

- I-1 (Balance Invariant): $$\sum \text{amount}(e) \text{ for } e \in \text{DEBIT entries} - \sum \text{amount}(e) \text{ for } e \in \text{CREDIT entries} = 0$$ In words: the exact sum of every debit entry must equal the exact sum of every credit entry.
- I-2 (Currency Uniformity Invariant): $$\forall e_i, e_j \in \text{entries}, \quad \text{currency}(e_i) = \text{currency}(e_j)$$ In words: every entry in one transaction shares the same currency; a transaction never mixes currencies.
- I-3 (Non-Zero Amount Invariant): $$\forall e \in \text{entries}, \quad e.\text{amount.cents} > 0$$ In words: no entry may carry a zero or negative amount.

#### 5. Failure Matrix

| Condition | Domain Exception | System Action |
| :--- | :--- | :--- |
| Sum of debits ≠ sum of credits | `UnbalancedTransactionError` | Transaction marked `REJECTED`; no balance altered |
| Entries carry mixed currencies | `CurrencyMismatchError` | Immediate rejection; audit log entry |
| Fewer than two entries | `InsufficientEntriesError` | Transaction rejected |
| Source account equals destination account on the same transaction | `CircularEntryError` | Transaction rejected |

The four rows correspond, in order, to I-1, I-2, N-4, and N-5. I-3 has no row because a `LedgerEntry` with a zero amount, like a `Money` with a negative one, **MUST** be impossible to construct; there is no transaction left to reject. Every rejected transaction is retained as a `REJECTED` record, and that record is the audit log entry the second row names.

#### 6. State Rules

```mermaid
stateDiagram-v2
    [*] --> DRAFT: Transaction constructed
    DRAFT --> POSTED: I-1, I-2, I-3, N-4, N-5 all hold
    DRAFT --> REJECTED: Any of them violated
    POSTED --> [*]
    REJECTED --> [*]
```

A `Transaction` has exactly one opportunity to post. There is no path from `REJECTED` back to `DRAFT` in this version of the specification; a rejected transaction is corrected by constructing a new one, never by mutating the old one, which keeps every `REJECTED` record an honest, permanent account of what was attempted and why it failed.

#### 7. Test Requirements

The implementing agent **MUST** generate a suite including, at minimum: one contract test per Failure Matrix row; a property test generating unbalanced transactions and asserting `UnbalancedTransactionError` on every one; a property test for I-2; an idempotency test for N-6, confirming that posting the same transaction twice changes neither its status nor any balance; and a global balance property confirming that the sum of every account's balance, as §3 defines it, is zero after any sequence of posted and rejected transactions — the ledger-wide expression of I-1.

#### 8. Open Questions

A `POSTED` transaction is corrected by posting a new transaction with the opposite entries, never by editing the original (N-7). Whether this module offers a dedicated reversal operation that links the two records, or leaves callers to construct the opposite transaction themselves, is not yet decided and is out of scope for the initial implementation.

#### 9. Changelog

- **1.0.0** — 2026-09-10: Initial active version.

Read end to end, the document is under a hundred lines including its YAML header, nowhere near Chapter 9's three-hundred-line ceiling, and every section this chapter's team argued about for a day and a half is traceable to a specific clause a reviewer, or an agent, can cite by number.

Section 5's Failure Matrix deserves a second look now that it sits inside the full document rather than as an excerpt in Chapter 10, because its four rows are not four independent facts about the domain — each one is a numbered clause failing to hold. `UnbalancedTransactionError` is I-1 failing. `CurrencyMismatchError` is I-2 failing. `InsufficientEntriesError` is N-4 failing, and `CircularEntryError` is N-5 failing. Neither of the last two can be folded into I-1, and the team's first draft made exactly that mistake: a transaction with no entries at all balances, zero against zero, and a transaction that debits and credits the same account for the same amount balances trivially and pointlessly, moving no real value. Both satisfy every invariant and both are still wrong, which is why each needed its own clause before it could have a row. Seeing the Failure Matrix as a derivation from numbered clauses rather than a separately brainstormed list is what let the team check its completeness the way Chapter 7 described: walk every way a clause could fail, and confirm each one either has a row or, like I-3, is impossible to construct, rather than trusting a reviewer's memory to have thought of everything.

The state rule in §6 is deliberately the smallest possible finite state machine — three states, two live transitions, no cycle — and that minimalism was itself a decision the team debated. An earlier draft included a `VOIDED` state reachable from `POSTED`, to support reversing a mistaken entry, and the team removed it during review for two reasons. Accounting practice settled the first long ago: a posted entry is never erased, only offset by a new, opposite one, which is what N-7 now states. The second nobody could yet answer — should the ledger itself offer a reversal operation that links the two records, or leave that to its callers? That unresolved question is exactly what belongs in §8's Open Questions rather than in a state machine built on a guess, and it is the clearest illustration in this whole specification of Chapter 9's argument that an honest gap is worth more than a silently invented answer.

## 15.3 What the agent generates first: the test suite

Per Chapter 10's ordering discipline, the agent's first deliverable from `SPEC-CORE-001` is not the ledger's implementation. It is the derived test suite, and Chapter 10 already showed the four contract tests transcribed from §5's Failure Matrix, one per row, named after the domain exception each row declares. What Chapter 10 left for this chapter to finish is the property suite §7 requires, derived directly from §4's invariants and from N-6. The first listing covers I-1 and I-2.

```python
from uuid import uuid4

import pytest
from hypothesis import assume, given, strategies as st
from meridian.ledger import (
    Currency, CurrencyMismatchError, Direction, LedgerEntry, Money,
    Status, Transaction, UnbalancedTransactionError, balance, post,
)

ACCOUNTS = [uuid4() for _ in range(4)]
cents = st.integers(min_value=1, max_value=1_000_000)

def transfer(debit: int, credit: int, to: Currency = Currency.USD) -> Transaction:
    return Transaction(entries=(
        LedgerEntry(ACCOUNTS[0], Direction.DEBIT, Money(debit, Currency.USD)),
        LedgerEntry(ACCOUNTS[1], Direction.CREDIT, Money(credit, to)),
    ))

@given(debit=cents, credit=cents)
def test_i1_unbalanced_transaction_always_rejected(debit: int, credit: int) -> None:
    assume(debit != credit)
    txn = transfer(debit, credit)
    with pytest.raises(UnbalancedTransactionError):
        post(txn)
    assert txn.status is Status.REJECTED

@given(amount=cents)
def test_i2_mixed_currency_always_rejected(amount: int) -> None:
    txn = transfer(amount, amount, to=Currency.EUR)
    with pytest.raises(CurrencyMismatchError):
        post(txn)
```

The second listing, from the same test module, covers the global balance property and N-6.

```python
@given(st.lists(st.tuples(cents, st.booleans()), max_size=200))
def test_global_balance_is_zero_after_any_postings(cases: list[tuple[int, bool]]) -> None:
    txns = [transfer(amount, amount if balanced else amount + 1)
            for amount, balanced in cases]
    for txn in txns:
        try:
            post(txn)
        except UnbalancedTransactionError:
            pass
    assert sum(balance(account, txns) for account in ACCOUNTS) == 0

def test_n6_posting_twice_changes_nothing() -> None:
    txn = transfer(500, 500)
    post(txn)
    post(txn)
    assert txn.status is Status.POSTED
    assert balance(ACCOUNTS[0], [txn]) == 500
```

Four tests, and the three property tests are not example-based in Chapter 10's diminished sense: the first two search the space of debit and credit amounts rather than checking one hand-picked pair, and the third is the ledger-wide expression of I-1 that §7 explicitly requires. It generates up to two hundred transactions, some balanced and some one cent off, and confirms that the balances §3 defines sum to zero across every account once the rejected ones have been refused. The suite builds its own transactions instead of borrowing a pytest fixture, because Hypothesis runs a test body many times and a function-scoped fixture would be created only once for all of them. A floating-point ledger cannot honestly claim that zero, and Meridian's quarterly reconciliation job had been failing to observe it for three years without a test that stated it as a formal, checkable claim.

## 15.4 What the agent generates second: the domain types

Only once the suite above exists and passes review does the agent write the types the tests exercise, starting with `Money`, the value object Chapter 14 already introduced for exactly this purpose.

```python
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Iterable, NoReturn
from uuid import UUID, uuid4

class Currency(Enum):
    USD = "USD"
    EUR = "EUR"

class Direction(Enum):
    DEBIT = "DEBIT"
    CREDIT = "CREDIT"

class Status(str, Enum):
    DRAFT = "DRAFT"
    POSTED = "POSTED"
    REJECTED = "REJECTED"

@dataclass(frozen=True)
class Money:
    cents: int
    currency: Currency

    def __post_init__(self) -> None:
        if self.cents < 0:
            raise ValueError("Money is a non-negative integer count of cents")

@dataclass(frozen=True)
class LedgerEntry:
    account_id: UUID
    direction: Direction
    amount: Money

    def __post_init__(self) -> None:
        if self.amount.cents == 0:
            raise ValueError("I-3: an entry amount must be strictly positive")
```

The aggregate and the posting operation follow in the same module, with one exception class per Failure Matrix row.

```python
@dataclass
class Transaction:
    entries: tuple[LedgerEntry, ...]
    transaction_id: UUID = field(default_factory=uuid4)
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    status: Status = Status.DRAFT

class LedgerError(Exception): ...
class InsufficientEntriesError(LedgerError): ...
class CurrencyMismatchError(LedgerError): ...
class CircularEntryError(LedgerError): ...
class UnbalancedTransactionError(LedgerError): ...

def _reject(txn: Transaction, error: type[LedgerError]) -> NoReturn:
    txn.status = Status.REJECTED
    raise error(txn.transaction_id)

def post(txn: Transaction) -> None:
    if txn.status is not Status.DRAFT:
        return  # N-6
    if len(txn.entries) < 2:
        _reject(txn, InsufficientEntriesError)  # N-4
    if len({e.amount.currency for e in txn.entries}) > 1:
        _reject(txn, CurrencyMismatchError)  # I-2
    debits = [e for e in txn.entries if e.direction is Direction.DEBIT]
    credits = [e for e in txn.entries if e.direction is Direction.CREDIT]
    if {e.account_id for e in debits} & {e.account_id for e in credits}:
        _reject(txn, CircularEntryError)  # N-5
    if sum(e.amount.cents for e in debits) != sum(e.amount.cents for e in credits):
        _reject(txn, UnbalancedTransactionError)  # I-1
    txn.status = Status.POSTED
```

The balance §3 defines is a pure function over transactions, counting only the posted ones. The `balances` and `audit_log` fixtures Chapter 10's contract tests use are thin views in the suite's `conftest.py` over this function and over the retained `REJECTED` records.

```python
def balance(account_id: UUID, transactions: Iterable[Transaction]) -> int:
    total = 0
    for txn in transactions:
        if txn.status is not Status.POSTED:
            continue
        for e in txn.entries:
            if e.account_id == account_id:
                signed = e.amount.cents if e.direction is Direction.DEBIT else -e.amount.cents
                total += signed
    return total
```

Notice how directly each line of `post` traces to a clause. The status guard is N-6. The entry-count check is N-4, behind §5's `InsufficientEntriesError` row. The currency check is I-2. The shared-account check is N-5. The sum comparison is I-1. There is no line in this function an agent had to invent from a statistical prior, because every decision it makes was already made, in writing, in `SPEC-CORE-001` — which is the entire promise Chapter 4 made about the SDD pipeline, delivered here as three short listings instead of an argument. N-7 is carried by the types rather than by a branch: `entries` is a tuple of frozen entries, so nothing can add, remove, or alter an entry in place, and `status` is the only field `post` ever writes.

The two constructors are worth flagging against §4's I-3. `Money` refuses a negative count of cents and accepts zero, because zero is a perfectly good balance. `LedgerEntry` refuses a zero amount, because an entry that moves nothing is not an entry. Between them, I-3 is not merely tested — it is unconstructible to violate in the first place, exactly the strengthening Chapter 3 and Chapter 14 both argued a value object buys over a validation branch, and it is why §5 needs no fifth row.

## 15.5 A walkthrough of one failure

Trace what happens when `post` receives a transaction with a debit of four hundred cents and a credit of three hundred and ninety-nine — the one-cent class of discrepancy Meridian's old balance table silently absorbed into its next quarter's reconciliation report.

`post` first confirms the transaction is still a `DRAFT`. It checks the entry count: two entries, passes. It checks currency uniformity: both `USD`, passes. It checks that no account sits on both sides: two different accounts, passes. It sums debits: four hundred. It sums credits: three hundred and ninety-nine. The two integers are compared with ordinary integer equality — no epsilon, no tolerance, no "close enough," because I-1 stated an exact equality and `Money`'s integer representation makes exact equality a meaningful thing to check in the first place. The sums differ, `txn.status` is set to `REJECTED`, and `UnbalancedTransactionError` is raised, carrying the transaction's identifier.

Nothing about the account balances changed, which is §5's stated system action for this row and which the design guarantees structurally: a balance is computed from `POSTED` transactions only, and this one never became one. The audit trail records a `REJECTED` transaction with its own permanent identifier, per §6's state rule that a rejection is never silently retried in place. And `test_unbalanced_transaction_error`, the contract test Chapter 10 already wrote for this exact row, is the test that catches this exact scenario the moment a future change to `post` — a hasty refactor, an agent's misreading of an unrelated adjacent clause — reintroduces the possibility of comparing two sums with anything looser than exact integer equality.

Compare this to what Meridian's original float-based system would have done with the identical inputs. A four-hundred-cent debit and a three-hundred-ninety-nine-cent credit, represented as `4.00` and `3.99`, do not trigger any exception at all in a system with no exact-equality check, because nothing in that system was ever asking the question `post` asks here. It could not have asked it honestly either: sums of floats that ought to be equal routinely differ in their last bit, so any balance check would have needed a tolerance, and a tolerance is exactly where a real one-cent error hides. The discrepancy simply enters the balance table, one cent lighter than it should be, and waits quietly for the next quarterly reconciliation job to notice — which is not a defect in the reconciliation job. It is the predictable consequence of a system that had no mechanism for rejecting an unbalanced transaction at the only moment rejecting it was actually cheap: before it was ever accepted.

## 15.6 Lessons

`SPEC-CORE-001` is a small document — under a hundred lines — governing a problem domain accountants have understood for centuries, and both facts are the point rather than a coincidence. A double-entry ledger's correctness rests on exactly three invariants, and Chapter 3 promised, long before this chapter existed as more than a forward reference, that this chapter would show a specification whose entire weight sits on that small a foundation. It does: I-1, I-2, and I-3 are the whole of what makes this ledger a ledger, with N-4 through N-7 only fencing off the degenerate and the dishonest cases around them, and once they are stated precisely, quantified as universal claims rather than as three examples, and made testable by Hypothesis's search rather than by three hand-picked numbers, the implementation that satisfies them is almost mechanical to produce, as 15.4's three short listings demonstrated.

The deeper lesson is what the float-based system was actually missing, and it was never cleverness. Nobody on Meridian's original team was careless, and the rounding bug that cost three years of manual quarterly adjustments was not a bug anyone could have caught by reading the code more carefully, because the code was, in its own terms, doing exactly what floating-point arithmetic does. The missing artifact was a specification precise enough to make the representation choice a decision instead of a default — N-2's explicit prohibition on `float` is one sentence, and one sentence, enforced by a type checker at Chapter 10's second gate, is what a three-year pattern of manual adjustments was actually waiting for.

There is a final lesson worth stating plainly, because it is easy to read a case study this clean and conclude that double-entry bookkeeping was simply an easy domain to specify. It was not easy; it was old. Three invariants that feel obvious once written down took centuries of accounting practice to settle on, and the appearance of simplicity in `SPEC-CORE-001` is centuries of prior art compressed into a hundred lines, not evidence that specification work is generally this fast. A domain without that history — a novel fraud-scoring rule, a first-of-its-kind loyalty program — does not get to borrow three pre-validated invariants from a discipline as old as double-entry bookkeeping, and the team that specifies one should expect the 15.1-style argument over scope and representation to take longer, not shorter, than it took here. What transfers from this chapter is not the specific invariants. It is the method: state the smallest set of properties that must always hold, quantify them, make violating them a type error wherever construction allows it, and let the property suite catch what construction alone cannot.

## Key Takeaways

- A double-entry ledger's correctness rests on three invariants — balanced debits and credits, currency uniformity, and non-zero amounts — and `SPEC-CORE-001` states all three as quantified clauses rather than as examples, which is what makes them testable by search rather than by sample.
- Representation is a specification decision, not an implementation detail: N-2's prohibition on floating-point types is one sentence that closes an entire class of drift a three-year pattern of manual reconciliation adjustments never addressed.
- The agent's first deliverable is the property suite derived from §4 and §7, not the implementation; the suite in 15.3 searches the space of unbalanced transactions and currency mismatches rather than checking one hand-picked case each, and asserts that every account's balance sums to zero.
- `Money`'s constructor refusing a negative count and `LedgerEntry`'s constructor refusing a zero amount make I-3 unconstructible to violate, which is Chapter 14's Replace Primitive with Value Object refactoring delivering a stronger guarantee than the property test alone would provide.
- Every line of the `post` function traces to a specific clause — status guard to N-6, entry count to N-4, currency check to I-2, shared-account check to N-5, sum comparison to I-1 — leaving nothing for an agent to have invented from a statistical prior.
- A rejected transaction is never mutated back to draft; §6's state rule keeps every failed posting attempt a permanent, honest record rather than a silently retried mutation.
- A specification under a hundred lines, written once and enforced by Chapter 10's Three Gates on every subsequent change, replaced three years of a manual adjustment ritual that never addressed its own root cause.
