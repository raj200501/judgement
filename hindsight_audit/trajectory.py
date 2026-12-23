from dataclasses import dataclass, field
from typing import List, Optional, Hashable, Union

@dataclass(frozen=True)
class Step:
    action: str                 # the command / tool call (normalized however you like)
    observation: str = ""       # what the environment returned
    thought: str = ""           # free-text reasoning (NOT used to define identity: sampling makes it differ)
    t: Optional[Union[float, str]] = None   # timestamp, if the source has one (carried through, never used for identity)

    def key(self):
        """Identity of a step for prefix matching: action + observation (thoughts excluded)."""
        return (self.action, self.observation)

@dataclass
class Trajectory:
    id: Hashable
    group: Hashable             # context key: same task, same inputs, same agent version (e.g. task|prompt|model)
    steps: List[Step]
    outcome: float              # 1 = success, 0 = failure (or any numeric outcome)
    meta: dict = field(default_factory=dict)
