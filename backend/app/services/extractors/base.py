
from abc import ABC, abstractmethod
from typing import Any


class BaseExtractor(ABC):

    @abstractmethod
    def extract(
        self,
        lines: list[dict[str, Any]]
    ) -> dict[str, Any]:
        """Extract structured fields from OCR lines."""
        raise NotImplementedError
