# MatriAI Docker Quick Start Script
# Run this script to start your application with Docker

Write-Host "============================================" -ForegroundColor Cyan
Write-Host "   MatriAI Docker Setup" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""

# Check if Docker is running
Write-Host "[1/5] Checking Docker..." -ForegroundColor Yellow
try {
    docker info | Out-Null
    Write-Host "✓ Docker is running" -ForegroundColor Green
} catch {
    Write-Host "✗ Docker is not running. Please start Docker Desktop." -ForegroundColor Red
    Write-Host "After starting Docker, run this script again." -ForegroundColor Yellow
    exit 1
}

Write-Host ""

# Check current directory
Write-Host "[2/5] Verifying project directory..." -ForegroundColor Yellow
if (-Not (Test-Path "docker-compose.yml")) {
    Write-Host "✗ docker-compose.yml not found!" -ForegroundColor Red
    Write-Host "Please navigate to C:\Users\nithi\Downloads\aimat first" -ForegroundColor Yellow
    exit 1
}
Write-Host "✓ Project directory verified" -ForegroundColor Green
Write-Host ""

# Stop any running instances
Write-Host "[3/5] Stopping existing containers..." -ForegroundColor Yellow
docker-compose down 2>$null
Write-Host "✓ Cleaned up previous containers" -ForegroundColor Green
Write-Host ""

# Build and start services
Write-Host "[4/5] Building and starting services..." -ForegroundColor Yellow
Write-Host "This may take 5-10 minutes on first run..." -ForegroundColor Cyan
docker-compose up --build -d

if ($LASTEXITCODE -eq 0) {
    Write-Host "✓ All services started successfully" -ForegroundColor Green
} else {
    Write-Host "✗ Failed to start services" -ForegroundColor Red
    Write-Host "Check logs with: docker-compose logs" -ForegroundColor Yellow
    exit 1
}
Write-Host ""

# Wait for services to be ready
Write-Host "[5/5] Waiting for services to be ready..." -ForegroundColor Yellow
Start-Sleep -Seconds 10

# Check service health
Write-Host ""
Write-Host "Checking service status..." -ForegroundColor Cyan
docker-compose ps

Write-Host ""
Write-Host "============================================" -ForegroundColor Green
Write-Host "   🎉 Setup Complete!" -ForegroundColor Green
Write-Host "============================================" -ForegroundColor Green
Write-Host ""
Write-Host "Your application is now running at:" -ForegroundColor White
Write-Host "  • Frontend:  http://localhost:3000" -ForegroundColor Cyan
Write-Host "  • Backend:   http://localhost:8000" -ForegroundColor Cyan
Write-Host "  • API Docs:  http://localhost:8000/docs" -ForegroundColor Cyan
Write-Host ""
Write-Host "Useful commands:" -ForegroundColor Yellow
Write-Host "  • View logs:     docker-compose logs -f" -ForegroundColor White
Write-Host "  • Stop all:      docker-compose down" -ForegroundColor White
Write-Host "  • Restart:       docker-compose restart" -ForegroundColor White
Write-Host "  • Check status:  docker-compose ps" -ForegroundColor White
Write-Host ""

# Open browser
$response = Read-Host "Would you like to open the frontend in your browser? (Y/N)"
if ($response -eq "Y" -or $response -eq "y") {
    Start-Process "http://localhost:3000"
}

Write-Host ""
Write-Host "Happy matching! 💝" -ForegroundColor Magenta
