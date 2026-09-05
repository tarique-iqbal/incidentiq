from __future__ import annotations

from typing import Literal

from incidentiq.agent.graph.state import AgentState
from incidentiq.config.constants import MAX_AGENT_ITERATIONS

_RouteTarget = Literal["execute_tools", "root_cause_analysis"]


def route_after_evaluate_evidence(state: AgentState) -> _RouteTarget:
    """Loops back to execute more tools unless evidence is sufficient, the plan is exhausted,
    or the iteration budget is spent — whichever comes first guarantees termination."""
    if state["sufficient"]:
        return "root_cause_analysis"
    if state["iteration"] >= MAX_AGENT_ITERATIONS:
        return "root_cause_analysis"
    if not state["planned_tools"]:
        return "root_cause_analysis"
    return "execute_tools"
