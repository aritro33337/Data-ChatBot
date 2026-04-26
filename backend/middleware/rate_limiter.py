"""Rate limiting configuration using SlowAPI."""

from slowapi import Limiter
from slowapi.util import get_remote_address

# Create the limiter instance — keyed by client IP
limiter = Limiter(key_func=get_remote_address)
