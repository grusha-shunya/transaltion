#!/bin/bash
# Quick Service Management Commands

SERVICE_NAME="asr-translation-tts"

case "$1" in
    start)
        echo "Starting $SERVICE_NAME service..."
        sudo systemctl start $SERVICE_NAME
        sudo systemctl status $SERVICE_NAME --no-pager
        ;;
    stop)
        echo "Stopping $SERVICE_NAME service..."
        sudo systemctl stop $SERVICE_NAME
        sudo systemctl status $SERVICE_NAME --no-pager
        ;;
    restart)
        echo "Restarting $SERVICE_NAME service..."
        sudo systemctl restart $SERVICE_NAME
        sleep 2
        sudo systemctl status $SERVICE_NAME --no-pager
        ;;
    status)
        sudo systemctl status $SERVICE_NAME --no-pager
        ;;
    logs)
        echo "Showing logs (press Ctrl+C to exit)..."
        sudo journalctl -u $SERVICE_NAME -f
        ;;
    logs-recent)
        sudo journalctl -u $SERVICE_NAME -n 50 --no-pager
        ;;
    enable)
        echo "Enabling $SERVICE_NAME to start on boot..."
        sudo systemctl enable $SERVICE_NAME
        ;;
    disable)
        echo "Disabling $SERVICE_NAME from starting on boot..."
        sudo systemctl disable $SERVICE_NAME
        ;;
    health)
        echo "Checking API health..."
        curl -s http://localhost:8000/health | python3 -m json.tool || curl http://localhost:8000/health
        ;;
    *)
        echo "ASR Translation TTS Service Management"
        echo ""
        echo "Usage: $0 {start|stop|restart|status|logs|logs-recent|enable|disable|health}"
        echo ""
        echo "Commands:"
        echo "  start        - Start the service"
        echo "  stop         - Stop the service"
        echo "  restart      - Restart the service"
        echo "  status       - Show service status"
        echo "  logs         - Show real-time logs (Ctrl+C to exit)"
        echo "  logs-recent  - Show last 50 log entries"
        echo "  enable       - Enable service to start on boot"
        echo "  disable      - Disable service from starting on boot"
        echo "  health       - Check API health endpoint"
        echo ""
        exit 1
        ;;
esac

