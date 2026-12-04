# Campus Event Registration on AWS

CSC3074 Cloud Computing – Final Group Project

Students browse campus events, register for a place, cancel, and receive a QR ticket.
Admins create events with posters, set capacity, and export attendee lists.
The application runs on EC2 instances behind an Application Load Balancer across two
Availability Zones, scales with Auto Scaling, stores files in S3 and data in RDS MySQL.

## Team

| Member | Role |
|---|---|
| Jaime Wong | Cloud Architect & Security Lead – AWS infrastructure, networking, security, scaling, monitoring |
| Nuha Nizar | Application Developer & Data Lead – Flask app, database design, S3/SQS integration, testing |

## Tech stack

Python 3.12, Flask, MySQL 8, SQLAlchemy, boto3, Gunicorn, Nginx,
AWS (EC2, ALB, Auto Scaling, RDS, S3, SQS, CloudWatch, Parameter Store, CloudFormation)

## Repository structure

| Folder | Contents |
|---|---|
| app/ | Flask web application |
| worker/ | QR ticket worker (reads jobs from SQS) |
| tests/ | Automated tests (pytest) |
| loadtest/ | Load-test script (Locust) |
| infrastructure/ | CloudFormation templates |
| scripts/ | Build, deploy and teardown scripts |
| deploy/ | Files copied onto EC2 instances (systemd, Nginx, CloudWatch) |
| docs/ | Architecture diagrams and design decisions |
| evidence/ | Screenshots and logs for the report (no secrets) |

## Running locally

Instructions will be added as the app is built.

## Security

No passwords, keys or credentials are stored in this repository.
All secrets come from environment variables locally and from AWS Systems Manager
Parameter Store on AWS.
