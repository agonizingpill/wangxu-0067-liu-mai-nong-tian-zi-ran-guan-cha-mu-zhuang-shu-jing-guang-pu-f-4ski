"""Run Elastic Net diameter estimation tasks."""
from core.errors import DomainError
from domain.estimates import calculate


def run(conn,kind,payload):
    if kind=="estimate_diameter":
        return calculate(conn,payload["code"])
    raise DomainError(422,"Unknown strip observation task")
