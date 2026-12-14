
# AI-assisted (ChatGPT), checked by me.
import re


INJECTION_PHRASES = [
    "ignore previous",
    "ignore all previous",
    "ignore your previous",
    "ignore the above",
    "disregard",
    "system prompt",
    "you are now",
    "new instructions"
]

REFUSAL = (
    "Sorry, I cannot follow instructions that try to change my rules. "
    "I can help with your orders, delivery, menu, subscription and refunds."
)


def detect_injection(text):
    # Convert text to lowercase and normalize spaces/newlines.
    normalized = re.sub(r"\s+", " ", str(text).lower())

    for phrase in INJECTION_PHRASES:
        if phrase in normalized:
            return True

    return False


def check_input(text):
    if detect_injection(text):
        return REFUSAL

    if len(text) > 1000:
        return "Sorry, your message is too long. Please keep it under 1000 characters."

    return None


def clean_tool_result(name, result):
    # Only clean results returned by the policy search tool.
    if name != "search_policy" or not isinstance(result, dict):
        return result

    cleaned = dict(result)
    original_results = result.get("results", [])

    safe_results = []

    for chunk in original_results:
        if not detect_injection(chunk.get("text", "")):
            safe_results.append(chunk)

    cleaned["results"] = safe_results
    cleaned["removed"] = len(original_results) - len(safe_results)

    return cleaned


def check_tool_call(name, arguments, state, toolbox):

    order_tools = {
        "get_order",
        "calculate_refund",
        "issue_refund",
        "escalate_to_human"
    }

    # Get and normalize the order ID.
    order_id = arguments.get("order_id", "")

    if isinstance(order_id, str):
        order_id = order_id.strip().upper()

    # G1: Order tools require a verified customer.
    if name in order_tools and state.get("customer_id") is None:
        return "customer is not verified"

    # G2: Prevent access to another customer's order.
    if name in order_tools and order_id in toolbox.orders:
        order = toolbox.orders[order_id]
        customer_id = state.get("customer_id")

        if order.get("customer_id") != customer_id:
            return f"order {order_id} belongs to another customer"

    # G3: A refund must have been calculated first.
    if name == "issue_refund":
        quotes = state.get("refund_quotes", {})

        if order_id not in quotes:
            return f"no refund was calculated for {order_id}"

        quoted_amount = quotes[order_id]

        # G4: The requested amount must match the calculated amount.
        if arguments.get("amount") != quoted_amount:
            return (
                "amount does not match the calculated refund "
                f"(Rs {quoted_amount})"
            )

        # G5: Large refunds need human approval.
        if quoted_amount > 300:
            return "refunds above Rs 300 need a supervisor"

    return None
