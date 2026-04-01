# AWS Deployment Guide

## Option A: ECS Fargate with autoscaling
1. Push the three images to Amazon ECR.
2. Create ECS services for `frontend`, `backend`, and optional `worker`/partner adapter.
3. Put the backend behind an Application Load Balancer.
4. Configure service autoscaling based on CPU or request count.
5. Replace the in-memory queue with **Amazon SQS** for horizontal scaling.
6. Store any cached job state in **DynamoDB** or **Redis/ElastiCache**.

## Option B: App Runner + SQS
- Deploy frontend as a static app or S3 + CloudFront
- Deploy backend on App Runner
- Use SQS for request processing and Lambda/ECS workers for consumers

## Production Enhancements
- Add Redis or DynamoDB for shared job status storage
- Add structured logging and CloudWatch dashboards
- Secure secrets with AWS Secrets Manager
- Use Route 53 + ACM for HTTPS domain routing
