"""Record named tool invocations and their JSON outputs."""

from functools import wraps

from .ledger import canonical, sha256


class Capture:
    def __init__(self, ledger):
        self.ledger = ledger

    def tool(self, step, *, unseeded=False):
        def decorate(function):
            @wraps(function)
            def call(**arguments):
                identity = {"step": step, "name": function.__name__}
                self.ledger.append("tool_call", {**identity, "arguments": arguments,
                                                 "unseeded": unseeded})
                try:
                    result = function(**arguments)
                    digest = sha256(canonical(result))
                except Exception as error:
                    self.ledger.append("tool_error", {**identity, "error": type(error).__name__})
                    raise
                self.ledger.append("tool_result", {**identity, "result": result})
                self.ledger.append("output_hash", {**identity, "sha256": digest})
                return result
            return call
        return decorate
