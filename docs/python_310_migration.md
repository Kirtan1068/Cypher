# Python 3.10 Migration Guide

## Why This Is Critical

**Current:** Python 3.13 (bleeding edge)  
**Problem:** AI ecosystem is 2 years behind  
**Impact:** MediaPipe, Chatterbox, faster-whisper incompatible

**Must use:** Python 3.10.11

---

## Step 1: Install Python 3.10.11

### Download
Visit: https://www.python.org/downloads/release/python-31011/

**Windows:** Download "Windows installer (64-bit)"

### Install
- ✅ Check "Add Python 3.10 to PATH"
- ✅ Choose "Customize installation"
- ✅ Install for all users (optional)

### Verify
```bash
py -3.10 --version
# Should show: Python 3.10.11
```

---

## Step 2: Create Virtual Environment

```bash
cd c:\projects\Cypher

# Create venv with Python 3.10
py -3.10 -m venv cypher_env

# Activate
cypher_env\Scripts\activate

# Verify
python --version
# Should show: Python 3.10.11
```

---

## Step 3: Install Dependencies

```bash
# Upgrade pip
python -m pip install --upgrade pip

# Install requirements
pip install -r requirements.txt

# Install additional packages for Phase 5
pip install faster-whisper
pip install chatterbox-tts
```

---

## Step 4: Verify Critical Packages

### Test MediaPipe
```bash
python -c "import mediapipe as mp; print('MediaPipe:', mp.__version__); print('Solutions available:', hasattr(mp, 'solutions'))"
```

**Expected:** Should show version and `Solutions available: True`

### Test Chatterbox
```bash
python -c "from chatterbox import ChatterboxTTS; print('Chatterbox installed')"
```

**Expected:** Should import without errors

### Test faster-whisper
```bash
python -c "from faster_whisper import WhisperModel; print('faster-whisper installed')"
```

**Expected:** Should import without errors

---

## Step 5: Update Project to Use Venv

### Option A: Always Activate (Manual)
```bash
cd c:\projects\Cypher
cypher_env\Scripts\activate
python src/main.py
```

### Option B: Create Launcher Script

**File:** `run_cypher.bat`
```batch
@echo off
cd /d c:\projects\Cypher
call cypher_env\Scripts\activate
python src/main.py
pause
```

---

## Step 6: Test Everything Works

```bash
# Activate environment
cypher_env\Scripts\activate

# Run comprehensive test
python tests/test_all_components.py
```

**Expected Results:**
- ✅ MediaPipe Vision working
- ✅ Chatterbox available
- ✅ All 19+ tests passing

---

## Troubleshooting

### "py -3.10" not found
**Solution:** Python 3.10 not installed. Download and install from python.org

### MediaPipe still fails
**Solution:** 
```bash
pip uninstall mediapipe
pip install mediapipe==0.10.9
```

### Chatterbox install fails
**Solution:**
```bash
# Login to Hugging Face first
pip install huggingface-hub
huggingface-cli login

# Then install
pip install chatterbox-tts
```

### faster-whisper GPU not working
**Solution:**
```bash
# Install CUDA support
pip install faster-whisper[cuda]
```

---

## Next Steps After Migration

1. ✅ Verify all packages work
2. ✅ Update ConversationEngine for streaming STT
3. ✅ Set up Qdrant server
4. ✅ Implement interruption handling
5. ✅ Test timing improvements

---

## Important Notes

- Keep Python 3.13 installed if needed for other projects
- Always activate `cypher_env` before running Cypher
- Update requirements.txt if adding new packages
- Test after migration to ensure nothing broke
