# Centralized Mailer Fulfilment Service - Design

## Overview

The goal of this design is to provide a secure, reliable, and maintainable way to process mailer fulfilment requests. A mailer request originates from the application data in Supabase, is sent for asynchronous processing in AWS, and is eventually submitted to Lob for physical mail fulfilment.

This design focuses on three areas:

1. Reliably moving mailer fulfilment events from Supabase to AWS.
2. Collecting and storing delivery status updates from Lob.
3. Handling reliability, security, and failure scenarios.

## Assumptions

- Supabase is the source of the mailer fulfilment request.
- AWS Lambda performs the fulfilment processing.
- Lob is the external provider responsible for producing and delivering the physical mail.
- Processing should be asynchronous so that the application does not need to wait for mail fulfilment to complete.

## 1. Supabase to Lambda

When a new mailer fulfilment request is created in Supabase, the request and an event record should be stored using a transactional outbox pattern.

Instead of relying only on a database webhook to deliver the event directly to AWS, an event is first stored in an outbox table. A worker can then read pending events from the outbox and send them to the AWS API endpoint.

Proposed flow:

Supabase → Outbox Table → Worker/Retry → AWS API Endpoint → SQS → Lambda → Lob

This improves reliability between Supabase and AWS. If AWS is temporarily unavailable or a network failure occurs, the event remains stored in the outbox instead of being lost.

The worker can retry sending the event until AWS successfully acknowledges it. Once AWS accepts the event, the outbox record can be marked as delivered.

The AWS API endpoint places the received event onto Amazon SQS. SQS provides durable asynchronous processing and allows Lambda to process the fulfilment request independently.

Because at-least-once delivery can result in duplicate events, the Lambda function should be idempotent. Each event should include a unique eventId and fulfilmentRequestId so the system can determine whether a request has already been processed before creating another Lob mail order.

This combination of an outbox with retries, SQS, and idempotent processing provides reliable at-least-once event delivery while safely handling possible duplicates.

## 2. Delivery Status Updates

After Lambda successfully submits the mail request to Lob, Lob returns an identifier for the mail piece or fulfilment request. This identifier should be stored with the fulfilment record in Supabase.

As the mail moves through its lifecycle, Lob can send webhook events when the delivery status changes.

Proposed flow:

Lob → Webhook → AWS API Endpoint → Signature Verification → Lambda → Supabase

Before processing a Lob webhook event, the system should verify that the request actually originated from Lob.

The Lambda function then identifies the corresponding fulfilment request and updates its status in Supabase.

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

The transactional outbox protects the Supabase-to-AWS portion of the workflow. If delivery to AWS fails, the event remains in the outbox and can be retried until AWS acknowledges it.

Once the event reaches AWS, Amazon SQS provides reliable asynchronous processing. If Lambda fails while processing a message, the message can be retried automatically.

After a configured number of failed attempts, the message should be moved to a Dead Letter Queue (DLQ) for investigation instead of being retried indefinitely.

The Lambda function should use idempotency based on eventId or fulfilmentRequestId so retries or duplicate SQS deliveries do not accidentally create duplicate physical mail orders.

CloudWatch logs and metrics can be used to monitor Lambda errors, failed requests, retry activity, and processing activity.

Proposed failure flow:

Supabase Outbox → Retry → AWS → SQS → Lambda → Retry → DLQ

## 4. Security

Security should be applied at each stage of the mailer fulfilment workflow.

AWS IAM roles should follow the principle of least privilege so that the Lambda function only has access to the resources required for fulfilment processing.

Sensitive values such as Lob API keys, webhook secrets, and Supabase credentials should not be stored directly in the source code. They should be stored securely using AWS Secrets Manager or AWS Systems Manager Parameter Store.

### Lob Webhook Security

The Lob webhook endpoint needs to be reachable by Lob, but incoming requests should not automatically be trusted.

The endpoint should use HTTPS and verify Lob's webhook signature before processing an event.

Proposed flow:

Lob → HTTPS → AWS API Endpoint → Verify Signature → Lambda → Supabase

If the signature is valid, the event can continue to processing. If the signature is missing or invalid, the request should be rejected and should not update fulfilment data.

The webhook signing secret should be stored securely in AWS Secrets Manager or Systems Manager Parameter Store rather than in the application source code.

If Lob provides stable webhook source IP ranges, API Gateway or AWS WAF could also be configured to restrict requests to those addresses as an additional security layer. Signature verification should remain the primary method for validating that webhook requests originated from Lob.

Data should be encrypted in transit using HTTPS, and AWS-managed encryption should be used for services such as SQS where appropriate.

CloudWatch logging should record processing information and errors without exposing sensitive customer or recipient information.

## 5. Scalability and Maintainability

The architecture uses managed AWS services so that the system can scale without requiring dedicated servers.

Amazon SQS can buffer a large number of fulfilment requests during periods of high traffic, while AWS Lambda can automatically scale to process messages as demand increases.

Separating the API, queue, processing logic, and external mail provider integration keeps the system modular and easier to maintain.

Infrastructure should be defined using AWS SAM so that resources can be version controlled, reviewed, and deployed consistently across environments.

The event schema should use versioned event types, such as mailer.fulfilment.requested.v1, so future changes can be introduced without unexpectedly breaking existing consumers.

## 6. Summary

The proposed centralized mailer fulfilment service uses an asynchronous, event-driven architecture to provide reliable and scalable processing.

Supabase stores fulfilment events using a transactional outbox pattern. A worker retries delivery until AWS acknowledges the event. AWS places the event onto SQS, Lambda performs the processing, and Lob handles physical mail fulfilment.

Delivery updates from Lob are sent through a webhook endpoint where Lob's webhook signature is verified before the event is processed and the status is updated in Supabase.

Using the transactional outbox pattern, retries, SQS, a Dead Letter Queue, idempotency, webhook signature verification, secure credential storage, least-privilege IAM permissions, and CloudWatch monitoring helps make the system reliable, secure, and maintainable.