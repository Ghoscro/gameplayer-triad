"""Precondition-aware exploration guard.

Prevents the Crafter Seed-34 failure mode where an agent continues executing
open-ended exploration actions ('explore') after inventory preconditions for
crafting or objective completion are already satisfied (e.g. holding 7 wood
while never triggering workbench placement).
"""

from __future__ import annotations

from typing import Mapping, Optional

from .models import ActionChunk, ActionProposal, PreconditionSpec


class PreconditionGuard:
    """Overrides redundant exploration proposals once task material preconditions hold."""

    def __init__(self, spec: Optional[PreconditionSpec] = None) -> None:
        self.spec = spec

    def preconditions_met(self, inventory: Mapping[str, int]) -> bool:
        if self.spec is None:
            return False
        return all(
            int(inventory.get(item, 0)) >= int(req)
            for item, req in self.spec.required_items.items()
        )

    def filter_proposal(
        self,
        proposal: ActionProposal,
        inventory: Mapping[str, int],
        override_chunk: ActionChunk,
    ) -> tuple[ActionProposal, bool]:
        """Return (possibly overridden proposal, was_overridden)."""
        if self.spec is None or not self.preconditions_met(inventory):
            return proposal, False
        if proposal.intent_kind in self.spec.forbidden_action_tags:
            upgraded = ActionProposal(
                tick=proposal.tick,
                lease_id=proposal.lease_id,
                save_epoch=proposal.save_epoch,
                intent_kind=self.spec.required_action_tag,
                chunk=override_chunk,
                cost_item=proposal.cost_item,
                cost_amount=proposal.cost_amount,
                reward_item=proposal.reward_item,
            )
            return upgraded, True
        return proposal, False
