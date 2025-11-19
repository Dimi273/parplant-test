"""Base processor class for all document processing utilities."""

import logging
from abc import ABC, abstractmethod
from typing import Any, Generic, TypeVar

InputT = TypeVar("InputT")
OutputT = TypeVar("OutputT")


class BaseProcessor(ABC, Generic[InputT, OutputT]):
    """
    Base processor for document processing utilities.

    Provides:
        - Consistent logging
        - Input validation interface
        - Processing abstraction

    Type Parameters:
        InputT: Type of input data
        OutputT: Type of output data
    """

    def __init__(self) -> None:
        """Initialize processor with logger."""
        self.logger = logging.getLogger(self.__class__.__name__)
        self.logger.info(f"{self.__class__.__name__} initialized")

    @abstractmethod
    def process(self, input_data: InputT) -> OutputT:
        """
        Process input data.

        Args:
            input_data: Input data to process

        Returns:
            Processed output

        Raises:
            NotImplementedError: Must be implemented by subclass
        """
        raise NotImplementedError("Subclass must implement process()")

    def validate_input(self, input_data: InputT) -> bool:
        """
        Validate input data (can be overridden).

        Args:
            input_data: Input data to validate

        Returns:
            True if valid

        Raises:
            ValueError: If validation fails
        """
        if input_data is None:
            raise ValueError("Input data cannot be None")
        return True
