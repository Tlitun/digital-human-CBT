from app.models.domain import AgentName, SessionPhase, SessionState


BASE_CHAIN = [
    AgentName.AALLIANCE,
    AgentName.AMOOD,
    AgentName.AAGENDA,
    AgentName.AINFO,
]

CORE_CHAIN = [
    AgentName.AISSUE,
    AgentName.ACOG,
    AgentName.AGOAL,
    AgentName.ABEHAV,
]


class CBTStateMachine:
    def next_phase_for_execution(self, state: SessionState) -> SessionPhase:
        if state.phase == SessionPhase.CRISIS_STOP:
            return SessionPhase.CRISIS_STOP
        if state.phase in {SessionPhase.INIT, SessionPhase.BASE_SERVICE}:
            if state.trust_established and state.mood_score is not None and state.agenda:
                return SessionPhase.CORE_CBT
            return SessionPhase.BASE_SERVICE
        return state.phase

    def chain_for_state(self, state: SessionState) -> list[AgentName]:
        phase = self.next_phase_for_execution(state)
        if phase == SessionPhase.BASE_SERVICE:
            return BASE_CHAIN
        if phase == SessionPhase.CORE_CBT:
            return CORE_CHAIN
        return []

    def advance_after_execution(self, state: SessionState) -> SessionState:
        updated = state.model_copy(deep=True)
        if updated.phase == SessionPhase.CRISIS_STOP:
            updated.substage = "crisis_intervention"
            return updated
        if updated.phase in {SessionPhase.INIT, SessionPhase.BASE_SERVICE}:
            if updated.trust_established and updated.mood_score is not None and updated.agenda:
                updated.phase = SessionPhase.CORE_CBT
                updated.substage = "issue_discussion"
            else:
                updated.phase = SessionPhase.BASE_SERVICE
                updated.substage = "base_service"
            return updated
        if updated.phase == SessionPhase.CORE_CBT:
            updated.substage = "behavior_activation"
        return updated
