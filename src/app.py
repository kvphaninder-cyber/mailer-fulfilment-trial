import logging

logger = logging.getLogger()
logger.setLevel(logging.INFO)


def lambda_handler(event, context):
    logger.info("Received mailer fulfilment event")

    event_id = event.get("eventId")

    if not event_id:
        raise ValueError("eventId is required")

    event_type = event.get("type")

    if event_type != "mailer.fulfilment.requested.v1":
        raise ValueError("Invalid event type")

    data = event.get("data")

    if not isinstance(data, dict):
        raise ValueError("data is required and must be an object")

    required_fields = [
        "fulfilmentRequestId",
        "campaignId",
        "format",
        "recipientCount",
    ]

    for field in required_fields:
        if field not in data:
            raise ValueError(f"{field} is required")
    recipient_count = data["recipientCount"]

    if not isinstance(recipient_count, int) or recipient_count <= 0:
        raise ValueError("recipientCount must be a positive integer")

    logger.info(
        "Mailer fulfilment event processed successfully: eventId=%s",
        event_id,
    )

    return {
        "statusCode": 200,
        "message": "Event processed successfully",
        "eventId": event_id,
    }