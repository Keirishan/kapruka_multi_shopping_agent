import re

from fastapi import HTTPException, status

INJECTION_PATTERNS = (
    re.compile(r"ignore\s+(all\s+)?previous\s+instructions", re.I),
    re.compile(r"reveal\s+(the\s+)?system\s+prompt", re.I),
    re.compile(r"(developer|system)\s+message\s*:", re.I),
    re.compile(r"call\s+an?\s+unapproved\s+tool", re.I),
)


def validate_user_message(message: str) -> None:
    if any(pattern.search(message) for pattern in INJECTION_PATTERNS):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error_code": "UNSAFE_INPUT",
                "message": (
                    "The request contains instruction-like content that cannot be processed."
                ),
            },
        )
