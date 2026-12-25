"""Publishes events to Kafka and waits for the broker to confirm each one."""

import json
import logging

from django.conf import settings

logger = logging.getLogger(__name__)

_producer = None


class PublishError(Exception):
    """Kafka did not confirm the message in time."""


def _get_producer():
    global _producer
    if _producer is None:
        # Imported here so tests and local runs work without Kafka.
        from confluent_kafka import Producer

        _producer = Producer(
            {
                "bootstrap.servers": settings.KAFKA_BOOTSTRAP_SERVERS,
                "acks": "all",  # wait until the message is safely stored
                "enable.idempotence": True,  # no duplicates from producer-side retries
                "message.timeout.ms": int(settings.KAFKA_PUBLISH_TIMEOUT_SECONDS * 1000),
            }
        )
    return _producer


def publish(topic: str, key: str, event: dict) -> None:
    if not settings.KAFKA_ENABLED:
        logger.info("Kafka disabled, not publishing %s %s", event["event_type"], event["event_id"])
        return

    errors = []

    def on_delivery(err, _msg):
        if err is not None:
            errors.append(err)

    try:
        producer = _get_producer()
        producer.produce(
            topic, key=key.encode(), value=json.dumps(event).encode(), on_delivery=on_delivery
        )
        not_delivered = producer.flush(settings.KAFKA_PUBLISH_TIMEOUT_SECONDS + 1)
    except Exception as exc:  # BufferError or KafkaException from the client
        raise PublishError(str(exc)) from exc

    if not_delivered or errors:
        raise PublishError(f"Kafka did not confirm {event['event_type']}: {errors or 'timeout'}")

    logger.info("Published %s %s to %s", event["event_type"], event["event_id"], topic)
