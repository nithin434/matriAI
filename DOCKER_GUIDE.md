# MatriAI Docker Setup Guide

## 📦 What is Docker?

Docker packages your application with all its dependencies into **containers** - lightweight, isolated environments that run consistently anywhere. Think of it like shipping containers: they work the same whether on a ship, train, or truck.

## 🏗️ Architecture Overview

Your MatriAI application has 3 components:

```
┌─────────────────────────────────────────────────┐
│              Docker Environment                  │
│                                                  │
│  ┌──────────────┐  ┌──────────────┐            │
│  │   Frontend   │  │   Backend    │            │
│  │  (Next.js)   │→ │   (FastAPI)  │            │
│  │  Port 3000   │  │  Port 8000   │            │
│  └──────────────┘  └──────────────┘            │
│         ↓                  ↓                     │
│  ┌─────────────────────────────────┐            │
│  │        MongoDB Database          │            │
│  │          Port 27017              │            │
│  └─────────────────────────────────┘            │
│                                                  │
└─────────────────────────────────────────────────┘
```

### Components Explained:

1. **MongoDB Container** 
   - Database storing user profiles
   - Persistent storage using Docker volumes
   - Port 27017 exposed for connections

2. **Backend Container (FastAPI)**
   - Python API with AI matching logic
   - Connects to MongoDB and ChromaDB
   - Exposes port 8000 for API requests

3. **Frontend Container (Next.js)**
   - React-based UI dashboard
   - Communicates with backend API
   - Exposes port 3000 for web access

## 📋 Prerequisites

1. **Docker Desktop** installed and running
2. At least **4GB RAM** available
3. **10GB disk space** free

## 🚀 Step-by-Step Setup

### Step 1: Verify Docker is Running

```powershell
# Check Docker version
docker --version

# Check Docker Compose version
docker-compose --version

# Verify Docker is running
docker ps
```

**What happens:** 
- Commands show installed versions
- `docker ps` shows running containers (empty if none running)

### Step 2: Navigate to Project Directory

```powershell
cd C:\Users\nithi\Downloads\aimat
```

### Step 3: Build and Start All Services

```powershell
# Build images and start containers
docker-compose up --build -d
```

**What happens:**
1. **Building Phase** (5-10 minutes first time):
   - Downloads base images (Python, Node, MongoDB)
   - Installs Python packages (FastAPI, ChromaDB, etc.)
   - Installs Node packages (React, Next.js, etc.)
   - Creates optimized production builds

2. **Starting Phase** (30-60 seconds):
   - Creates Docker network for communication
   - Starts MongoDB container
   - Waits for MongoDB health check
   - Starts Backend container
   - Starts Frontend container

3. **Final State**:
   - All 3 containers running
   - Services accessible on localhost

**Flags explained:**
- `--build`: Rebuild images even if they exist
- `-d`: Detached mode (runs in background)

### Step 4: Monitor Container Status

```powershell
# View running containers
docker-compose ps

# View real-time logs from all services
docker-compose logs -f

# View logs from specific service
docker-compose logs -f backend
docker-compose logs -f frontend
docker-compose logs -f mongodb
```

**What you'll see:**
- Container names, status, and ports
- Application startup logs
- API request logs
- Error messages (if any)

Press `Ctrl+C` to stop viewing logs (containers keep running)

### Step 5: Access the Application

Open your browser:
- **Frontend Dashboard**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs

**What happens:**
1. Browser connects to frontend container
2. Frontend fetches data from backend API
3. Backend queries MongoDB and ChromaDB
4. Results displayed in UI

### Step 6: Verify Services are Healthy

```powershell
# Check backend health
Invoke-WebRequest http://localhost:8000/health

# Check if all containers are healthy
docker-compose ps
```

**Expected output:**
- Backend returns: `{"status": "ok", "users": <count>}`
- All containers show "healthy" status

## 🔧 Common Operations

### View Container Logs
```powershell
# All services
docker-compose logs

# Last 50 lines
docker-compose logs --tail=50

# Follow logs (live updates)
docker-compose logs -f backend
```

### Restart Services
```powershell
# Restart all services
docker-compose restart

# Restart specific service
docker-compose restart backend
```

### Stop Services
```powershell
# Stop all containers (data persists)
docker-compose stop

# Stop and remove containers (data persists)
docker-compose down

# Stop, remove containers AND volumes (deletes data)
docker-compose down -v
```

### Access Container Shell
```powershell
# Access backend container
docker exec -it matriai-backend bash

# Access MongoDB shell
docker exec -it matriai-mongodb mongosh

# Access frontend container
docker exec -it matriai-frontend sh
```

**Use cases:**
- Debug issues inside container
- Run manual commands
- Check file contents
- Query database directly

### View Resource Usage
```powershell
# Show CPU, memory, network usage
docker stats
```

### Rebuild After Code Changes
```powershell
# Rebuild and restart
docker-compose up --build -d

# Rebuild specific service
docker-compose up --build -d backend
```

## 📊 Understanding Docker Volumes

Volumes persist data even when containers are deleted:

```
mongodb_data    → /data/db           (Database files)
mongodb_config  → /data/configdb     (MongoDB config)
./chroma_db     → /app/chroma_db     (Vector embeddings)
```

**What this means:**
- User profiles survive container restarts
- ChromaDB embeddings are preserved
- You can safely update code without losing data

## 🐛 Troubleshooting

### Container Won't Start
```powershell
# Check container logs
docker-compose logs <service-name>

# Check container status
docker-compose ps

# Restart with fresh build
docker-compose down
docker-compose up --build
```

### Port Already in Use
```powershell
# Find process using port 8000
netstat -ano | findstr :8000

# Kill process (replace PID)
taskkill /PID <PID> /F

# Or change port in docker-compose.yml
ports:
  - "8001:8000"  # Use 8001 instead
```

### Out of Memory
```powershell
# Stop unused containers
docker container prune

# Remove unused images
docker image prune -a

# Clear build cache
docker builder prune
```

### Database Connection Failed
```powershell
# Check MongoDB is running
docker-compose ps mongodb

# Check MongoDB logs
docker-compose logs mongodb

# Restart MongoDB
docker-compose restart mongodb
```

### Frontend Can't Reach Backend
```powershell
# Check network
docker network ls

# Inspect network
docker network inspect aimat_matriai-network

# Verify backend is accessible from frontend
docker exec matriai-frontend wget -O- http://backend:8000/health
```

## 🔄 Update Workflow

When you modify code:

```powershell
# 1. Stop containers
docker-compose down

# 2. Rebuild affected service
docker-compose up --build -d backend  # If backend changed
docker-compose up --build -d frontend # If frontend changed

# 3. View logs to confirm
docker-compose logs -f
```

## 📈 Performance Tips

1. **Allocate More Resources:**
   - Docker Desktop → Settings → Resources
   - Increase CPU: 4+ cores recommended
   - Increase Memory: 6GB+ recommended

2. **Use Build Cache:**
   - Don't use `--no-cache` unless necessary
   - Order Dockerfile commands efficiently

3. **Monitor Resources:**
   ```powershell
   docker stats
   ```

## 🎯 Quick Reference

| Command | Purpose |
|---------|---------|
| `docker-compose up -d` | Start all services |
| `docker-compose down` | Stop all services |
| `docker-compose logs -f` | View live logs |
| `docker-compose ps` | Check status |
| `docker-compose restart` | Restart services |
| `docker exec -it <container> bash` | Access container |
| `docker-compose up --build -d` | Rebuild and restart |

## 🎉 Success Indicators

Your setup is working when:
- ✅ All 3 containers show "healthy" in `docker-compose ps`
- ✅ http://localhost:3000 loads the dashboard
- ✅ http://localhost:8000/health returns OK
- ✅ You can search and see matches in UI
- ✅ Suggestions sidebar loads profiles

## 🆘 Getting Help

If issues persist:
1. Check logs: `docker-compose logs`
2. Verify Docker Desktop is running
3. Ensure ports 3000, 8000, 27017 are free
4. Try complete rebuild: `docker-compose down -v && docker-compose up --build`

---

**Next Steps:**
- Run `docker-compose up --build -d` to start everything
- Open http://localhost:3000 in your browser
- Try searching for matches!
