"""State machine for document processing status transitions."""

from enum import Enum
from typing import Dict, List


class ProcessingStatus(str, Enum):
    """Document processing status enum."""
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class ProcessingStateMachine:
    """
    Validate processing status transitions.

    State diagram:
        PENDING → PROCESSING → COMPLETED (terminal)
                            → FAILED → PENDING (retry)

    Attributes:
        ALLOWED_TRANSITIONS: Valid state transitions mapping
    """

    ALLOWED_TRANSITIONS: Dict[ProcessingStatus, List[ProcessingStatus]] = {
        ProcessingStatus.PENDING: [ProcessingStatus.PROCESSING],
        ProcessingStatus.PROCESSING: [
            ProcessingStatus.COMPLETED,
            ProcessingStatus.FAILED
        ],
        ProcessingStatus.COMPLETED: [],  # Terminal state
        ProcessingStatus.FAILED: [ProcessingStatus.PENDING],  # Can retry
    }

    @classmethod
    def can_transition(cls, from_status: str, to_status: str) -> bool:
        """
        Check if status transition is allowed.

        Args:
            from_status: Current status string
            to_status: Target status string

        Returns:
            True if transition is valid, False otherwise

        Example:
            >>> ProcessingStateMachine.can_transition("PENDING", "PROCESSING")
            True
            >>> ProcessingStateMachine.can_transition("COMPLETED", "PENDING")
            False
        """
        try:
            from_state = ProcessingStatus(from_status)
            to_state = ProcessingStatus(to_status)
            return to_state in cls.ALLOWED_TRANSITIONS[from_state]
        except (ValueError, KeyError):
            return False

    @classmethod
    def validate_transition(cls, from_status: str, to_status: str) -> None:
        """
        Validate transition or raise error.

        Args:
            from_status: Current status string
            to_status: Target status string

        Raises:
            ValueError: If transition is invalid

        Example:
            >>> ProcessingStateMachine.validate_transition("PENDING", "PROCESSING")
            # No error

            >>> ProcessingStateMachine.validate_transition("COMPLETED", "PENDING")
            ValueError: Invalid status transition: COMPLETED → PENDING
        """
        if not cls.can_transition(from_status, to_status):
            allowed = cls.get_allowed_transitions(from_status)
            raise ValueError(
                f"Invalid status transition: {from_status} → {to_status}. "
                f"Allowed transitions from {from_status}: {allowed}"
            )

    @classmethod
    def get_allowed_transitions(cls, from_status: str) -> List[str]:
        """
        Get list of allowed next statuses.

        Args:
            from_status: Current status string

        Returns:
            List of allowed next status values

        Example:
            >>> ProcessingStateMachine.get_allowed_transitions("PENDING")
            ['PROCESSING']
            >>> ProcessingStateMachine.get_allowed_transitions("PROCESSING")
            ['COMPLETED', 'FAILED']
        """
        try:
            state = ProcessingStatus(from_status)
            return [s.value for s in cls.ALLOWED_TRANSITIONS[state]]
        except (ValueError, KeyError):
            return []

    @classmethod
    def is_terminal_state(cls, status: str) -> bool:
        """
        Check if status is a terminal state (no outgoing transitions).

        Args:
            status: Status string to check

        Returns:
            True if terminal state, False otherwise

        Example:
            >>> ProcessingStateMachine.is_terminal_state("COMPLETED")
            True
            >>> ProcessingStateMachine.is_terminal_state("PENDING")
            False
        """
        try:
            state = ProcessingStatus(status)
            return len(cls.ALLOWED_TRANSITIONS[state]) == 0
        except (ValueError, KeyError):
            return False
