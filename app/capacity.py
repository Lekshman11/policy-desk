"""Capacity, token cost, and unit-economics math. Pure functions with no I/O."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Load:
    users: int = 10_000
    daily_active_share: float = 0.2
    questions_per_active_user: float = 5
    peak_hour_share: float = 0.15
    burst_factor: float = 5
    input_tokens: int = 3000
    output_tokens: int = 500
    model_seconds: float = 2.0
    cache_hit_share: float = 0.0
    price_input_per_million: float = 0.3
    price_output_per_million: float = 2.5


def estimate(load: Load) -> dict[str, float]:
    """Return daily traffic, Little's-law concurrency, token volume, and model spend."""
    # Total questions asked across active staff in one day.
    questions = load.users * load.daily_active_share * load.questions_per_active_user
    # Average arrival rate across all 86,400 seconds in a day.
    average = questions / 86_400
    # Peak-hour arrival rate assuming peak_hour_share of daily traffic falls in 3,600 seconds.
    peak = questions * load.peak_hour_share / 3600
    # Short-window burst rate scaled above the peak-hour average.
    burst = peak * load.burst_factor
    # Only cache misses trigger an AI model call.
    uncached_share = 1 - load.cache_hit_share
    calls = questions * uncached_share
    input_tokens = calls * load.input_tokens
    output_tokens = calls * load.output_tokens
    # Model spend billed per 1M input and output tokens.
    cost_day = (
        input_tokens * load.price_input_per_million
        + output_tokens * load.price_output_per_million
    ) / 1_000_000
    return {
        "questions_per_day": questions,
        "average_per_second": average,
        "peak_per_second": peak,
        "burst_per_second": burst,
        # Little's law (L = lambda * W): concurrent calls = uncached burst rate * model latency.
        "model_calls_in_flight": burst * uncached_share * load.model_seconds,
        "input_tokens_per_day": input_tokens,
        "output_tokens_per_day": output_tokens,
        "model_cost_per_day": cost_day,
        "model_cost_per_month": cost_day * 30,
    }


def price_per_user(
    model_month: float, fixed_month: float, users: int, gross_margin: float
) -> dict[str, float]:
    """Compute monthly unit cost and target price per user for a given gross margin."""
    if users <= 0:
        raise ValueError("users must be positive")
    if not 0 <= gross_margin < 1:
        raise ValueError("gross_margin must be between 0 and 1")
    # Spread both variable AI spend and fixed hosting/ops costs across all users.
    cost = (model_month + fixed_month) / users
    # Price so that (price - cost) / price == gross_margin.
    price = cost / (1 - gross_margin)
    return {"cost_per_user": cost, "price_per_user": price}
