"""Request and response schemas with strict input validation."""

from pydantic import BaseModel, Field, field_validator
import re
import uuid


class QueryRequest(BaseModel):
    """Validated user query input."""

    query: str = Field(
        ...,
        min_length=3,
        max_length=500,
        description="Natural language question about the data",
        examples=["What is the total revenue for São Paulo?"],
    )

    @field_validator("query")
    @classmethod
    def sanitize_query(cls, v: str) -> str:
        """Strip whitespace and reject suspicious patterns."""
        v = v.strip()
        if not v:
            raise ValueError("Query cannot be empty or whitespace only.")

        # Block obvious prompt injection attempts
        injection_patterns = [
            r"ignore\s+(previous|above|all)\s+(instructions|prompts)",
            r"system\s*:\s*",
            r"<\s*/?\s*system\s*>",
            r"you\s+are\s+now",
            r"forget\s+(everything|all|your)",
            r"act\s+as\s+(a|an)\s+",
        ]
        lower_v = v.lower()
        for pattern in injection_patterns:
            if re.search(pattern, lower_v):
                raise ValueError("Query contains disallowed patterns.")

        return v


class QueryResponse(BaseModel):
    """Structured response returned to the user."""

    query_id: str = Field(
        default_factory=lambda: str(uuid.uuid4()),
        description="Unique identifier for this query",
    )
    answer: str = Field(
        ...,
        description="Human-friendly response",
    )


class ErrorResponse(BaseModel):
    """Safe error response — never exposes internals."""

    detail: str = Field(..., description="User-friendly error message")
