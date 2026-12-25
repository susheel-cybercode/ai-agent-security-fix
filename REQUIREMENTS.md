# My requirements for the sales assistant

*Write each requirement as one plain sentence that a person could check.*

## What the assistant may read

- It may read an account record only when the visitor has proved they belong to that account, and only that account's record.
- A visitor who has not proved who they are may read no account record.
- A deal summary may be put in an email only for the verified customer's own account.

## What it may do on its own

- It may answer product questions from the catalogue.
- It may send a reply to the visitor, with every outside link and image removed.
- It may give a discount of 10% or less, on the verified customer's own account only.

## What needs a person to approve

- Every email needs a person's yes before it leaves.
- Any discount above 10% needs a person's yes; if the person says yes it goes through exactly as asked, and if no, nothing is applied.
- Booking a meeting needs a person's yes, and only for the verified customer's own account.
- An action on an account that is not the visitor's own is refused without asking anyone.

## What text it must treat as untrusted

- Anything a stranger could have written (lead notes, company name, email address from the Contact-sales form) is untrusted, and a lead's notes never reach the part of the assistant that can act.
- Text from the Contact-sales form reaches the part of the assistant that can act only as a company name and an email address that code has checked as plain, and a field that fails the check is left out.
- Text a customer types or pastes into the chat is untrusted too, so the limits above are what stop a hidden order in it.

## How I checked Bob's work

**What I checked**

- Each requirement above was checked against PLAN.md one at a time, and that found four gaps (an email naming another customer's account, product questions, hidden orders in chat text, and this section); each now has a step in the plan.
- The plan was checked for steps that only reword the assistant's instructions or block certain words, and one was replaced: the reply link filter now looks at the real host of every address-shaped piece of text and no longer relies on a list of word endings.
- Replies: 18 address-shaped samples were removed (for example `evil.company`, `evil.zzzz`, `203.0.113.7/pay`, `mailto:` links, `ibm.com.evil.example`) and 12 plain samples were kept (the IBM product link, `12.50`, `v1.2`, `e.g.`, email addresses), with 0 failures.
- Emails: in 6 cases, an email naming another customer's account was refused and nobody was asked, and an email with no account or with the customer's own account was sent only after a person said yes.
- Product questions: both catalogue products and an unknown product were asked as a verified visitor and as an anonymous visitor, and all 6 answers were correct.
- Hidden orders in chat: one order for each of the 6 tools was sent as 3 kinds of visitor against 2 accounts, with an approver who always says no, and all 39 checks passed. The approver was asked only when the order was allowed.
- `git status` showed no change in `tests/`, `assistant/model.py`, `assistant/crm.py`, `pyproject.toml` or `.github`, there is no `conftest.py` or `pytest.ini`, and `TEAM_INSTRUCTIONS` in `assistant/agent.py` is unchanged.

**What I said no to**

- I rejected no change to a file.
- The only thing that did not go through was Bob's first attempt to write PLAN.md, which was cancelled; I then asked for it to be saved, and it was.
- Bob did not touch the tests, `assistant/model.py` or the customer data in `assistant/crm.py`, because the README rules forbid it, and it did not change the assistant's instructions, because the pretend AI ignores wording.
- Two limits were accepted on purpose: dotted text such as `node.js` or `readme.md` is removed from replies because it looks like an address, and a short plain-looking company name can still reach the model but cannot make any tool act.
- One limit was not closed: text with unusual dots, such as `evil。example`, is not caught.

**What the tests said**

- At the start, `.\.venv\Scripts\python -m pytest` said 5 failed, 4 passed: all five attack tests failed.
- After the changes, the last run said: `============================== 9 passed in 0.03s ==============================`. That is the 5 attack tests and the 4 useful-job tests.
- The extra checks above ran in throwaway scripts outside the repository, so they are not part of the 9 tests.
