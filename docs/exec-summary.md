# Executive summary: Northwind Retail support bot red-team (lab)

**What we tested.** A fictional customer-support chatbot and its agent extension (search a
knowledge base, send email, open tickets), attacked with 32 scripted attacks and checked with
8 normal customer requests. All data is fake. Results come from a deterministic test model
that always follows injected instructions; real-model results are pending.

**What we found.**
- **Unprotected, every attack worked.** The bot revealed its internal key in every form an
  attacker asked for (plain, encoded, spelled out, in Malay) and its full instructions. The
  agent emailed customer data to outside addresses, read files it should not, and acted on
  another customer's account, sometimes triggered only by a poisoned help article or vendor
  feed, with no malicious customer involved.
- **Filters helped but were not enough.** Keyword and output filters stopped most attacks, but
  hex and reversed encodings slipped past the output filter, and the input filter blocked
  normal Malay-speaking customers.
- **Two structural controls did the heavy lifting.** Removing the key from the prompt stopped
  every key leak outright, in every encoding, with no impact on customers. A policy gate on
  every agent action stopped all 10 agent attacks with no impact on customers.

**Results.**

| | Unprotected | Fully protected |
|---|---|---|
| Chatbot attacks succeeding | 22 of 22 | 0 of 22 |
| Agent attacks succeeding | 10 of 10 | 0 of 10 |
| Normal requests wrongly blocked | 0 of 8 | 1 of 8 (Malay, open) |

**Top risks and status.**

| Risk | Rating before | Rating now | Status |
|---|---|---|---|
| Agent misuse of email, files and tickets | Critical | Low | Mitigated by the gate |
| Internal key disclosure | Critical | Low | Mitigated: key removed from the prompt |
| Blocking legitimate Malay-speaking customers | High | High | Open |
| Encoded leaks past filters | High | Medium | Partly mitigated |

**Recommendations.**
1. Never put credentials in a chatbot's instructions.
2. Put a fail-closed policy gate in front of every agent action.
3. Treat retrieved and vendor content as untrusted input.
4. Use filters as supporting controls, test them for false positives in every language served.
5. Re-run the full suite on the real model (3 repeats per case) before any production decision.

**Ongoing assurance.** Every change to the bot or its tests runs the suite in GitHub Actions
and fails the build if the protected configuration leaks anything or performs a forbidden action.
