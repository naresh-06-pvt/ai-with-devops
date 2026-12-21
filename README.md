# Store Orders Dashboard - DevOps Project (Version 1)

A small Flask web app to manage grocery orders, used to practise a full DevOps flow:
**Git -> GitHub Actions -> Docker Hub -> AWS EC2**.
Version 2 will be deployed with **Jenkins** later.

> All data in the app is fake demo data.

## What the app does

- Shows orders in a table with summary cards (total, pending, delivered, revenue)
- Add a new order, move it to the next status, or delete it
- Data is saved in SQLite, so it stays after a restart
- `/health` for health checks and `/api/orders` for JSON
- Demo failure routes (`/break/disk`, `/break/memory`, `/break/crash`) to test alerts later

## Folder structure

```
Devops Project/
├── app/
│   ├── app.py              Flask code
│   ├── templates/          HTML page
│   ├── static/style.css    styles
│   ├── requirements.txt    Python libraries
│   └── Dockerfile          how to build the image
├── docker-compose.yml      how to run the container
├── .github/workflows/ci.yml  GitHub Actions pipeline
├── scripts/setup-server.sh   server setup
├── terraform/main.tf       creates the AWS server
└── .env.example
```

## 1. Run on your laptop

Needs Docker Engine and the Compose plugin (Ubuntu: `curl -fsSL https://get.docker.com | sudo sh`).

```bash
cp .env.example .env
docker compose up --build
```

Open http://localhost. Stop with `Ctrl+C`, then `docker compose down`.

## 2. Create the AWS server (Terraform)

1. Create a key pair in the AWS console (EC2 -> Key Pairs) and download the `.pem` file.
2. Run:

```bash
cd terraform
terraform init
terraform apply -var="key_name=YOUR_KEY_NAME" -var="my_ip=YOUR_IP/32"
```

3. Note the `server_ip` it prints.
4. SSH in and get the project:

```bash
ssh -i yourkey.pem ubuntu@SERVER_IP
bash <(curl -s https://raw.githubusercontent.com/YOUR-NAME/incident-helper/main/scripts/setup-server.sh) https://github.com/YOUR-NAME/incident-helper.git
```

5. When you are finished testing: `terraform destroy` (so it never costs money).

## 3. GitHub Actions pipeline

Add these in the repo: **Settings -> Secrets and variables -> Actions**

| Secret | Value |
|---|---|
| `DOCKERHUB_USER` | your Docker Hub username |
| `DOCKERHUB_TOKEN` | Docker Hub access token (not your password) |
| `SERVER_IP` | the `server_ip` from Terraform |
| `SERVER_SSH_KEY` | full text of the `.pem` file |

What happens on every push to `main`:

1. Build the Docker image
2. Trivy scans it (fails on a critical issue)
3. Push to Docker Hub (tag = commit ID, and `latest`)
4. SSH to the server, pull the new image and restart the container

On a pull request, only steps 1 and 2 run.

## 4. Tag version 1

```bash
git tag v1.0.0
git push origin v1.0.0
```

## Next steps (version 2)

1. Create a branch `feature/search-and-metrics`
2. Add search, a status filter and a `/metrics` route; change the header colour to blue (the version label comes from the deployed image tag)
3. Open a pull request, check the green tick, merge
4. Deploy with Jenkins (Jenkinsfile), then practise a rollback to `v1.0.0`

## Security notes

- No keys or passwords are in the code. Use GitHub Secrets and `.env` (ignored by Git).
- Set `ENABLE_BREAK=false` in `docker-compose.yml` for anything that is not a demo.
- Open SSH only to your own IP and run `terraform destroy` after each test.


