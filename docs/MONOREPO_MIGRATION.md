# Monorepo Migration Guide

**Version**: 1.0.1 | **Date**: 2025-11-08

## Overview

The Upbit Trading Bot has been migrated from a single-directory structure to a **monorepo** structure using workspaces.

### What Changed?

#### Before (Single Repository)
```
ubiquitous-barnacle/
├── backend/
├── frontend/
├── config/
├── main.py
├── requirements.txt
└── ...
```

#### After (Monorepo)
```
ubiquitous-barnacle/
├── packages/
│   ├── server/       # Backend package
│   │   ├── backend/
│   │   ├── config/
│   │   ├── main.py
│   │   ├── requirements.txt
│   │   ├── API_REFERENCE.md
│   │   ├── package.json
│   │   └── .claude/
│   └── web/          # Frontend package
│       ├── frontend/
│       └── package.json
├── package.json      # Root workspace config
├── README.md
└── ...
```

---

## Benefits of Monorepo Structure

### 1. **Better Organization**
- Clear separation between server and client packages
- Each package has its own configuration
- Easier to navigate and find files

### 2. **Scalability**
- Easy to add new packages (mobile app, CLI, etc.)
- Each package can have different dependencies
- Teams can work on different packages independently

### 3. **Consistency**
- Unified version numbers across packages
- Shared root-level configuration
- Single source of truth for releases

### 4. **Easier Deployment**
- Deploy frontend and backend together
- Version everything as a unit
- Simplified CI/CD pipelines

### 5. **Better Documentation**
- Package-specific documentation
- Centralized API documentation
- Clear separation of concerns

---

## Directory Structure

### Root Level (`/`)

```
package.json              # Monorepo root configuration
README.md                 # Main project README
CHANGELOG.md              # Version history
LICENSE                   # MIT License
QUICK_START.md            # Quick start guide
STRATEGY_GUIDE.md         # Strategy customization guide
AUTO_TRADING_GUIDE.md     # Auto trading guide
MONOREPO_MIGRATION.md     # This file
```

### Server Package (`packages/server/`)

```
main.py                       # Server entry point
requirements.txt              # Python dependencies
package.json                  # Package configuration
API_REFERENCE.md              # Complete API documentation

backend/
├── api/                       # Upbit API client
├── database/                  # Database models & repository
├── strategies/                # Trading strategies
├── trading/                   # Trading engine
├── utils/                     # Utilities
└── web/                       # FastAPI routes

config/
├── config.yaml               # Main configuration
└── strategies.yaml           # Strategy parameters

.claude/
├── api_context.md            # API documentation for Claude
└── commands/
    └── api-context.md        # API context command
```

### Web Package (`packages/web/`)

```
package.json                   # Package configuration

frontend/
├── index.html                # Simple dashboard
├── dashboard.html            # Advanced dashboard
├── app.js                    # JavaScript logic
└── README.md                 # Frontend guide
```

---

## Migration Instructions for Users

If you cloned the repository before the migration, follow these steps:

### Option 1: Fresh Clone (Recommended)
```bash
# Remove old clone
rm -rf ubiquitous-barnacle

# Clone fresh
git clone https://github.com/yourusername/ubiquitous-barnacle.git
cd ubiquitous-barnacle

# Install dependencies
cd packages/server
pip install -r requirements.txt
```

### Option 2: Update Existing Clone
```bash
# Update git
git pull origin main

# Update dependencies
cd packages/server
pip install -r requirements.txt

# Update any symlinks or shortcuts you may have created
```

---

## File Path Changes

### Backend Files

| Old Path | New Path |
|----------|----------|
| `backend/` | `packages/server/backend/` |
| `config/` | `packages/server/config/` |
| `main.py` | `packages/server/main.py` |
| `requirements.txt` | `packages/server/requirements.txt` |
| `.env.example` | `packages/server/.env.example` |
| `auto_trade_scalping.py` | `packages/server/auto_trade_scalping.py` |
| `test_strategy.py` | `packages/server/test_strategy.py` |
| `run.sh`, `run.bat` | `packages/server/run.sh`, `run.bat` |
| `stop.sh`, `stop.bat` | `packages/server/stop.sh`, `stop.bat` |

### Frontend Files

| Old Path | New Path |
|----------|----------|
| `frontend/` | `packages/web/frontend/` |

### Root Documentation (Unchanged)

| File |
|------|
| `README.md` |
| `CHANGELOG.md` |
| `LICENSE` |
| `QUICK_START.md` |
| `STRATEGY_GUIDE.md` |
| `AUTO_TRADING_GUIDE.md` |

---

## New Files Added

### Monorepo Configuration

- `package.json` - Root workspace configuration
- `packages/server/package.json` - Server package config
- `packages/web/package.json` - Web package config

### Documentation

- `packages/server/API_REFERENCE.md` - **Complete API Documentation**
- `packages/server/.claude/api_context.md` - API context for Claude Code
- `packages/server/.claude/commands/api-context.md` - API context command
- `MONOREPO_MIGRATION.md` - This migration guide

---

## Usage Instructions

### Starting the Server

**Before**:
```bash
cd ubiquitous-barnacle
python main.py
```

**After**:
```bash
cd ubiquitous-barnacle/packages/server
python main.py
```

Or from root:
```bash
cd ubiquitous-barnacle
python packages/server/main.py
```

### Starting the Frontend

**Before**:
```bash
cd ubiquitous-barnacle/frontend
python -m http.server 8080
```

**After**:
```bash
cd ubiquitous-barnacle/packages/web
python -m http.server 8080
```

### Starting Auto Trading

**Before**:
```bash
cd ubiquitous-barnacle
python auto_trade_scalping.py
```

**After**:
```bash
cd ubiquitous-barnacle/packages/server
python auto_trade_scalping.py
```

### Configuration

The `.env` file location remains the same (in the server package):

```bash
cd ubiquitous-barnacle/packages/server
cp .env.example .env
# Edit .env with your API keys
```

---

## API Documentation

### New Resource

A **complete API reference** has been created and is available in:

📖 **[packages/server/API_REFERENCE.md](packages/server/API_REFERENCE.md)**

This includes:
- All 40+ API endpoints
- Request/response examples
- Error codes and handling
- WebSocket documentation
- Data type specifications
- Quick start examples

### Using API Context in Claude Code

The API documentation is automatically available for Claude Code prompts via:

```
.claude/api_context.md       # Markdown format
.claude/commands/api-context.md  # Command format
```

When working on backend features, Claude can instantly reference:
- All endpoint specifications
- Request/response formats
- Parameter descriptions
- Example curl commands
- Common error codes

---

## Import Paths

If you have custom scripts importing from backend modules, update the paths:

**Before**:
```python
from backend.strategies.base_strategy import BaseStrategy
from backend.utils.logger import get_logger
```

**After** (same, as long as you run from the correct directory):
```python
# When running from packages/server/
from backend.strategies.base_strategy import BaseStrategy
from backend.utils.logger import get_logger
```

Or if running from project root:
```python
import sys
sys.path.insert(0, 'packages/server')
from backend.strategies.base_strategy import BaseStrategy
```

---

## Development Workflow

### Adding Features

1. **Backend feature**:
   ```bash
   cd packages/server
   # Make changes in backend/
   python main.py
   ```

2. **Frontend feature**:
   ```bash
   cd packages/web
   python -m http.server 8080
   # Make changes in frontend/
   ```

3. **Update root documentation**:
   ```bash
   # Edit in project root
   vim README.md
   vim CHANGELOG.md
   ```

### Testing

```bash
cd packages/server
python -m pytest tests/
```

### Running Multiple Services

**Terminal 1 - Backend**:
```bash
cd packages/server
python main.py
```

**Terminal 2 - Frontend**:
```bash
cd packages/web
python -m http.server 8080
```

**Terminal 3 - Auto Trading** (optional):
```bash
cd packages/server
python auto_trade_scalping.py
```

---

## Git Changes

### New Files in Git

```
packages/server/API_REFERENCE.md
packages/server/package.json
packages/server/.claude/api_context.md
packages/server/.claude/commands/api-context.md
packages/web/package.json
package.json
MONOREPO_MIGRATION.md
```

### Moved Files

All backend and frontend files have been moved, but with the same content. Git will show them as:
- Deleted from old location
- Added to new location

Or with `git log --follow` you can see the history.

---

## Troubleshooting

### "Module not found" errors

**Solution**: Ensure you're running from the correct directory:
```bash
cd packages/server
python main.py
```

### Old import paths not working

If you have custom scripts, update import paths:
```python
# Add packages/server to Python path
import sys
sys.path.insert(0, 'packages/server')
```

### WebSocket connection failed

**Ensure**:
1. Server is running: `cd packages/server && python main.py`
2. Frontend is accessing correct URL: `http://localhost:8000`
3. Check browser console for errors

### File not found in data directory

The `data/` directory is created automatically when the server runs:
```bash
cd packages/server
python main.py  # Creates data/logs/, data/trading.db
```

---

## Benefits for Development

### For Contributors
- Clear package boundaries
- Easier to work on specific features
- Independent package versions
- Self-contained dependencies

### For CI/CD
- Can run tests per package
- Can deploy packages independently
- Can cache dependencies per package
- Better version control

### For Documentation
- Package-specific README files
- Centralized API documentation
- Clear separation of concerns
- Easier to find information

---

## FAQ

**Q: Do I need to change my workflow?**
A: Minimally. Just navigate to `packages/server/` before running the backend.

**Q: Can I still use the same .env file?**
A: Yes, it's in `packages/server/.env` (same relative location).

**Q: Will my data be preserved?**
A: Yes, the database at `packages/server/data/trading.db` is unchanged.

**Q: Can I use the old paths?**
A: No, files are physically moved. Update paths or create shortcuts if needed.

**Q: How do I deploy this?**
A: Deploy both packages together for consistency. Use root `package.json` for versioning.

---

## Next Steps

1. **Review Documentation**
   - Read [API_REFERENCE.md](packages/server/API_REFERENCE.md)
   - Review [README.md](README.md) for updated structure

2. **Update Shortcuts** (if you have any)
   - Update IDE shortcuts to point to new paths
   - Update CI/CD configurations

3. **Test Everything**
   - Run backend: `cd packages/server && python main.py`
   - Open frontend: `http://localhost:8080/frontend/dashboard.html`
   - Test auto trading: `python auto_trade_scalping.py`

4. **Update Custom Scripts**
   - If you have custom scripts, update import paths
   - Test with new directory structure

---

## Support

For issues with the migration:
1. Check this guide
2. Review [README.md](README.md) for current structure
3. Check [API_REFERENCE.md](packages/server/API_REFERENCE.md) for API details
4. Review logs: `packages/server/data/logs/trading.log`

---

## Version History

### v1.0.1 (Monorepo)
- Migrated to monorepo structure
- Created complete API documentation
- Added Claude Code API context
- Updated all documentation

### v1.0.0 (Single Directory)
- Initial release with single directory structure

---

**Last Updated**: 2025-11-08
**Migration Date**: 2025-11-08
**License**: MIT
