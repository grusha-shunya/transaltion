# 🚀 Service Deployment Guide

This guide explains how to deploy the ASR Translation TTS API as a systemd service on Linux.

## 📋 Prerequisites

- Ubuntu/Debian Linux system
- Conda environment `translation-poc` set up
- Application dependencies installed
- Sudo/root access

## 🔧 Service Files

### `asr-translation-tts.service`
The systemd service configuration file that defines:
- Service description and dependencies
- User/group to run as
- Working directory and environment variables
- Python executable path from conda environment
- Restart policy
- Logging configuration

### `service-setup.sh`
Automated script to install and start the service.

## 🚀 Quick Setup

### 1. Make the setup script executable:
```bash
cd /home/ubuntu/ASR-Translation-TTS
chmod +x service-setup.sh
```

### 2. Run the setup script:
```bash
./service-setup.sh
```

The script will:
- ✓ Verify the service file exists
- ✓ Copy service file to `/etc/systemd/system/`
- ✓ Reload systemd daemon
- ✓ Enable service to start on boot
- ✓ Start the service
- ✓ Check service status

## 📊 Service Management

### Check Status
```bash
sudo systemctl status asr-translation-tts
```

### Start Service
```bash
sudo systemctl start asr-translation-tts
```

### Stop Service
```bash
sudo systemctl stop asr-translation-tts
```

### Restart Service
```bash
sudo systemctl restart asr-translation-tts
```

### View Logs (Real-time)
```bash
sudo journalctl -u asr-translation-tts -f
```

### View Logs (Last 100 lines)
```bash
sudo journalctl -u asr-translation-tts -n 100
```

### View Logs (Since today)
```bash
sudo journalctl -u asr-translation-tts --since today
```

### Enable Service (Start on Boot)
```bash
sudo systemctl enable asr-translation-tts
```

### Disable Service (Don't Start on Boot)
```bash
sudo systemctl disable asr-translation-tts
```

## 🔍 Verification

### 1. Check if service is running:
```bash
sudo systemctl is-active asr-translation-tts
```

Expected output: `active`

### 2. Test the health endpoint:
```bash
curl http://localhost:8000/health
```

Expected response:
```json
{
  "status": "healthy",
  "services": {
    "asr": "ready",
    "translation": "ready",
    "tts": "ready"
  }
}
```

### 3. Test with a sample request:
```bash
curl -X POST http://localhost:8000/api/v1/translate-audio \
  -F "audio=@0024_001_telephone_11.wav" \
  -F "source_lang=ja" \
  -F "target_lang=en" \
  -F "speaker_gender=female"
```

## 🛠️ Manual Installation

If you prefer to install manually instead of using the script:

### 1. Copy service file:
```bash
sudo cp asr-translation-tts.service /etc/systemd/system/
```

### 2. Reload systemd:
```bash
sudo systemctl daemon-reload
```

### 3. Enable and start:
```bash
sudo systemctl enable asr-translation-tts
sudo systemctl start asr-translation-tts
```

### 4. Check status:
```bash
sudo systemctl status asr-translation-tts
```

## 🔧 Configuration

### Environment Variables

Edit the service file to add/modify environment variables:

```bash
sudo nano /etc/systemd/system/asr-translation-tts.service
```

Common environment variables:
```ini
Environment="CUDA_VISIBLE_DEVICES=0"  # GPU selection
Environment="OMP_NUM_THREADS=4"       # OpenMP threads
Environment="CARTESIA_API_KEY=your_key"  # API key (recommended)
```

After editing, reload and restart:
```bash
sudo systemctl daemon-reload
sudo systemctl restart asr-translation-tts
```

### Application Configuration

Edit `config.yaml` to change application settings:
```bash
nano /home/ubuntu/ASR-Translation-TTS/config.yaml
```

After changing config, restart the service:
```bash
sudo systemctl restart asr-translation-tts
```

## 🐛 Troubleshooting

### Service fails to start

**Check logs:**
```bash
sudo journalctl -u asr-translation-tts -n 50
```

**Common issues:**

1. **Port already in use:**
   ```bash
   # Check what's using port 8000
   sudo lsof -i :8000
   # Kill the process or change port in config.yaml
   ```

2. **Conda environment not found:**
   ```bash
   # Verify environment exists
   conda env list
   # Update path in service file if needed
   ```

3. **Permission issues:**
   ```bash
   # Check file ownership
   ls -la /home/ubuntu/ASR-Translation-TTS
   # Fix if needed
   sudo chown -R ubuntu:ubuntu /home/ubuntu/ASR-Translation-TTS
   ```

4. **Missing dependencies:**
   ```bash
   # Activate environment and check
   conda activate translation-poc
   pip install -r requirements.txt
   ```

5. **CUDA/GPU issues:**
   ```bash
   # Check GPU availability
   nvidia-smi
   # Check CUDA version
   nvcc --version
   ```

### Service crashes or restarts frequently

Check the logs for errors:
```bash
sudo journalctl -u asr-translation-tts -f
```

Common causes:
- Out of memory (increase system memory or reduce model size)
- GPU memory issues (reduce batch size)
- Model files missing or corrupted

### Service is active but not responding

1. **Check if process is listening:**
   ```bash
   sudo ss -tlnp | grep 8000
   ```

2. **Check firewall:**
   ```bash
   sudo ufw status
   # Allow port if needed
   sudo ufw allow 8000
   ```

3. **Test locally:**
   ```bash
   curl http://localhost:8000/health
   ```

## 📊 Monitoring

### Resource Usage

**CPU and Memory:**
```bash
# Real-time monitoring
top -p $(systemctl show -p MainPID --value asr-translation-tts)

# Or use htop
htop -p $(systemctl show -p MainPID --value asr-translation-tts)
```

**GPU Usage (if using CUDA):**
```bash
watch -n 1 nvidia-smi
```

### Disk Space
```bash
df -h /home/ubuntu/ASR-Translation-TTS
```

### Log Size
```bash
# Check journal size
journalctl --disk-usage

# Clean old logs (older than 7 days)
sudo journalctl --vacuum-time=7d
```

## 🔒 Security Considerations

### 1. API Key Protection
Don't hardcode API keys in config.yaml. Use environment variables:

Edit service file:
```bash
sudo nano /etc/systemd/system/asr-translation-tts.service
```

Add:
```ini
Environment="CARTESIA_API_KEY=your_actual_api_key"
```

Update `config.yaml` to use environment variable:
```yaml
tts:
  api_key: ${CARTESIA_API_KEY}
```

### 2. Network Access
If exposing to network, use nginx as reverse proxy:
```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

### 3. Rate Limiting
Consider implementing rate limiting in nginx or at application level.

## 🔄 Updating the Service

### 1. Pull latest code:
```bash
cd /home/ubuntu/ASR-Translation-TTS
git pull
```

### 2. Update dependencies:
```bash
conda activate translation-poc
pip install -r requirements.txt
```

### 3. Restart service:
```bash
sudo systemctl restart asr-translation-tts
```

### 4. Verify:
```bash
sudo systemctl status asr-translation-tts
curl http://localhost:8000/health
```

## 📝 Service File Details

### Key Configuration Sections

**[Unit]** - Service metadata
- `Description`: Human-readable description
- `After`: Start after network is available
- `Documentation`: Link to documentation

**[Service]** - Service behavior
- `Type=simple`: Main process stays in foreground
- `User/Group`: Run as non-root user
- `WorkingDirectory`: Application directory
- `Environment`: Environment variables for conda/CUDA
- `ExecStart`: Command to start the application
- `Restart=always`: Auto-restart on failure
- `RestartSec=10`: Wait 10s before restart

**[Install]** - Installation behavior
- `WantedBy=multi-user.target`: Start on boot

## 🎯 Production Checklist

- [ ] Service installed and enabled
- [ ] Health endpoint responding
- [ ] Logs are clean (no errors)
- [ ] GPU/CUDA working (if applicable)
- [ ] API key configured securely
- [ ] Firewall configured
- [ ] Reverse proxy configured (if needed)
- [ ] Monitoring set up
- [ ] Backup strategy for models
- [ ] Log rotation configured
- [ ] Resource limits set (if needed)

## 📚 Additional Resources

- [systemd documentation](https://www.freedesktop.org/software/systemd/man/)
- [journalctl documentation](https://www.freedesktop.org/software/systemd/man/journalctl.html)
- [Main README](README.md) - Application documentation
- [API Design](docs/API_DESIGN_PLAN.md) - API details

## 🆘 Getting Help

If you encounter issues:

1. Check logs: `sudo journalctl -u asr-translation-tts -n 100`
2. Verify environment: `conda env list`
3. Test manually: Activate conda env and run `python main.py`
4. Check system resources: `free -h`, `df -h`, `nvidia-smi`

---

**Status Indicators:**
- 🟢 `active (running)` - Service is working correctly
- 🟡 `activating` - Service is starting up
- 🔴 `failed` - Service has failed (check logs)
- ⚪ `inactive (dead)` - Service is stopped

