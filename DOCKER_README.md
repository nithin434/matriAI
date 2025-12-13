# 🚀 Quick Start with Docker

## One-Command Setup

```powershell
.\start-docker.ps1
```

This script will:
1. Check if Docker is running
2. Build all containers
3. Start MongoDB, Backend, and Frontend
4. Open the app in your browser

## Manual Setup

```powershell
# Start everything
docker-compose up --build -d

# View logs
docker-compose logs -f

# Stop everything
docker-compose down
```

## Access Points

- **Dashboard**: http://localhost:3000
- **API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs

## Need Help?

Read the complete guide: [DOCKER_GUIDE.md](DOCKER_GUIDE.md)
