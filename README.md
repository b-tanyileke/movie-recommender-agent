# Movie Recommender Agent

## Local development

This repo already supports local live edits through Docker Compose:

```bash
docker compose up --build
```

Because `src/` is bind-mounted into the container in `docker-compose.yml`, changes you make under `src/` show up without rebuilding the image.

## GitHub-backed deployment

The standard pattern is:

1. Push code to GitHub.
2. GitHub Actions builds a Docker image.
3. GitHub Container Registry stores the image.
4. Your server pulls the new image and restarts the containers.

The workflow in `.github/workflows/docker-image.yml` builds and pushes the image to GHCR on every push to `main`.

### What you need to set up on GitHub

1. Create a GitHub repository for this project.
2. Push this code to the `main` branch.
3. Make sure the repository can publish packages.

### First push commands

From this folder, run:

```bash
git init
git branch -M main
git remote add origin https://github.com/<your-username>/movie-recommender-agent.git
git add .
git commit -m "Initial commit"
git push -u origin main
```

If the repo already exists locally, skip `git init` and just add the remote, commit, and push.

### Automatic deploy setup

The repo includes `.github/workflows/deploy.yml`, which SSHes into your server after a successful image build and runs:

```bash
docker compose -f docker-compose.prod.yml pull
docker compose -f docker-compose.prod.yml up -d
```

You need to add these GitHub secrets for it to work:

1. `DEPLOY_HOST`
2. `DEPLOY_USER`
3. `DEPLOY_SSH_KEY`
4. `DEPLOY_PORT` if your SSH port is not 22
5. `DEPLOY_PATH` pointing to the directory on the server that contains `docker-compose.prod.yml`

### Production deployment commands

Set `GHCR_IMAGE` to the image published by GitHub Actions, for example:

```bash
$env:GHCR_IMAGE='ghcr.io/your-github-username/movie-recommender-agent:latest'
```

Then start the production stack with:

```bash
docker compose -f docker-compose.prod.yml pull
docker compose -f docker-compose.prod.yml up -d
```

After each new commit to `main`, run the same pull and restart commands on the server, or automate that step with a deploy hook, self-hosted runner, or watchtower-style updater.

### Important difference from local development

The production setup does not auto-sync your working directory into the container. That is intentional. It keeps the deployed container tied to a specific built image, which is the normal production pattern.