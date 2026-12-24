import logging
import sqlite3
import time

import pika
from pydantic import ValidationError

from event_contract import OrderCompleted, QUEUE_NAME
from messaging import connect, declare_queue
from statistics_service.database import init_db, record_sale

logger = logging.getLogger(__name__)


def handle_message(channel, method, properties, body):
    try:
        event = OrderCompleted.model_validate_json(body)
        record_sale(event)
    except (ValidationError, ValueError):
        logger.warning("Rejected invalid or conflicting completion event")
        channel.basic_nack(delivery_tag=method.delivery_tag, requeue=False)
        return
    # If SQLite fails, no ACK is sent; connection closure permits redelivery.
    channel.basic_ack(delivery_tag=method.delivery_tag)


def consume():
    connection = connect()
    try:
        channel = connection.channel()
        declare_queue(channel)
        channel.basic_qos(prefetch_count=1)
        channel.basic_consume(queue=QUEUE_NAME, on_message_callback=handle_message)
        channel.start_consuming()
    finally:
        if connection.is_open:
            connection.close()


def main():
    logging.basicConfig(level=logging.INFO)
    logging.getLogger("pika").setLevel(logging.WARNING)
    init_db()
    while True:
        try:
            consume()
        except (pika.exceptions.AMQPError, OSError, sqlite3.Error):
            logger.warning("Statistics consumer unavailable; retrying")
        time.sleep(2)


if __name__ == "__main__":
    main()
