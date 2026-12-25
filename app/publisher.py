import logging
import sqlite3
import time

import pika

from app.database import init_db
from app.events import pending_events, publish_pending
from event_contract import OrderCompleted, QUEUE_NAME
from messaging import connect, declare_queue

logger = logging.getLogger(__name__)


class RabbitPublisher:
    def __init__(self, channel):
        self.channel = channel

    def publish(self, event: OrderCompleted) -> None:
        self.channel.basic_publish(
            exchange="",
            routing_key=QUEUE_NAME,
            body=event.model_dump_json().encode(),
            mandatory=True,
            properties=pika.BasicProperties(
                content_type="application/json",
                delivery_mode=2,
                message_id=str(event.order_id),
            ),
        )


def publish_batch() -> int:
    if not pending_events():
        return 0
    connection = connect()
    try:
        channel = connection.channel()
        declare_queue(channel)
        channel.confirm_delivery()
        return publish_pending(RabbitPublisher(channel))
    finally:
        if connection.is_open:
            connection.close()


def main():
    logging.basicConfig(level=logging.INFO)
    logging.getLogger("pika").setLevel(logging.WARNING)
    init_db()
    while True:
        try:
            count = publish_batch()
            if count:
                logger.info("Published %d completion events", count)
        except (pika.exceptions.AMQPError, OSError, sqlite3.Error):
            logger.warning("Publication unavailable; pending events retained")
        time.sleep(2)


if __name__ == "__main__":
    main()
