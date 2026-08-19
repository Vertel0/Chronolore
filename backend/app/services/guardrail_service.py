"""
Guardrail Service: Verifies that AI generated answers do not contain future spoilers.
"""

from typing import List, Tuple
from sqlalchemy.orm import Session
from backend.app.models.domain import EntityFact, Entity


class GuardrailService:
    @staticmethod
    def validate_anti_spoiler(db: Session, work_id: str, answer_text: str, timeline_index: int) -> Tuple[bool, str]:
        """
        Scans answer_text against facts that become valid AFTER timeline_index.
        Returns (is_passed, notes).
        """
        # Query future facts for this work's entities
        future_facts = db.query(EntityFact).join(Entity).filter(
            Entity.work_id == work_id,
            EntityFact.valid_from_timeline_index > timeline_index
        ).all()

        answer_lower = answer_text.lower()
        detected_spoilers = []

        for fact in future_facts:
            val_lower = fact.attribute_value.lower()
            # If a unique key string or sensitive fact from the future appears in the answer:
            # E.g., if "deceased" or "executed" or "secret targaryen" appears for a character whose future fact says so
            words = [w.strip(".,!?()") for w in val_lower.split() if len(w) > 4]
            # Match sensitive phrases (e.g. "killed by", "son of lyanna", "poisoned")
            for phrase in ["killed", "executed", "dead", "murdered", "secret", "betrays", "revealed"]:
                if phrase in val_lower and phrase in answer_lower:
                    detected_spoilers.append(f"Contains future event keyword '{phrase}' from {fact.source_label}")

        if detected_spoilers:
            unique_notes = "; ".join(set(detected_spoilers))
            return False, f"Anti-Spoiler Guardrail Triggered: {unique_notes}"

        return True, "Passed: No future lore leakage detected."
