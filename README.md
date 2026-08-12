# Mailer Fulfilment Trial Project

This project is a small AWS SAM application created as a trial project for a centralized mailer fulfilment service.

## What It Does

The application contains a single AWS Lambda function that:

- Receives a mocked mailer fulfilment domain event
- Validates required fields
- Validates the expected event type
- Validates recipientCount
- Logs successful processing
- Returns a simple success response

## Example Event

```json
{
  "eventId": "evt_123",
  "type": "mailer.fulfilment.requested.v1",
  "occurredAt": "2026-01-01T00:00:00.000Z",
  "data": {
    "fulfilmentRequestId": "ful_123",
    "campaignId": "campaign_123",
    "format": "postcard",
    "recipientCount": 200
  }
}
```

## Project Structure


```text
mailer-fulfilment-trial/
├── src/
│   ├── app.py
│   ├── mailer-event.json
│   ├── invalid-event.json
│   └── design.md
├── template.yaml
├── samconfig.toml
├── .gitignore
└── README.md
```

## Requirements

The following tools are required to build, test, and deploy the application:

- Python 3.13
- AWS CLI
- AWS SAM CLI
- Docker Desktop
- AWS account with appropriate permissions

## Build

Build the SAM application:

```powershell
sam build
```

Validate the SAM template:

```powershell
sam validate
```

## Local Testing

The Lambda function can be tested locally using AWS SAM and Docker.

Test with a valid event:

```powershell
sam local invoke MailerFulfilmentFunction --event src/mailer-event.json
```

Expected response:

```json
{
  "statusCode": 200,
  "message": "Event processed successfully",
  "eventId": "evt_123"
}
```

The project also includes `invalid-event.json` to verify that required-field validation works correctly.

Example:

```powershell
sam local invoke MailerFulfilmentFunction --event src/invalid-event.json
```

The Lambda rejects the invalid event when a required field such as `recipientCount` is missing.

## Deployment

The application is deployed to AWS using SAM:

```powershell
sam deploy --guided
```

The deployment creates the Lambda function and its required IAM role through AWS CloudFormation.

The deployed Lambda was also invoked directly using the AWS CLI and successfully processed the sample event.

## Design

A proposed architecture for a production centralized mailer fulfilment service is documented in:

`src/design.md`

The design discusses:

- Supabase to AWS event flow
- Amazon SQS for asynchronous processing
- AWS Lambda processing
- Lob integration
- Delivery status updates
- Retry and Dead Letter Queue handling
- Idempotency
- IAM and secrets management
- CloudWatch monitoring
- Scalability and maintainability

## Status

- SAM application created
- Lambda event parsing implemented
- Required-field validation implemented
- Valid and invalid events tested locally
- Application deployed successfully to AWS
- Deployed Lambda invoked successfully
- Centralized mailer fulfilment architecture documented