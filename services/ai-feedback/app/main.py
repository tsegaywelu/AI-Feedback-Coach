"""The worker process: consume submission.created -> call the LLM -> produce the result.

Run with:  python -m app.main
"""

import json
import logging
import os
import signal

from confluent_kafka import Consumer, KafkaError, Producer

from .config import Settings
from .events import SUBMISSION_CREATED
from .llm import get_provider
from .processor import InvalidSubmissionEvent, process_submission

logger = logging.getLogger("ai_feedback")


def main() -> None:
    logging.basicConfig(
        level=os.environ.get("LOG_LEVEL", "INFO"),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    settings = Settings.from_env()
    provider = get_provider(settings)

    consumer = Consumer(
        {
            "bootstrap.servers": settings.kafka_bootstrap_servers,
            "group.id": settings.kafka_group_id,
            "auto.offset.reset": "earliest",
            "enable.auto.commit": False,  # commit only after the result is published
        }
    )
    producer = Producer(
        {"bootstrap.servers": settings.kafka_bootstrap_servers, "acks": "all", "enable.idempotence": True}
    )
    consumer.subscribe([SUBMISSION_CREATED])

    running = True

    def stop(_signum, _frame):
        nonlocal running
        running = False

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)

    logger.info("Worker started with provider=%s model=%s", settings.llm_provider, provider.model_name)
    try:
        while running:
            message = consumer.poll(1.0)
            if message is None:
                continue
            if message.error():
                if message.error().code() != KafkaError._PARTITION_EOF:
                    logger.warning("Kafka error: %s", message.error())
                continue

            try:
                event = json.loads(message.value())
                result = process_submission(event, provider, settings.max_retries)
            except (json.JSONDecodeError, InvalidSubmissionEvent) as exc:
                logger.error("Skipping bad message at offset %s: %s", message.offset(), exc)
                consumer.commit(message=message, asynchronous=False)
                continue

            publish(producer, result)
            consumer.commit(message=message, asynchronous=False)
    finally:
        consumer.close()
        producer.flush(5)
        logger.info("Worker stopped")


def publish(producer: Producer, event: dict) -> None:
    producer.produce(
        event["event_type"],  # topic name = event type
        key=str(event["data"]["submission_id"]).encode(),
        value=json.dumps(event).encode(),
    )
    if producer.flush(10) > 0:
        # Not confirmed: crash without committing, so the submission is processed again after restart.
        raise RuntimeError("Kafka did not confirm the result event")
    logger.info("Published %s for submission %s", event["event_type"], event["data"]["submission_id"])


if __name__ == "__main__":
    main()
