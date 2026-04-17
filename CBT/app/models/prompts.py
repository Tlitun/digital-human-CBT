from collections.abc import Mapping


class PromptRegistry:
    def __init__(self) -> None:
        self._prompts: dict[str, str] = {
            "aui.parse": (
                "You are the user-interface agent. Convert input into JSON with intent, emotion cues, topics, and summary."
            ),
            "aui.render": (
                "You are the empathic rendering agent. Turn the structured CBT output into warm, safe user-facing language."
            ),
            "abrain.plan": (
                "You are the CBT brain. Select the next agent chain and keep the process evidence-based, safe, and structured."
            ),
            "abrain.synthesize": (
                "You are the CBT brain. Merge agent artifacts into a concise backend draft and update session state."
            ),
            "aalliance": "Build trust, set expectations, and reinforce collaboration.",
            "amood": "Assess current mood on a 0-10 scale and normalize emotional check-ins.",
            "aagenda": "Set a focused agenda for the current counseling turn.",
            "ainfo": "Collect relevant background on stressors, sleep, and context.",
            "aissue": "Help the user describe the activating event, thoughts, emotions, and behavior links.",
            "acog": "Guide the user to examine and reframe unhelpful automatic thoughts.",
            "agoal": "Transform insights into a SMART goal.",
            "abehav": "Create a concrete behavioral activation plan.",
        }

    def get(self, key: str) -> str:
        return self._prompts[key]

    def all(self) -> Mapping[str, str]:
        return self._prompts
