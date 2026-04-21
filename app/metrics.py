from prometheus_client import Counter

EVENTS_PROCESSED = Counter(
    "events_processed_total",
    "Events stored successfully.",
)

EVENTS_DEDUPED = Counter(
    "events_deduped_total",
    "Events skipped as duplicate event_id.",
)

EVENTS_FAILED = Counter(
    "events_failed_total",
    "Handler failures after inner retries.",
)
