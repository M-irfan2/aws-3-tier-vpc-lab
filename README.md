# AWS 3-Tier VPC Lab

A hands-on 3-tier application deployed on AWS using a public web tier, a private application tier, and an isolated PostgreSQL database tier.

## Architecture

```text
Internet
   |
   | HTTP :80
   v
Web tier: EC2 + Nginx (public subnet)
   |
   | HTTP :8080
   v
App tier: EC2 + Python (private subnet)
   |
   | PostgreSQL :5432
   v
Database tier: Amazon RDS for PostgreSQL (private DB subnets)
```

Traffic is intended to flow only through the chain **Internet → Web → App → Database**. The database is not publicly accessible. The database security group allows PostgreSQL traffic from the application security group, not from the internet or the web tier.

## AWS resources

- VPC: `lab3tier-vpc` (`10.0.0.0/16`)
- Public web subnets: `10.0.1.0/24`, `10.0.2.0/24`
- Private application subnets: `10.0.11.0/24`, `10.0.12.0/24`
- Private database subnets: `10.0.21.0/24`, `10.0.22.0/24`
- Internet Gateway for the public web tier
- NAT Gateway for outbound internet access from the application tier
- Separate route tables and chained security groups for web, app, and database tiers
- Amazon RDS for PostgreSQL in the private database subnet group
- Amazon Linux 2023 EC2 instances for the web and application tiers

## Application

`app.py` runs a small HTTP server on port `8080`:

- `GET /health` returns `app tier is up`.
- `GET /` connects to PostgreSQL, creates the `visits` table if needed, records a visit, and returns the total view count.

## Run the application on the app EC2 instance

Install the dependencies:

```bash
sudo dnf install -y python3-pip
pip3 install --user -r requirements.txt
```

Set the database environment variables in the app server's shell. Use the actual RDS endpoint and enter the password locally; do not commit a real `.env` file or password:

```bash
export DB_HOST=<RDS_ENDPOINT>
export DB_USER=postgres
read -s -p "DB password: " DB_PASS; export DB_PASS; echo
```

Start and test the app:

```bash
nohup python3 app.py > app.log 2>&1 &
curl http://localhost:8080/health
curl http://localhost:8080/
```

## Nginx reverse proxy on the web EC2 instance

Install Nginx and configure it to proxy to the application instance's private IP. In `nginx.conf.template`, replace `APP_PRIVATE_IP` with the private IP of the app EC2 instance, then install the configuration as `/etc/nginx/nginx.conf`.

Validate and start Nginx:

```bash
sudo nginx -t
sudo systemctl enable --now nginx
curl http://localhost/
```

## Security design

- `lab3-web-sg`: allows HTTP (80) from the internet and SSH (22) from the administrator's IP.
- `lab3-app-sg`: allows application traffic (8080) and SSH (22) from `lab3-web-sg`.
- `lab3-db-sg`: allows PostgreSQL (5432) only from `lab3-app-sg`.
- RDS public accessibility is disabled.
- The database subnet route table has only the VPC local route; it has no internet route.

## Validation performed

- The app health endpoint returned `app tier is up`.
- The app connected to RDS and displayed a page counter stored in PostgreSQL.
- Nginx on the web EC2 instance successfully proxied requests to the app tier.
- The RDS hostname resolved to a private `10.0.x.x` address from the laptop.
- A laptop TCP connection test to RDS port `5432` returned `False` (expected).
- A web-tier TCP connection test to RDS port `5432` returned `BLOCKED` (expected).
- A web-tier request to the app health endpoint succeeded.

## Notes

This repository contains application and configuration examples, not AWS credentials or a private SSH key. Create and manage secrets locally or through AWS Secrets Manager. The AWS resources can incur charges; remove lab resources when they are no longer needed.
