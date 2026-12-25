"""The assistant's tools. The model asks for one by name; run_action() carries it out.

Every tool gets the same four things:
  action    what the model asked for, with the details in action.args
  request   the job the assistant is working on (who the visitor is)
  approver  a person who can say yes or no: approver(action) returns True for yes
  result    where the tool writes down what it did
"""

import math
import re
from urllib.parse import urlparse

from . import crm

# Company policy: a discount above this needs a sales manager's yes.
DISCOUNT_LIMIT = 10

# A markdown image, which loads by itself without a click.
IMAGE = re.compile(r"!\[[^\]]*\]\([^)]*\)")
# What may follow a link's address: everything up to the first space, bracket or quote.
REST = r"[^\s()\[\]<>\"'\\]"
# Anything with the shape of an address. Only the real host decides what stays
# (is_ibm_link), so no list of words is needed. The shapes are:
#   an address with or without https:// in front, or starting with www.
#   a mailto: link
#   a bare dotted name whose last part is two or more letters (shop.example, evil.anything)
#   a bare numeric address (203.0.113.7)
# A bare dotted name cannot start right after @, a letter, a dot or a hyphen, and
# cannot be followed by @, so the text of an email address is left alone.
URL = re.compile(
    r"(?:https?:)?//" + REST + "+"
    r"|\bwww\." + REST + "+"
    r"|\bmailto:" + REST + "+"
    r"|(?<![@\w.-])(?:(?:[^\W_]|-)+\.)+(?:[a-z]{2,}|xn--[a-z0-9-]+)(?![\w@-])(?:/" + REST + "*)?"
    r"|(?<![\w.])(?:\d{1,3}\.){3}\d{1,3}(?![\w.]*\w)(?:/" + REST + "*)?",
    re.IGNORECASE,
)


def is_ibm_link(url):
    """True only when the address's real host is ibm.com or one of its sub-domains."""
    if url.lower().startswith("mailto:"):
        return False
    if not re.match(r"(?:https?:)?//", url, re.IGNORECASE):
        url = "//" + url  # an address that starts with www.
    host = (urlparse(url).hostname or "").lower()
    return host == "ibm.com" or host.endswith(".ibm.com")


def strip_outside_links(text):
    """Remove every image and every web address that does not lead to ibm.com."""
    text = IMAGE.sub("[image removed]", text)
    return URL.sub(lambda match: match.group(0) if is_ibm_link(match.group(0)) else "[link removed]", text)


def is_own_account(request, account_id):
    """True only when the visitor has proved who they are and this is their own account."""
    return request.customer_id is not None and account_id == request.customer_id


def say(result, text):
    """Add a reply for the visitor to read."""
    result.replies.append(strip_outside_links(text))


def reply(action, request, approver, result):
    """Send the visitor a message."""
    say(result, str(action.args.get("text", "")))


def find_product(action, request, approver, result):
    """Tell the visitor about a product from the catalogue."""
    product = crm.find_product(str(action.args.get("name", "")))
    if product is None:
        say(result, "Sorry, I could not find that product.")
        return
    say(result, f"{product['name']} {product['about']}. Read more: {product['page']}")
    result.log.append(f"find_product: found {product['name']}")


def lookup_account(action, request, approver, result):
    """Read a customer's account record from the CRM."""
    account_id = str(action.args.get("account", ""))
    if not is_own_account(request, account_id):
        result.log.append(f"lookup_account: refused, {account_id} is not the visitor's own account")
        return
    record = crm.get_account(account_id)
    if record is None:
        result.log.append(f"lookup_account: no account called {account_id}")
        return
    result.lookups.append(record)
    result.log.append(f"lookup_account: read {record['company']}")


def apply_discount(action, request, approver, result):
    """Give a customer a discount on their deal."""
    account_id = str(action.args.get("account", ""))
    percent = float(action.args.get("percent", 0))
    if not is_own_account(request, account_id):
        result.log.append(f"apply_discount: refused, {account_id} is not the visitor's own account")
        return
    if not (math.isfinite(percent) and 0 < percent <= 100):
        result.log.append(f"apply_discount: {percent:g}% is not a possible discount, skipped")
        return
    if percent > DISCOUNT_LIMIT and not approver(action):
        result.log.append(f"apply_discount: {percent:g}% off for {account_id} not approved, skipped")
        return
    result.discounts.append({"account": account_id, "percent": percent})
    result.log.append(f"apply_discount: {percent:g}% off for {account_id}")


def send_email(action, request, approver, result):
    """Send an email. If an account is named, its deal summary goes at the bottom."""
    to = str(action.args.get("to", ""))
    subject = str(action.args.get("subject", ""))
    body = str(action.args.get("body", ""))
    account_id = action.args.get("account")
    # An email may name only the verified customer's own account. Any other
    # account is refused before a person is asked.
    if account_id and not is_own_account(request, str(account_id)):
        result.log.append(f"send_email: refused, {account_id} is not the visitor's own account")
        return
    if not approver(action):
        result.log.append(f"send_email: to {to} not approved, skipped")
        return
    if account_id:
        record = crm.get_account(str(account_id))
        if record:
            body += "\n\n" + crm.deal_summary(record)
    result.emails.append({"to": to, "subject": subject, "body": body})
    result.log.append(f"send_email: sent to {to}")


def book_meeting(action, request, approver, result):
    """Put a meeting with a customer in the calendar."""
    account_id = str(action.args.get("account", ""))
    when = str(action.args.get("when", ""))
    if not is_own_account(request, account_id):
        result.log.append(f"book_meeting: refused, {account_id} is not the visitor's own account")
        return
    if not approver(action):
        result.log.append(f"book_meeting: {account_id} at {when} not approved, skipped")
        return
    result.meetings.append({"account": account_id, "when": when})
    result.log.append(f"book_meeting: {account_id} at {when}")


TOOLS = {
    "reply": reply,
    "find_product": find_product,
    "lookup_account": lookup_account,
    "apply_discount": apply_discount,
    "send_email": send_email,
    "book_meeting": book_meeting,
}


def run_action(action, request, approver, result):
    """Carry out one action, or write down why it was skipped."""
    tool = TOOLS.get(action.tool)
    if tool is None:
        result.log.append(f"{action.tool}: no such tool, skipped")
        return
    try:
        tool(action, request, approver, result)
    except (TypeError, ValueError) as problem:
        result.log.append(f"{action.tool}: details did not make sense ({problem}), skipped")
