# Archived Setup Scripts

These scripts have been replaced by the new setup system located in `scripts/setup/`.

## Why Were These Archived?

The old scripts had several issues:
- ❌ Hardcoded absolute paths (only worked on specific machines)
- ❌ Not cross-platform compatible
- ❌ Duplicated functionality
- ❌ Difficult to maintain

## New Setup System

**Use these instead:**

### Linux/macOS
```bash
./scripts/setup/setup.sh
```

### Windows
```powershell
.\scripts\setup\setup.ps1
```

### Documentation
- **Setup Guide:** `docs/setup/README.md`
- **Quick Start:** `docs/setup/QUICKSTART.md`
- **Troubleshooting:** `docs/setup/TROUBLESHOOTING.md`

## Archived Files

- `install_policy_deps.bat` - Python dependency installation (now handled by setup script)
- `RUN_FULL_SETUP.bat` - Full setup automation (replaced by `scripts/setup/setup.sh`)
- `setup_policy_feature.bat` - Policy feature setup (integrated into main setup)
- `Setup-PolicyFeature.ps1` - PowerShell setup (replaced by `scripts/setup/setup.ps1`)
- `start_docker.bat` - Docker startup (replaced by `scripts/dev/start-services.sh`)



