import os

import pika

from event_contract import QUEUE_NAME


def connect():
    return pika.BlockingConnection(pika.ConnectionParameters(
        host=os.getenv("RABBITMQ_HOST", "127.0.0.1"),
        port=int(os.getenv("RABBITMQ_PORT", "5672")),
        credentials=pika.PlainCredentials(
            os.getenv("RABBITMQ_USER", "guest"),
            os.getenv("RABBITMQ_PASSWORD", "guest"),
        ),
        heartbeat=30,
        blocked_connection_timeout=10,
        socket_timeout=5,
        stack_timeout=10,
        connection_attempts=1,
    ))


def declare_queue(channel):
    channel.queue_declare(queue=QUEUE_NAME, durable=True)
