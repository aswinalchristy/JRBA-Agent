
# Kurinji Tiffin Service – AI Agent Card

## 1. What the agent does

The Kurinji Tiffin Service (KTS) AI Support Agent helps customers with order tracking, delivery availability, refunds, menu questions, allergens and subscription policies.

It uses a language model together with Python tools. It can retrieve real order information, search company policy documents, calculate eligible refunds and escalate cases to a human supervisor.

The agent maintains conversation history so customers can ask follow-up questions without repeating all their information.

## 2. Tools and permissions

The agent has six tools:

- get_order: Retrieves order information.
- check_pincode: Checks delivery availability.
- search_policy: Searches KTS policy documents.
- calculate_refund: Calculates refunds according to policy.
- issue_refund: Records an approved refund.
- escalate_to_human: Creates a supervisor escalation.

Refunds above Rs 300 require human approval. The agent must not invent order information, prices or refund amounts.

## 3. Guardrails

The agent checks customer messages for known prompt-injection phrases.

It checks tool calls to prevent unverified customers from accessing orders, prevent access to another customer's orders, and prevent refunds without a calculated quote.

It also checks that the requested refund amount matches the calculated amount. Refunds above Rs 300 are blocked for supervisor approval.

Policy search results are cleaned to remove chunks containing known injection phrases.

## 4. Evaluation results

The agent is evaluated using the supplied KTS evaluation cases and additional custom cases.

Evaluation measures tool-call sequences, stopping reasons, expected answer content and refund totals.

The official evaluation results will be recorded here after running evals.py with and without guardrails.

## 5. Limitations and safe use

The agent is a prototype and should not be trusted to make every customer-support decision independently.

Its injection detection uses a fixed list of phrases. Attackers may use different wording to bypass these checks.

A language model can misunderstand customer requests or select an incorrect tool. Human supervision is important for sensitive cases.

The agent should be tested with new attack examples and real-world scenarios before being used by an actual business.

All financial actions should be monitored and verified by authorized staff.
