from __future__ import annotations

from app.models.domain import ArtifactType, BlackboardArtifact


class Blackboard:
    def __init__(self) -> None:
        self._artifacts: list[BlackboardArtifact] = []

    def write(self, artifact: BlackboardArtifact) -> None:
        self._artifacts.append(artifact)

    def artifacts(self) -> list[BlackboardArtifact]:
        return list(self._artifacts)

    def latest(self, artifact_type: ArtifactType) -> BlackboardArtifact | None:
        for artifact in reversed(self._artifacts):
            if artifact.artifact_type == artifact_type:
                return artifact
        return None

    def as_context(self) -> dict[str, object]:
        return {
            "artifacts": [artifact.model_dump(mode="json") for artifact in self._artifacts],
        }
