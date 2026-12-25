"""Long-running process: reads feedback results from Kafka and saves them.

Run with:  python manage.py consume_feedback
"""

import json
import logging
import signal

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import close_old_connections

from learning.events.handlers import InvalidEvent, handle_event
from learning.events.schemas import FEEDBACK_COMPLETED, FEEDBACK_FAILED

logger = logging.getLogger("learning.consumer")


class Command(BaseCommand):
    help = "Consume feedback.completed and feedback.failed events from Kafka."

    def handle(self, *args, **options):
        from confluent_kafka import Consumer, KafkaError

        consumer = Consumer(
            {
                "bootstrap.servers": settings.KAFKA_BOOTSTRAP_SERVERS,
                "group.id": settings.KAFKA_CONSUMER_GROUP,
                "auto.offset.reset": "earliest",
                # We commit by hand, only after a message is saved (at-least-once delivery).
                "enable.auto.commit": False,
            }
        )
        consumer.subscribe([FEEDBACK_COMPLETED, FEEDBACK_FAILED])

        running = True

        def stop(_signum, _frame):
            nonlocal running
            running = False

        signal.signal(signal.SIGTERM, stop)  # docker stop
        signal.signal(signal.SIGINT, stop)  # Ctrl+C

        logger.info("Consumer started, waiting for feedback events")
        try:
            while running:
                message = consumer.poll(1.0)
                if message is None:
                    continue
                if message.error():
                    if message.error().code() != KafkaError._PARTITION_EOF:
                        logger.warning("Kafka error: %s", message.error())
                    continue

                close_old_connections()  # drop a stale DB connection in this long-running process
                try:
                    event = json.loads(message.value())
                    outcome = handle_event(event)
                except (json.JSONDecodeError, InvalidEvent) as exc:
                    # A broken message will never succeed, so skip it instead of blocking the topic.
                    logger.error("Skipping bad message at offset %s: %s", message.offset(), exc)
                    consumer.commit(message=message, asynchronous=False)
                    continue
                # Any other error (e.g. database down) is NOT caught: the process exits without
                # committing, Docker restarts it, and the same message is read again.

                logger.info(
                    "%s %s -> %s",
                    event.get("event_type"),
                    event.get("event_id"),
                    outcome,
                )
                consumer.commit(message=message, asynchronous=False)
        finally:
            consumer.close()
            logger.info("Consumer stopped")
