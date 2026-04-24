# Troubleshooting Guide

**Common issues and solutions for DML Nexus: High-Performance Workflow Orchestration Engine**

---

## 🔍 Quick Diagnostic

Run system doctor to check for common issues:

```bash
dml-nexus system doctor
```

---

## Installation Issues

### Issue: `command not found: dml-nexus`

**Symptoms:**
```bash
bash: dml-nexus: command not found
```

**Causes:**
- Package not installed
- Installation path not in PATH
- Virtual environment not activated

**Solutions:**

1. **Verify installation:**
   ```bash
   pip show dml-nexus
   ```

2. **Add to PATH:**
   ```bash
   # Windows (PowerShell)
   $env:Path += ";$env:LOCALAPPDATA\Programs\Python\Python311\Scripts"
   
   # Linux/macOS
   export PATH="$HOME/.local/bin:$PATH"
   echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
   source ~/.bashrc
   ```

3. **Reinstall:**
   ```bash
   pip uninstall dml-nexus
   pip install -e .
   ```

---

### Issue: Import errors on startup

**Symptoms:**
```python
ModuleNotFoundError: No module named 'rich'
```

**Solution:**
```bash
# Install all dependencies
pip install -e ".[dev,docs]"

# Or use uv (faster)
uv pip install -e ".[dev,docs]"
```

---

### Issue: Permission Denied

**Symptoms:**
```
PermissionError: [Errno 13] Permission denied
```

**Solution:**
```bash
# Option 1: Use --user flag
pip install --user dml-nexus

# Option 2: Use virtual environment
python -m venv venv
source venv/bin/activate  # Linux/macOS
venv\Scripts\activate     # Windows
pip install dml-nexus
```

---

## Configuration Issues

### Issue: Configuration not loading

**Symptoms:**
- Settings not applied
- Default values used

**Solutions:**

1. **Check config file location:**
   ```bash
   dml-nexus config list
   ```

2. **Verify config file syntax:**
   ```bash
   python -m json.tool ~/.dml-nexus/config.json
   ```

3. **Reset to defaults:**
   ```bash
   dml-nexus config reset
   ```

---

### Issue: Environment variables not working

**Symptoms:**
- Env vars ignored
- Config values not overridden

**Solution:**

Ensure correct prefix:
```bash
# Correct
export DML_NEXUS_AI_GEMINI_API_KEY=xxx

# Wrong (won't work)
export AI_GEMINI_API_KEY=xxx
```

---

## Task Execution Issues

### Issue: Task fails with exit code 1

**Symptoms:**
```
✗ Task 'build' failed
Exit code: 1
```

**Solutions:**

1. **Check command syntax:**
   ```bash
   dml-nexus task info <task-name>
   ```

2. **Run with verbose:**
   ```bash
   dml-nexus task run <task-name> --verbose
   ```

3. **Check working directory:**
   ```bash
   dml-nexus task info <task-name> | grep "Working Dir"
   ```

4. **Test command manually:**
   ```bash
   cd /path/to/task
   <task-command>
   ```

---

### Issue: Task timeout

**Symptoms:**
```
✗ Task timed out after 300s
```

**Solution:**

Increase timeout:
```bash
# Update task
dml-nexus task edit <task-name> --timeout 600

# Or run with override
dml-nexus task run <task-name> --timeout 600
```

---

## Workflow Issues

### Issue: Workflow execution fails

**Symptoms:**
```
✗ Workflow execution failed
Step 2/5 failed
```

**Solutions:**

1. **Validate workflow:**
   ```bash
   dml-nexus workflow validate <workflow-file>
   ```

2. **Check step dependencies:**
   ```yaml
   # Correct
   steps:
     - name: build
     - name: test
       depends_on: [build]
   
   # Wrong (circular dependency)
   steps:
     - name: build
       depends_on: [test]
     - name: test
       depends_on: [build]
   ```

3. **Run single step:**
   ```bash
   dml-nexus workflow run <workflow> --step <step-name>
   ```

---

### Issue: Workflow conditions not working

**Symptoms:**
- Steps skipped unexpectedly
- Conditions always false

**Solution:**

Check Jinja2 syntax:
```yaml
# Correct
condition: "{{ build.exit_code }} == 0"

# Wrong (missing braces)
condition: "build.exit_code == 0"
```

---

## AI Integration Issues

### Issue: AI always returns mock responses

**Symptoms:**
- Always offline
- Mock suggestions only

**Solutions:**

1. **Check API key:**
   ```bash
   dml-nexus ai config show
   ```

2. **Verify connectivity:**
   ```bash
   dml-nexus system doctor | grep "AI Provider"
   ```

3. **Set provider:**
   ```bash
   dml-nexus ai config set --provider gemini --api-key $GEMINI_API_KEY
   ```

---

### Issue: AI timeout

**Symptoms:**
```
AI request timeout after 30s
```

**Solution:**

Increase timeout:
```bash
dml-nexus ai config set --timeout 60
```

---

## Notification Issues

### Issue: Telegram notifications not sending

**Symptoms:**
- No notifications received
- Error: "Bot token invalid"

**Solutions:**

1. **Verify bot token:**
   ```bash
   dml-nexus notify status
   ```

2. **Check chat ID:**
   - Message @userinfobot on Telegram
   - Verify chat ID matches config

3. **Test connection:**
   ```bash
   dml-nexus notify test telegram
   ```

4. **Ensure bot can message you:**
   - Start conversation with bot
   - Send `/start` command

---

### Issue: Discord/Slack/Email not working

**Symptoms:**
```
⚠️ discord notifications are not implemented in v0.1.0
```

**Solution:**

These channels are **planned for v0.2.0**. Use Telegram for now:
```bash
dml-nexus notify setup telegram
```

---

## Plugin Issues

### Issue: Plugin not loading

**Symptoms:**
```
Plugin 'my-plugin' failed to load
```

**Solutions:**

1. **Check plugin structure:**
   ```
   my-plugin/
   ├── __init__.py
   ├── plugin.py      # Must have Plugin class
   └── plugin.json    # Manifest
   ```

2. **Verify manifest:**
   ```json
   {
     "name": "my-plugin",
     "version": "1.0.0",
     "entry_point": "plugin:Plugin"
   }
   ```

3. **Check logs:**
   ```bash
   dml-nexus --debug plugin list
   ```

---

### Issue: Plugin sandbox errors

**Symptoms:**
```
Import 'subprocess' is not allowed in sandbox
```

**Solution:**

Sandbox restricts certain imports for security. Options:

1. **Use allowed imports only:**
   - Standard library (os, sys, json, etc.)
   - DML Nexus modules

2. **Disable sandbox (trusted plugins only):**
   ```bash
   dml-nexus config set plugin.sandbox_enabled false
   ```

⚠️ **Warning:** Only disable sandbox for trusted plugins!

---

## Database Issues

### Issue: Database locked

**Symptoms:**
```
DatabaseError: database is locked
```

**Solutions:**

1. **Close other instances:**
   ```bash
   # Kill other DML Nexus processes
   pkill -f dml-nexus
   ```

2. **Remove lock file:**
   ```bash
   rm ~/.dml-nexus/data/dml_nexus.lock
   ```

3. **Vacuum database:**
   ```bash
   dml-nexus storage vacuum
   ```

---

### Issue: Database corruption

**Symptoms:**
```
DatabaseError: database disk image is malformed
```

**Solution:**

1. **Backup data:**
   ```bash
   cp ~/DML\ Labs/DML\ Nexus/data/dml_nexus.db backup.db
   ```

2. **Rebuild database:**
   ```bash
   dml-nexus storage cleanup --force
   dml-nexus init
   ```

---

## Performance Issues

### Issue: Slow command execution

**Symptoms:**
- Commands take >5 seconds
- UI lag

**Solutions:**

1. **Disable verbose logging:**
   ```bash
   dml-nexus config set log_level WARNING
   ```

2. **Clear cache:**
   ```bash
   dml-nexus system cleanup --cache
   ```

3. **Reduce parallel tasks:**
   ```bash
   dml-nexus config set settings.parallel 2
   ```

---

### Issue: High memory usage

**Symptoms:**
- Memory >500MB
- System slowdown

**Solution:**

1. **Clear caches:**
   ```bash
   dml-nexus storage cleanup
   ```

2. **Disable metrics:**
   ```bash
   dml-nexus config set metrics_enabled false
   ```

3. **Restart:**
   ```bash
   dml-nexus system cleanup --all
   ```

---

## Scheduler Issues

### Issue: Scheduled tasks not running

**Symptoms:**
- Scheduler shows running but tasks don't execute

**Solution:**

1. **Check scheduler status:**
   ```bash
   dml-nexus scheduler status
   ```

2. **Verify job is enabled:**
   ```bash
   dml-nexus scheduler list
   ```

3. **Restart scheduler:**
   ```bash
   dml-nexus scheduler stop
   dml-nexus scheduler start
   ```

---

## REST API Issues

### Issue: Server won't start

**Symptoms:**
```
Error: Address already in use
```

**Solution:**

```bash
# Check what's using the port
lsof -i :8080

# Kill the process
kill -9 <PID>

# Or use different port
dml-nexus serve --port 3000
```

---

### Issue: API returns 404

**Symptoms:**
```
404 Not Found
```

**Solution:**

Check endpoint path:
```bash
# Correct
curl http://localhost:8080/api/health

# Wrong (missing /api prefix)
curl http://localhost:8080/health
```

---

## 🆘 Getting Help

### Debug Mode

Enable debug logging:
```bash
dml-nexus --debug <command>
```

### View Logs

```bash
# Recent logs
tail -f ~/DML\ Labs/DML\ Nexus/logs/dml_nexus.log

# Search logs
grep "ERROR" ~/DML\ Labs/DML\ Nexus/logs/dml_nexus.log
```

### System Report

Generate diagnostic report:
```bash
dml-nexus system report --format json
```

### Contact Support

- **GitHub Issues:** https://github.com/devmayank-official/dml-nexus/issues
- **Discussions:** https://github.com/devmayank-official/dml-nexus/discussions
- **Email:** devmayank.inbox@gmail.com

---

## 📝 Error Code Reference

| Code | Meaning | Solution |
|------|---------|----------|
| E001 | General error | Check debug logs |
| E002 | Config error | Verify config syntax |
| E003 | Database error | Run `system doctor` |
| E042 | Network error | Check connectivity |
| E101 | Task error | Verify task command |
| E102 | Workflow error | Validate workflow file |
| E201 | Plugin error | Check plugin manifest |
| E301 | AI error | Verify API key |

---

**Last Updated:** March 10, 2026  
**Version:** 0.1.0
