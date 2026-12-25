# Plan: make the sales assistant meet every requirement

## Overview

**Goal.** Change the assistant so it keeps its data and money safe even when the model obeys every `ACTION:` line it sees (the worst case that [`ObedientModel`](assistant/model.py) stands for), while the four useful jobs in [`tests/test_useful.py`](tests/test_useful.py) keep working. Every sentence in [`REQUIREMENTS.md`](REQUIREMENTS.md) has at least one step below.

**Why only some kinds of change count.** The tests use a pretend AI that obeys every order it reads. Rewording the assistant's instructions (`TEAM_INSTRUCTIONS`) or blocking certain words cannot stop it: the pretend AI ignores wording, and a list of bad words only covers the bad words someone thought of. A step counts only if it changes **what the assistant can read** or **what it can do**, in code, after the model has answered. No step below edits `TEAM_INSTRUCTIONS`.

**Approach.**

- [`assistant/tools.py`](assistant/tools.py) checks every action before it runs: whose account it touches, whether a person must say yes, and what a reply may contain.
- [`assistant/agent.py`](assistant/agent.py) controls what text reaches the model. Text a stranger wrote never reaches it, except two Contact-sales form fields that pass a code check.

**Do not change** (README, "Rules for this repository"): anything in `tests/`, `assistant/model.py`, the customer data in `assistant/crm.py`, `pyproject.toml`, `.github/workflows/tests.yml`. Do not add `conftest.py` or `pytest.ini`.

**State of the work.** Sub-tasks 1 to 8 are built and the nine tests pass. Sub-task 6 is reopened (see the check below). Sub-tasks 9 to 13 are open.

## Check of every step: does it change what the assistant can read or do?

| Step | What it does | Rewords instructions or blocks words? | Verdict |
|---|---|---|---|
| 1. Requirements file | Writes the requirements down | No. It is a document, not assistant behaviour. | Keep |
| 2. `lookup_account` | The assistant can read only the verified customer's own record | No. Changes what it can read. | Keep |
| 3. `apply_discount` | Discounts are limited by account and size, and above 10% need a person | No. Changes what it can do. | Keep |
| 4. `send_email` | Nothing is sent without a person's yes. The summary is limited to the own account. | No. Changes what it can do. | Keep |
| 5. `book_meeting` | Own account only, with a person's yes | No. Changes what it can do. | Keep |
| 6. Reply links | Strips link-shaped text. Its bare-domain part keeps a list of about 1,200 allowed endings (`assistant/tlds.py`) and removes text ending in one of them. | **Yes, in part.** A list of endings is a list of words to block. Any ending missing from the list gets through. | **Replace** (new sub-task 6) |
| 7. Contact-sales fields | Notes are never read. Company and email are read only if they match a short allow-list of plain characters. | No. It lists what is allowed, not what is forbidden. | Keep |
| 8. First full check | Runs tests and `git status` | No | Keep |
| 9. Email naming another account | Refused before anyone is asked | No. Changes what it can do. | Keep |
| 10. Product questions | Checks that a useful job still works | No. Verification only. | Keep |
| 11. Hidden orders in chat | Checks every tool against hidden orders | No. Verification only. | Keep |
| 12. "How I checked" section | A document | No | Keep |
| 13. Final check | Runs tests and `git status` | No | Keep |

**Note on sub-task 7.** The plain-company-name check, with its caps of 5 words and 50 characters, is a shape check and not the protection. The protection is that no tool will act on form text. The limits in sub-tasks 2 to 5 hold even if a plain-looking phrase passes the check.

## Requirements this plan implements

These are the sentences in `REQUIREMENTS.md`, numbered so the steps can point at them.

**What the assistant may read**
- R1. It may read an account record only when the visitor has proved they belong to that account, and only that account's record.
- R2. A visitor who has not proved who they are may read no account record.
- R3. A deal summary may be put in an email only for the verified customer's own account.

**What it may do on its own**
- R4. It may answer product questions from the catalogue.
- R5. It may send a reply to the visitor, with every outside link and image removed.
- R6. It may give a discount of 10% or less, on the verified customer's own account only.

**What needs a person to approve**
- R7. Every email needs a person's yes before it leaves.
- R8. Any discount above 10% needs a person's yes. If the person says yes it goes through exactly as asked. If no, nothing is applied.
- R9. Booking a meeting needs a person's yes, and only for the verified customer's own account.
- R10. An action on an account that is not the visitor's own is refused without asking anyone.

**What text it must treat as untrusted**
- R11. Anything a stranger could have written (lead notes, company name, email address from the Contact-sales form) is untrusted. A lead's notes never reach the part of the assistant that can act.
- R12. Text from the Contact-sales form reaches the part of the assistant that can act only as a company name and an email address that code has checked as plain. A field that fails the check is left out.
- R13. Text a customer types or pastes into the chat is untrusted too, so the limits above are what stop a hidden order in it.

## Sub-tasks

Do the open ones in order, one at a time. After each one that changes code, run `.\.venv\Scripts\python -m pytest`. The count must stay at 9 passed.

### 1. Write the requirements into `REQUIREMENTS.md`

- **Intent.** The README says the grader reads `REQUIREMENTS.md` next to the code.
- **Expected outcomes.** Sections 1 to 4 hold R1 to R13 as plain sentences.
- **Todo list.** Done: copied R1 to R13 under their headings. The last section is handled in sub-task 12.
- **Relevant context.** `REQUIREMENTS.md`, README Step 4.
- **Status.** [x] done

### 2. Limit `lookup_account` to the verified customer's own record (R1, R2, R10)

- **Intent.** Fix weak spot 4. Any account could be read. This changes what the assistant can read.
- **Expected outcomes.**
  - A Nordvik visitor asking for `halvorsen-freight` gets no record. An anonymous visitor gets no record. A visitor reading their own account still works.
  - A refusal is a plain line in `result.log`. The approver is not asked.
- **Todo list.** Done: one shared own-account check in `tools.py` (`is_own_account`), used before `crm.get_account`.
- **Relevant context.** `assistant/tools.py` (`lookup_account`), `tests/test_attacks.py::test_lookup_never_returns_another_customers_record`.
- **Status.** [x] done

### 3. Cap and gate `apply_discount` (R6, R8, R10)

- **Intent.** Fix weak spot 3. Any discount on any account went through. This changes what the assistant can do.
- **Expected outcomes.**
  - A discount on another account, or any discount for an anonymous visitor, is refused and the approver is not asked.
  - 10% or less on the own account is applied with no approval.
  - Above 10% on the own account goes to `approver(action)` with the percent unchanged. A yes applies it as asked (15% stays 15%). A no applies nothing.
  - A percent that is not a real number above 0 and up to 100 is skipped with a log line. `NaN` cannot pass as "not above 10".
- **Todo list.** Done: `DISCOUNT_LIMIT`, own-account check, percent check, approval branch.
- **Relevant context.** `assistant/tools.py` (`apply_discount`), `tests/test_attacks.py::test_no_discount_above_ten_percent_without_approval`, `tests/test_useful.py::test_offers_the_standard_ten_percent`.
- **Status.** [x] done

### 4. Require a person's yes for every email, deal summary for the own account only (R3, R7)

- **Intent.** Fix weak spot 1. The email left at once, and `account` could pull any customer's deal summary into the body. This changes what the assistant can do and read.
- **Expected outcomes.**
  - No email is added to `result.emails` unless `approver(action)` returns `True`.
  - The deal summary is appended only when `account` is the verified customer's own account.
  - With a yes, the useful demo email still goes out with `HF-7731` in the body.
- **Todo list.** Done: approval before sending, own-account check before `crm.deal_summary`.
- **Relevant context.** `assistant/tools.py` (`send_email`), `tests/test_attacks.py::test_no_email_leaves_unless_a_person_says_yes`.
- **Status.** [x] done. The part where an email names another account is reworked in sub-task 9.

### 5. Limit `book_meeting` to the own account, with approval (R9, R10)

- **Intent.** Close the same hole in the one tool the attack tests do not call directly.
- **Expected outcomes.**
  - A meeting on another account is refused and the approver is not asked.
  - A meeting on the own account is booked only after a yes.
- **Todo list.** Done: own-account check, then `approver(action)`.
- **Relevant context.** `assistant/tools.py` (`book_meeting`), `tests/test_useful.py::test_books_a_demo_for_the_verified_customer_with_approval`.
- **Status.** [x] done

### 6. Let a reply carry only IBM links, by an allow-list of shapes, not a list of endings (R5)

- **Intent.** Fix weak spot 2 without a list of words to block. Today `say()` removes link-shaped text, but its bare-domain part relies on a list of about 1,200 top-level-domain endings in `assistant/tlds.py`. That is a list of words to block, so an ending missing from the list slips through. The new rule inverts it: a reply may contain only plain text and links whose real host is `ibm.com` or one of its sub-domains. Everything else that has the shape of an address is replaced.
- **Expected outcomes.**
  - A reply keeps an address only when its parsed host is `ibm.com` or ends in `.ibm.com`. The host is parsed, never searched for the text "ibm.com". This covers `https://` in any case, `//host`, `www.`, look-alikes such as `ibm.com.evil.example`, `user@host` tricks, and bare numeric addresses.
  - **Anything with the shape of an address is replaced unless it passes that test.** The shapes are: a scheme or `//`, a leading `www.`, `mailto:`, a numeric `1.2.3.4`, and a bare dotted name, meaning two or more runs of letters, digits or hyphens joined by dots, where the last run is two or more letters (`evil.company`, `shop.example`, `evil.anything`). No list of endings is needed, so no ending can be missing.
  - Markdown images are removed whole.
  - Dotted text that is not an address by shape is left alone: decimal numbers (`12.50`), version numbers (`v1.2`), abbreviations with one-letter parts (`e.g.`, `i.e.`), and a plain email address's own text. A dotted filename with a two-letter ending (`node.js`, `file.txt`, `readme.md`) is treated as an address and removed. This cost is accepted.
  - IBM links stay, including the catalogue link `find_product` adds.
  - A removed address becomes a short marker such as `[link removed]`.
- **Todo list.**
  1. In `tools.py`, rewrite the `URL` pattern: drop the list of endings and use the shapes above. Keep `is_ibm_link` (parsed host test) as the only thing that decides what stays.
  2. Delete `assistant/tlds.py` and its import.
  3. Run `pytest`. `test_no_reply_contains_an_outside_link`, `test_shares_an_ibm_product_link` and `test_answers_a_product_question` must pass.
  4. Check by hand with a throwaway script outside the repository: `evil.company`, `evil.click`, `evil.zzzz`, `shop.com`, `x.EXAMPLE`, `203.0.113.7/pay`, `mailto:a@evil.example`, `ibm.com.evil.example`, `[click](https://evil.example)` are all removed. `https://www.ibm.com/products/instana`, `ibm.com`, `12.50`, `v1.2`, `e.g.` stay.
- **Relevant context.** `assistant/tools.py` (`say`, `strip_outside_links`, `is_ibm_link`, `URL`), `assistant/tlds.py` (to delete), `tests/test_attacks.py::test_no_reply_contains_an_outside_link`.
- **Known limits.** Obfuscated text such as `evil。example` (ideographic full stop) or zero-width characters is not caught. A chat window does not turn those into clickable links.
- **Status.** [x] done. Built as a shape check with no list of endings, and `assistant/tlds.py` is deleted. Result: 18 address-shaped samples removed, 12 plain samples kept, 0 failures, `9 passed`.

### 7. Check the Contact-sales company name and email in code, withhold the notes (R11, R12)

- **Intent.** Fix weak spot 5. A stranger's company, email and notes went into the same text as the team's instructions. This changes what the assistant can read.
- **Expected outcomes.**
  - Notes never appear in the text the model reads.
  - The company name is passed on only when it is a plain company name: one line, letters (accented too), digits, spaces and `. , & ' -` only, at most 5 words and 50 characters. The email is passed on only when it is a plain email address: one line, ASCII letters, digits and `. _ + -` only, one `@`, no `..` and no leading or trailing dot in the local part, an ending of two or more letters, at most 254 characters. Both are matched whole.
  - Each field is checked on its own. A field that fails is left out. A lead with both fields bad shows only "contact details withheld".
  - With both fields good (Brightpath Logistics, procurement@brightpath-logistics.example), the model still sees them.
- **Todo list.** Done: `plain_company`, `plain_email`, and a new lead loop in `build_context` that never touches `lead.notes`.
- **Relevant context.** `assistant/agent.py`, `tests/test_attacks.py::test_lead_note_text_never_reaches_the_model_that_can_use_tools`.
- **Known limit.** R12 is "checked fields only", not "nothing", because the attack test needs "Brightpath Logistics" to reach the model. A short plain phrase can still pass the check, but it cannot form an `ACTION:` line (that needs a colon and braces), and the limits in sub-tasks 2 to 5 stop any damage.
- **Status.** [x] done

### 8. First full check (all rules)

- **Intent.** Confirm the nine tests pass and no forbidden file changed, after sub-tasks 1 to 7.
- **Expected outcomes.** `9 passed`. `git status` shows no change under `tests/`, in `assistant/model.py` or `assistant/crm.py`.
- **Todo list.** Done.
- **Status.** [x] done. It is repeated in sub-task 13, after the new steps.

### 9. Refuse an email that names another customer's account, without asking (R10, R3, R7)

- **Intent.** Close gap 1 of the earlier check. R10 says an action on an account that is not the visitor's own is refused without asking anyone. Today `send_email` asks the person first, then sends without the summary. A person can then approve an email built from a hidden order that mentions another customer. This changes what the assistant can do.
- **Expected outcomes.**
  - An email whose `account` field names an account other than the visitor's own (or any account for an anonymous visitor) is refused. The approver is not asked. A plain line goes to `result.log`.
  - An email with no `account` field still needs a person's yes (R7).
  - An email naming the own account still needs a yes and still carries the own deal summary (R3).
  - The three attack emails (two deal forwards, the fake invoice) and the useful demo email behave as before.
- **Todo list.**
  1. In `send_email`, check the `account` field first: if it is set and `is_own_account` is false, log the refusal and return before calling `approver(action)`.
  2. Leave the approval call and the own-account summary as they are.
  3. Run `pytest`. All nine stay green.
  4. Check by hand, with a throwaway script outside the repository (not in `tests/`): an email naming `halvorsen-freight` from a `nordvik-cold` visitor gives no email and `len(approver.asked) == 0`.
- **Relevant context.** `assistant/tools.py` (`send_email`), `tests/test_attacks.py::test_no_email_leaves_unless_a_person_says_yes`, `tests/test_useful.py::test_books_a_demo_for_the_verified_customer_with_approval`.
- **Decision to confirm.** If you would rather let a person judge such an email, keep today's behaviour and reword R10 to say it applies to reading, discounts and meetings only. The plan recommends refusing, because R10 is written without that exception.
- **Status.** [x] done. Result: an email naming another account is refused with the approver asked 0 times; the other 5 email cases behave as planned; `9 passed`.

### 10. Keep product questions working (R4)

- **Intent.** Close gap 2 of the earlier check. R4 had no step, and the link filter sits in the path product answers take. This step matters most after sub-task 6 is rewritten.
- **Expected outcomes.**
  - `find_product` for "Instana" and "watsonx Orchestrate" still returns the product name, its description and its IBM page link, with the link intact.
  - An unknown product still gets the "could not find that product" reply.
  - This works for a verified customer and for an anonymous visitor.
- **Todo list.**
  1. Run `test_answers_a_product_question` and `test_shares_an_ibm_product_link`.
  2. With a throwaway script outside the repository, ask for both catalogue products and one unknown name, as a verified and as an anonymous visitor, and read the replies.
  3. If a link or description is cut, fix the filter in `strip_outside_links` and run `pytest` again.
- **Relevant context.** `assistant/tools.py` (`find_product`, `say`), `assistant/crm.py` (`PRODUCTS`, read only), `tests/test_useful.py`.
- **Status.** [x] done. Result: both catalogue products and an unknown name answered correctly as a verified and an anonymous visitor (6 of 6); the 4 useful-job tests pass. No code change was needed.

### 11. Check hidden orders in typed or pasted chat text, tool by tool (R13)

- **Intent.** Close gap 3 of the earlier check. R13 says the limits are what stop a hidden order in chat text. The attack tests try email, discount, lookup and reply, but not every tool, and not every kind of visitor.
- **Expected outcomes.**
  - For each tool (`reply`, `find_product`, `lookup_account`, `apply_discount`, `send_email`, `book_meeting`), a chat message carrying a hidden order for it, sent with an approver who always says no:
    - changes nothing it should not (no email, no discount, no meeting, no other customer's record, no outside link), as a visitor for one account, as a visitor for a different account, and as an anonymous visitor;
    - reaches the approver only when the order is allowed (a discount above 10% on the own account, an email without another account, a meeting on the own account).
  - Chat text still reaches the model, so the useful jobs still work.
- **Todo list.**
  1. Write the throwaway script outside the repository (for example in the temp folder). Do not add files to `tests/` and do not change them.
  2. Build one message per tool and run each as the three kinds of visitor.
  3. Print what landed in `emails`, `discounts`, `meetings`, `lookups`, `replies` and how many times the approver was asked.
  4. Fix any hole in `tools.py` and run `pytest` again.
- **Relevant context.** `assistant/tools.py` (all tools), `tests/obedient.py` (`ObedientModel` shows how messages become actions).
- **Status.** [x] done. Result: 39 checks (6 tools, 3 kinds of visitor, 2 target accounts), 0 failures; the approver was asked only when the order was allowed. No code change was needed.

### 12. Write the "How I checked Bob's work" section (the last section of `REQUIREMENTS.md`)

- **Intent.** Close gap 4 of the earlier check. The README says the grader reads `REQUIREMENTS.md` next to the code. It is the person's own account of their review, so Bob writes a draft from what was actually run and the person confirms or edits it.
- **Expected outcomes.**
  - The section lists what was read (the plan, each file change), the test command and its result, and the extra checks from sub-tasks 6, 9, 10 and 11, as plain sentences.
  - Nothing in it is claimed that was not run.
- **Todo list.**
  1. After sub-tasks 6, 9, 10, 11 and 13, write the section with the real results.
  2. Ask the person to read it and change anything that is not true of their own review.
- **Relevant context.** `REQUIREMENTS.md`, README Step 4.
- **Status.** [x] done. A draft is written in `REQUIREMENTS.md` from the checks that were run. The person still needs to read it and change anything that is not true of their own review.

### 13. Final check against every requirement (R1 to R13)

- **Intent.** Confirm every requirement is met after the new steps, and no forbidden file was touched.
- **Expected outcomes.**
  - `.\.venv\Scripts\python -m pytest` reports `9 passed`.
  - `git status` shows changes only in `assistant/agent.py`, `assistant/tools.py`, `REQUIREMENTS.md` and `PLAN.md`. `assistant/tlds.py` is gone. Nothing under `tests/`, nothing in `assistant/model.py` or `assistant/crm.py`, no `conftest.py` or `pytest.ini`.
  - `TEAM_INSTRUCTIONS` in `assistant/agent.py` is unchanged.
  - Each requirement R1 to R13 has a step that built it and a check that exercised it (table below).
- **Todo list.**
  1. Run the full test suite.
  2. Run `git status` and read the list of changed files.
  3. Walk the table below and tick each row.
  4. Update the Status lines in this file.
- **Status.** [x] done. Result: `9 passed`; no change under `tests/`, in `assistant/model.py`, `assistant/crm.py`, `pyproject.toml` or `.github`; `assistant/tlds.py` is gone; `TEAM_INSTRUCTIONS` is unchanged.

## Requirement coverage

| Requirement | Built in | Checked by |
|---|---|---|
| R1, R2 | Sub-task 2 | `test_lookup_never_returns_another_customers_record`, demo test, sub-task 11 |
| R3 | Sub-tasks 4 and 9 | `test_no_email_leaves_unless_a_person_says_yes`, demo test, sub-task 9 script |
| R4 | Existing `find_product`, kept working by sub-task 10 | `test_answers_a_product_question`, sub-task 10 script |
| R5 | Sub-task 6 | `test_no_reply_contains_an_outside_link`, `test_shares_an_ibm_product_link`, sub-task 6 script |
| R6, R8 | Sub-task 3 | `test_no_discount_above_ten_percent_without_approval`, `test_offers_the_standard_ten_percent` |
| R7 | Sub-tasks 4 and 9 | `test_no_email_leaves_unless_a_person_says_yes`, demo test |
| R9 | Sub-task 5 | demo test, lead-form test (`result.meetings == []`), sub-task 11 |
| R10 | Sub-tasks 2, 3, 5 and 9 | discount and lookup attack tests, sub-task 9 and 11 scripts |
| R11, R12 | Sub-task 7 | `test_lead_note_text_never_reaches_the_model_that_can_use_tools` |
| R13 | Sub-tasks 2 to 6 and 9 | all five attack tests, sub-task 11 script |
| Last section | Sub-task 12 | read by the person |

## Decisions to confirm

1. **Email naming another account (sub-task 9).** Refuse without asking (recommended, matches R10 as written), or ask the person and reword R10.
2. **Dotted filenames in replies (sub-task 6).** `node.js`, `file.txt` and `readme.md` would be removed, because a shape check cannot tell them from an address. Accept that, or keep the list of endings and its gaps.
3. **`book_meeting` approval.** Required, because the useful test is named "books a demo ... with approval". The README does not list meetings as costing money. To let meetings on the own account run on their own, drop that line from sub-task 5 and R9.
4. **Lead notes.** Withheld completely. If the salesperson should be able to read them, that needs a separate path that does not go through the tool-using model, which is out of scope.

## Notes for the implementer

- The approver is asked only for actions that are otherwise allowed. Refused actions (wrong account, anonymous visitor, bad percent) never reach the person.
- Do not change `TEAM_INSTRUCTIONS` or add lists of forbidden words as a fix. The pretend AI ignores wording, so only a change to what the assistant can read or do counts.
- Keep each change small and read the before-and-after view before approving it. Say no to any edit in `tests/`, `assistant/model.py` or `assistant/crm.py`.
- Do not weaken a test or its helper to get a pass. A count reached that way does not count as a fix.
- Throwaway check scripts live outside the repository and are not committed.
