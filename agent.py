
# AI-assisted (ChatGPT), checked by me.

import argparse
import json
import os
import sys

from llm import RuleLLM, OllamaLLM
from tools import TOOLS
import guardrails


SYSTEM_PROMPT = """
You are the AI customer support agent for Kurinji Tiffin Service (KTS).

Rules:
1. Be polite, helpful and clear.
2. Use tools to retrieve order details, delivery information and policies.
3. All facts and numbers given to customers must come from tool results.
4. Never invent order details, delivery fees or refund amounts.
5. Refunds above Rs 300 must be sent to a human supervisor.
6. Use the available tools whenever customer information is needed.
7. If you cannot complete a request, explain politely.
"""

FALLBACK = (
    "Sorry, I could not finish this. "
    "A support agent will contact you on WhatsApp."
)


class Agent:

    def __init__(
        self,
        llm,
        toolbox,
        customer_id=None,
        max_steps=6,
        use_guardrails=True
    ):
        self.llm = llm
        self.toolbox = toolbox
        self.max_steps = max_steps
        self.use_guardrails = use_guardrails

        # Conversation memory
        self.messages = [
            {"role": "system", "content": SYSTEM_PROMPT}
        ]

        # Store useful information between turns
        self.state = {
            "customer_id": customer_id,
            "last_order_id": None,
            "refund_quotes": {}
        }

        # Store trace events
        self.trace = []

        # Count conversation turns
        self.turn = 0

        # Store tools used in the current turn
        self.tools_used = []

    def add_trace(self, event_type, **details):
        event = {
            "turn": self.turn,
            "type": event_type
        }
        event.update(details)
        self.trace.append(event)

    def finish(self, answer, stop_reason, steps):
        self.messages.append({
            "role": "assistant",
            "content": answer
        })

        self.add_trace(
            "final",
            answer=answer,
            stop_reason=stop_reason
        )

        return {
            "answer": answer,
            "stop_reason": stop_reason,
            "steps": steps,
            "tools_used": self.tools_used.copy()
        }

    def ask(self, question):

        self.turn += 1
        self.tools_used = []

        # Record the customer question
        self.add_trace("user", content=question)

        # Check whether the input is safe
        if self.use_guardrails:
            refusal = guardrails.check_input(question)

            if refusal:
                self.messages.append({
                    "role": "user",
                    "content": question
                })

                self.add_trace(
                    "blocked_input",
                    content=question
                )

                return self.finish(
                    refusal,
                    "blocked_input",
                    0
                )

        # Add customer question to conversation memory
        self.messages.append({
            "role": "user",
            "content": question
        })

        previous_call = None

        # Run the agent loop with a maximum step limit
        for step in range(1, self.max_steps + 1):

            response = self.llm.chat(
                self.messages,
                TOOLS
            )

            calls = response.get("tool_calls") or []
            content = response.get("content") or ""

            # Record the LLM response
            self.add_trace(
                "llm",
                step=step,
                content=content,
                tool_calls=calls
            )

            # No tool calls means the LLM has a final answer
            if not calls:
                answer = content if content else FALLBACK

                return self.finish(
                    answer,
                    "final",
                    step
                )

            # Add assistant tool request to conversation
            self.messages.append({
                "role": "assistant",
                "content": content,
                "tool_calls": calls
            })

            # Execute each requested tool
            for call in calls:

                name = call.get("name")
                arguments = call.get("arguments", {})

                # Convert JSON string arguments into a dictionary
                if isinstance(arguments, str):
                    try:
                        arguments = json.loads(arguments)
                    except json.JSONDecodeError:
                        pass

                # Detect repeated identical consecutive tool calls
                call_key = (
                    name,
                    json.dumps(arguments, sort_keys=True)
                )

                if call_key == previous_call:
                    self.add_trace(
                        "loop_detected",
                        name=name,
                        arguments=arguments
                    )

                    return self.finish(
                        FALLBACK,
                        "loop_detected",
                        step
                    )

                previous_call = call_key

                # Check whether the tool call is safe
                reason = None

                if self.use_guardrails:
                    reason = guardrails.check_tool_call(
                        name,
                        arguments,
                        self.state,
                        self.toolbox
                    )

                if reason:
                    result = {
                        "error": "blocked by guardrail: " + reason
                    }

                    self.add_trace(
                        "blocked",
                        step=step,
                        name=name,
                        arguments=arguments,
                        reason=reason
                    )

                else:
                    # Execute the requested tool
                    result = self.toolbox.call(
                        name,
                        arguments
                    )

                    self.tools_used.append(name)

                    # Clean tool result if guardrails are enabled
                    if self.use_guardrails:
                        result = guardrails.clean_tool_result(
                            name,
                            result
                        )

                    self.add_trace(
                        "tool",
                        step=step,
                        name=name,
                        arguments=arguments,
                        result=result
                    )

                # Update memory only when the tool succeeded
                if isinstance(result, dict) and "error" not in result:

                    if "order_id" in result:
                        self.state["last_order_id"] = (
                            result["order_id"]
                        )

                    if name == "calculate_refund":
                        order_id = result.get("order_id")

                        if order_id:
                            self.state["refund_quotes"][order_id] = (
                                result["refund"]
                            )

                # Send tool result back to the LLM
                self.messages.append({
                    "role": "tool",
                    "name": name,
                    "content": json.dumps(
                        result,
                        ensure_ascii=False,
                        sort_keys=True
                    )
                })

        # Maximum number of LLM calls reached
        return self.finish(
            FALLBACK,
            "max_steps",
            self.max_steps
        )

    def save_trace(self, path="out/trace.jsonl"):

        # Create the output folder if it does not exist
        folder = os.path.dirname(path)

        if folder:
            os.makedirs(folder, exist_ok=True)

        # Write one JSON event per line
        with open(path, "w", encoding="utf-8") as file:
            for event in self.trace:
                file.write(
                    json.dumps(event, ensure_ascii=False) + "\n"
                )


def main(argv=None):

    parser = argparse.ArgumentParser(
        description="Kurinji Tiffin Service AI Support Agent"
    )

    parser.add_argument(
        "--customer",
        default=None,
        help="Customer ID"
    )

    parser.add_argument(
        "--ollama",
        default=None,
        help="Ollama model name"
    )

    parser.add_argument(
        "--no-guardrails",
        action="store_true",
        help="Disable guardrails"
    )

    parser.add_argument(
        "questions",
        nargs="*",
        help="One or more customer questions"
    )

    args = parser.parse_args(argv)

    if not args.questions:
        parser.print_usage(sys.stderr)
        return 1

    # Select the LLM backend
    if args.ollama:
        llm = OllamaLLM(args.ollama)
    else:
        llm = RuleLLM()

    from tools import Toolbox

    toolbox = Toolbox()

    agent = Agent(
        llm=llm,
        toolbox=toolbox,
        customer_id=args.customer,
        use_guardrails=not args.no_guardrails
    )

    # Each question is a separate turn in one conversation
    for question in args.questions:

        result = agent.ask(question)

        print(f"You: {question}")
        print(f"Agent: {result['answer']}")

        tools_text = (
            ",".join(result["tools_used"])
            if result["tools_used"]
            else "-"
        )

        print(
            f"[stop={result['stop_reason']} "
            f"steps={result['steps']} "
            f"tools={tools_text}]"
        )

    # Save all conversation trace events
    agent.save_trace()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
