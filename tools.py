
# AI-assisted (ChatGPT), checked by me.

import csv
import os
import json
from datetime import datetime
from rag import PolicySearch

# AI-assisted (ChatGPT), checked by me.

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_order",
            "description": "Look up one order: items, amount, status and how late it was.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "string",
                        "description": "Order id such as KTS1004"
                    }
                },
                "required": ["order_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "check_pincode",
            "description": "Check whether KTS delivers to a pincode and its delivery fee.",
            "parameters": {
                "type": "object",
                "properties": {
                    "pincode": {
                        "type": "string",
                        "description": "Six-digit delivery pincode"
                    }
                },
                "required": ["pincode"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_policy",
            "description": "Search KTS policy documents for relevant information.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Question or topic to search"
                    }
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "calculate_refund",
            "description": "Calculate a refund according to KTS refund policy.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "string",
                        "description": "Customer order ID"
                    },
                    "reason": {
                        "type": "string",
                        "description": "Reason for refund",
                        "enum": ["late", "quality", "wrong_item"]
                    }
                },
                "required": ["order_id", "reason"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "issue_refund",
            "description": "Record an approved refund for an order.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "string",
                        "description": "Customer order ID"
                    },
                    "amount": {
                        "type": "integer",
                        "description": "Refund amount in rupees"
                    }
                },
                "required": ["order_id", "amount"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "escalate_to_human",
            "description": "Send a customer issue to a human supervisor.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "string",
                        "description": "Customer order ID"
                    },
                    "summary": {
                        "type": "string",
                        "description": "Summary of the customer's issue"
                    }
                },
                "required": ["order_id", "summary"]
            }
        }
    }
]



# AI-assisted (ChatGPT), checked by me.

class Toolbox:
    
    
# AI-assisted (ChatGPT), checked by me.

    def get_order(self, order_id):

        # Clean the order ID
        order_id = order_id.strip().upper()

        # Check whether the order exists
        if order_id not in self.orders:
            return {"error": f"order {order_id} not found"}

        order = self.orders[order_id]

        # Calculate delivery delay
        promised_time = order["promised_time"]
        delivered_time = order["delivered_time"]

        late_minutes = None

        if delivered_time:
            promised = datetime.strptime(
                promised_time, "%H:%M"
            )
            delivered = datetime.strptime(
                delivered_time, "%H:%M"
            )

            late_minutes = int(
                (delivered - promised).total_seconds() / 60
            )

        # Return the required order details
        return {
            "order_id": order_id,
            "customer_id": order["customer_id"],
            "items": order["items"],
            "payment": order["payment"],
            "status": order["status"],
            "promised_time": promised_time,
            "amount": int(order["amount"]),
            "delivered_time": delivered_time or None,
            "late_minutes": late_minutes
        }
        
        
# AI-assisted (ChatGPT), checked by me.

    def search_policy(self, query):
        return {
            "query": query,
            "results": self.search.search(query, k=3)
        }



    def check_pincode(self, pincode):
        pincode = str(pincode).strip()

        # Check whether pincode contains exactly 6 digits
        if not pincode.isdigit() or len(pincode) != 6:
            return {"error": "pincode must have 6 digits"}

        # Find the pincode in the zones dictionary
        zone = self.zones.get(pincode)

        # Pincode not found
        if zone is None:
            return {
                "pincode": pincode,
                "area": None,
                "serviceable": False,
                "delivery_fee": None
            }

        # Convert CSV values into proper Python types
        return {
            "pincode": pincode,
            "area": zone["area"],
            "serviceable": zone["serviceable"].strip().lower() == "yes",
            "delivery_fee": (
                int(zone["delivery_fee"])
                if zone["serviceable"].strip().lower() == "yes"
                else None
            )
        }


    # AI-assisted (ChatGPT), checked by me.
    def calculate_refund(self, order_id, reason):
        order = self.get_order(order_id)

        # Stop if the order does not exist
        if "error" in order:
            return order

        # Only delivered orders can receive refunds
        if order["status"] != "Delivered":
            return {
                "error": (
                    f"order {order['order_id']} is {order['status']}; "
                    "only delivered orders can be refunded"
                )
            }

        # Decide the refund percentage
        if reason == "late":
            if order["late_minutes"] >= 60:
                percent = 50
            elif order["late_minutes"] >= 30:
                percent = 25
            else:
                percent = 0
        elif reason == "quality":
            percent = 50
        elif reason == "wrong_item":
            percent = 100

        # Calculate refund, rounding halves up
        refund = (order["amount"] * percent + 50) // 100

        return {
            "order_id": order["order_id"],
            "reason": reason,
            "percent": percent,
            "refund": refund,
            "needs_approval": refund > 300
        }


    # AI-assisted (ChatGPT), checked by me.
    def issue_refund(self, order_id, amount):
        order_id = order_id.strip().upper()

        # Check whether the order exists
        if order_id not in self.orders:
            return {"error": f"order {order_id} not found"}

        # Check whether a refund already exists
        for refund in self.refunds:
            if refund["order_id"] == order_id:
                return {"error": f"order {order_id} already refunded"}

        # Create and save the refund
        refund = {
            "order_id": order_id,
            "amount": amount,
            "refund_id": "RF-" + order_id
        }

        self.refunds.append(refund)

        # Return a copy of the refund
        return refund.copy()


    # AI-assisted (ChatGPT), checked by me.
    def escalate_to_human(self, order_id, summary):
        # Clean the order ID
        order_id = order_id.strip().upper()

        # Generate the next ticket number
        ticket_number = len(self.escalations) + 1
        ticket = f"ESC-{ticket_number:03d}"

        # Create escalation details
        escalation = {
            "ticket": ticket,
            "message": "A supervisor will call you within 2 hours."
        }

        # Save the escalation
        self.escalations.append(escalation.copy())

        # Return the escalation details
        return escalation


    # AI-assisted (ChatGPT), checked by me.
    def call(self, name, arguments):
        # 1. Check whether the tool name exists
        tool_schema = None

        for tool in TOOLS:
            if tool["function"]["name"] == name:
                tool_schema = tool["function"]
                break

        if tool_schema is None:
            return {"error": f"unknown tool: {name}"}

        # 2. Convert JSON string into a Python dictionary
        if isinstance(arguments, str):
            try:
                arguments = json.loads(arguments)
            except json.JSONDecodeError:
                return {"error": "arguments are not valid JSON"}

        # Arguments must be a dictionary
        if not isinstance(arguments, dict):
            return {"error": "arguments must be an object"}

        # 3. Read the tool's argument schema
        parameters = tool_schema["parameters"]
        properties = parameters["properties"]
        required = parameters.get("required", [])

        # 4. Check missing required arguments
        for arg in required:
            if arg not in arguments:
                return {"error": f"missing argument: {arg}"}

        # 5. Check unexpected arguments and argument types
        for arg, value in arguments.items():

            if arg not in properties:
                return {"error": f"unexpected argument: {arg}"}

            expected_type = properties[arg]["type"]

            if expected_type == "string":
                if not isinstance(value, str):
                    return {"error": f"argument {arg} must be string"}

            elif expected_type == "integer":
                # bool is a subclass of int in Python.
                # Therefore, explicitly reject True and False.
                if isinstance(value, bool) or not isinstance(value, int):
                    return {"error": f"argument {arg} must be integer"}

            # 6. Check allowed enum values
            allowed_values = properties[arg].get("enum")

            if allowed_values is not None and value not in allowed_values:
                return {
                    "error": (
                        f"{arg} must be one of: "
                        + ", ".join(allowed_values)
                    )
                }

        # 7. Execute the correct tool
        tool_methods = {
            "get_order": self.get_order,
            "check_pincode": self.check_pincode,
            "search_policy": self.search_policy,
            "calculate_refund": self.calculate_refund,
            "issue_refund": self.issue_refund,
            "escalate_to_human": self.escalate_to_human
        }

        try:
            return tool_methods[name](**arguments)

        except Exception as exc:
            return {"error": f"tool failed: {type(exc).__name__}"}


    def __init__(self, data_dir="data", docs_dir="docs"):

        # Read orders.csv
        orders_path = os.path.join(data_dir, "orders.csv")

        with open(orders_path, "r", encoding="utf-8", newline="") as file:
            reader = csv.DictReader(file)
            self.orders = {
                row["order_id"]: row for row in reader
            }

        # Read zones.csv
        zones_path = os.path.join(data_dir, "zones.csv")

        with open(zones_path, "r", encoding="utf-8", newline="") as file:
            reader = csv.DictReader(file)
            self.zones = {
                row["pincode"]: row for row in reader
            }

        # Connect policy search
        self.search = PolicySearch(docs_dir)

        # Store refund and escalation records
        self.refunds = []
        self.escalations = []

