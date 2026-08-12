# Centralized Mailer Fulfilment Service - Design

## Overview

The goal of this design is to provide a secure, reliable, and maintainable way to process mailer fulfilment requests. A mailer request originates from the application data in Supabase, is sent for asynchronous processing in AWS, and is eventually submitted to Lob for physical mail fulfilment.

This design focuses on three areas:

1. Moving mailer fulfilment events from Supabase to AWS Lambda.
2. Collecting and storing delivery status updates from Lob.
3. Handling reliability, security, and failure scenarios.

## Assumptions

- Supabase is the source of the mailer fulfilment request.
- AWS Lambda performs the fulfilment processing.
- Lob is the external provider responsible for producing and delivering the physical mail.
- Processing should be asynchronous so that the application does not need to wait for mail fulfilment to complete.

## 1. Supabase to Lambda

When a new mailer fulfilment request is created in Supabase, a database webhook can send the event to an AWS API endpoint.

The API endpoint receives the request and places the event onto an Amazon SQS queue. The Lambda function consumes messages from the queue and processes the fulfilment request.

Proposed flow:

Supabase → Database Webhook → AWS API Endpoint → SQS → Lambda → Lob

Using SQS decouples the application from the fulfilment processing. If Lambda or Lob is temporarily unavailable, the request can remain in the queue and be retried instead of being immediately lost.

Each event should include a unique eventId and fulfilmentRequestId so the system can identify the request and avoid processing the same fulfilment request more than once.

## 2. Delivery Status Updates

After Lambda successfully submits the mail request to Lob, Lob returns an identifier for the mail piece or fulfilment request. This identifier should be stored with the fulfilment record in Supabase.

As the mail moves through its lifecycle, Lob can send webhook events when the delivery status changes.

Proposed flow:

Lob → Webhook → AWS API Endpoint → Lambda → Supabase

The Lambda function validates the webhook, identifies the corresponding fulfilment request, and updates its status in Supabase.

Example statuses could include:

- submitted
- in_production
- mailed
- in_transit
- delivered
- failed

This allows the application to show the latest fulfilment status without continuously polling Lob for updates.
## 3. Reliability and Failure Handling

The system should be designed so that mailer fulfilment requests are not lost if a temporary failure occurs.

Amazon SQS provides reliable asynchronous processing. If Lambda fails while processing a message, the message can be retried automatically.

After a configured number of failed attempts, the message should be moved to a Dead Letter Queue (DLQ) for investigation instead of being retried indefinitely.

The Lambda function should also use idempotency based on eventId or fulfilmentRequestId so that retries do not accidentally create duplicate mail orders.

CloudWatch logs and metrics can be used to monitor Lambda errors, failed requests, and processing activity.

Proposed failure flow:

SQS → Lambda → Retry → DLQ (if repeated failures)
## 4. Security

Security should be applied at each stage of the mailer fulfilment workflow.

AWS IAM roles should follow the principle of least privilege so that the Lambda function only has access to the resources required for fulfilment processing.

Sensitive values such as Lob API keys and Supabase credentials should not be stored directly in the source code. They should be stored securely using AWS Secrets Manager or AWS Systems Manager Parameter Store.

Incoming webhook requests should be authenticated and validated before they are processed.

Data should be encrypted in transit using HTTPS and AWS-managed encryption should be used for services such as SQS where appropriate.

CloudWatch logging should record processing information and errors without exposing sensitive customer or recipient information.
## 5. Scalability and Maintainability

The architecture uses managed AWS services so that the system can scale without requiring dedicated servers.

Amazon SQS can buffer a large number of fulfilment requests during periods of high traffic, while AWS Lambda can automatically scale to process messages as demand increases.

Separating the API, queue, processing logic, and external mail provider integration keeps the system modular and easier to maintain.

Infrastructure should be defined using AWS SAM so that resources can be version controlled, reviewed, and deployed consistently across environments.

The event schema should use versioned event types, such as mailer.fulfilment.requested.v1, so future changes can be introduced without unexpectedly breaking existing consumers.
## 6. Summary

The proposed centralized mailer fulfilment service uses an asynchronous, event-driven architecture to provide reliable and scalable processing.

Supabase creates the fulfilment request, AWS receives and queues the event, Lambda performs the processing, and Lob handles physical mail fulfilment. Delivery updates can flow back through webhooks and be stored in Supabase.

Using SQS retries, a Dead Letter Queue, idempotency, secure credential storage, least-privilege IAM permissions, and CloudWatch monitoring helps make the system reliable, secure, and maintainable.