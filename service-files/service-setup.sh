#!/bin/bash
# Service Setup Script for ASR Translation TTS API

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}ASR Translation TTS Service Setup${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""

# Check if running as root
if [ "$EUID" -eq 0 ]; then 
   echo -e "${RED}Error: Do not run this script as root or with sudo${NC}"
   echo "The script will prompt for sudo when needed"
   exit 1
fi

# Get the directory where the script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
SERVICE_FILE="$SCRIPT_DIR/asr-translation-tts.service"
SERVICE_NAME="asr-translation-tts.service"
SYSTEMD_DIR="/etc/systemd/system"

echo -e "${YELLOW}Step 1: Checking service file...${NC}"
if [ ! -f "$SERVICE_FILE" ]; then
    echo -e "${RED}Error: Service file not found at $SERVICE_FILE${NC}"
    exit 1
fi
echo -e "${GREEN}✓ Service file found${NC}"

# Check if .env file exists
ENV_FILE="$SCRIPT_DIR/.env"
if [ ! -f "$ENV_FILE" ]; then
    echo -e "${YELLOW}⚠ Warning: .env file not found at $ENV_FILE${NC}"
    echo -e "${YELLOW}  The service expects a .env file for environment variables.${NC}"
    echo -e "${YELLOW}  You may need to create one with your API keys and settings.${NC}"
    echo ""
    read -p "Continue anyway? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo -e "${RED}Setup cancelled.${NC}"
        exit 1
    fi
else
    echo -e "${GREEN}✓ .env file found${NC}"
fi
echo ""

echo -e "${YELLOW}Step 2: Copying service file to systemd directory...${NC}"
sudo cp "$SERVICE_FILE" "$SYSTEMD_DIR/$SERVICE_NAME"
echo -e "${GREEN}✓ Service file copied to $SYSTEMD_DIR/$SERVICE_NAME${NC}"
echo ""

echo -e "${YELLOW}Step 3: Reloading systemd daemon...${NC}"
sudo systemctl daemon-reload
echo -e "${GREEN}✓ Systemd daemon reloaded${NC}"
echo ""

echo -e "${YELLOW}Step 4: Enabling service to start on boot...${NC}"
sudo systemctl enable "$SERVICE_NAME"
echo -e "${GREEN}✓ Service enabled${NC}"
echo ""

echo -e "${YELLOW}Step 5: Starting service...${NC}"
sudo systemctl start "$SERVICE_NAME"
echo -e "${GREEN}✓ Service started${NC}"
echo ""

# Wait a moment for the service to start
sleep 2

echo -e "${YELLOW}Checking service status...${NC}"
if sudo systemctl is-active --quiet "$SERVICE_NAME"; then
    echo -e "${GREEN}✓ Service is running!${NC}"
else
    echo -e "${RED}✗ Service failed to start${NC}"
    echo ""
    echo -e "${YELLOW}Service logs:${NC}"
    sudo journalctl -u "$SERVICE_NAME" -n 20 --no-pager
    exit 1
fi

echo ""
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}Service Setup Complete!${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""
echo "Service Management Commands:"
echo "  Status:  sudo systemctl status $SERVICE_NAME"
echo "  Start:   sudo systemctl start $SERVICE_NAME"
echo "  Stop:    sudo systemctl stop $SERVICE_NAME"
echo "  Restart: sudo systemctl restart $SERVICE_NAME"
echo "  Logs:    sudo journalctl -u $SERVICE_NAME -f"
echo ""
echo "API should be available at: http://localhost:8000"
echo "Health check: curl http://localhost:8000/health"

