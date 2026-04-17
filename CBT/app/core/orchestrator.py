from __future__ import annotations

from app.core.blackboard import Blackboard
from app.models.domain import AgentContext, ExecutionPlan, ExecutionTrace, ParsedUserInput, SessionState


class Orchestrator:
    def __init__(self, agents: dict[str, object]) -> None:
        self.agents = agents

    async def execute(
        self,
        *,
        plan: ExecutionPlan,
        session_state: SessionState,
        parsed_input: ParsedUserInput,
        metadata: dict,
    ) -> tuple[ExecutionTrace, Blackboard]:
        blackboard = Blackboard()
        results = []
        active_agents = []
        for task in plan.tasks:
            agent = self.agents[task.agent_name.value]
            ctx = AgentContext(
                session_state=session_state,
                parsed_input=parsed_input,
                blackboard_view=blackboard.as_context(),
                metadata=metadata,
            )
            result = await agent.run(task, ctx)
            if result.artifact is not None:
                blackboard.write(result.artifact)
            results.append(result)
            active_agents.append(task.agent_name)
        return ExecutionTrace(active_agents=active_agents, results=results), blackboard
