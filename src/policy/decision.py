from dataclasses import dataclass, field
from typing import Dict, Optional, Any
from .intent import IntentCategory, SpecificIntent
from .rules import PolicyOutcome, RiskLevel

@dataclass
class PolicyDecision:
    """
    Immutable result object from the Policy Gate.
    Contains everything the Coordinator needs to proceed.
    """
    outcome: PolicyOutcome
    
    # Classification
    category: IntentCategory
    specific_intent: Optional[SpecificIntent] = None
    
    # Execution parameters (if ALLOW)
    action_tool_name: Optional[str] = None
    action_params: Dict[str, Any] = field(default_factory=dict)
    
    # Metadata
    risk_level: RiskLevel = RiskLevel.NONE
    reason: str = "" # Why was it denied or confirmed?
    confidence: float = 1.0
    
    def is_safe(self) -> bool:
        return self.outcome in [PolicyOutcome.ALLOW, PolicyOutcome.DEFER_TO_BRAIN]

    def requires_ui(self) -> bool:
        return self.outcome == PolicyOutcome.ALLOW_WITH_CONFIRMATION
