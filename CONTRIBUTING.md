# Contributing to MindTrace

Thank you for your interest in contributing to MindTrace! 🎉

## Getting Started

1. **Fork the repository** on GitHub
2. **Clone your fork** locally:
   ```bash
   git clone https://github.com/YOUR_USERNAME/mindtrace.git
   cd mindtrace
   ```

3. **Set up the development environment**:
   ```bash
   # SDK
   cd packages/sdk
   pip install -e ".[dev]"
   
   # Server
   cd packages/server
   pip install -e ".[dev]"
   
   # UI
   cd packages/ui
   npm install
   ```

## Development Workflow

### Running Tests

```bash
# SDK tests
cd packages/sdk
$env:PYTHONPATH="src"; python -m pytest tests/ -v

# Server tests (start backend first)
cd packages/server
$env:PYTHONPATH="src"; python -m pytest tests/ -v
```

### Code Style

- **Python**: Follow PEP 8, use type hints
- **TypeScript/React**: Follow ESLint rules (run `npm run lint`)

### Commit Messages

Use conventional commits:
- `feat:` New features
- `fix:` Bug fixes
- `docs:` Documentation
- `test:` Adding tests
- `refactor:` Code refactoring

## Pull Request Process

1. Create a feature branch: `git checkout -b feat/your-feature`
2. Make your changes
3. Add/update tests
4. Ensure all tests pass
5. Update documentation if needed
6. Submit a pull request

## Areas for Contribution

- 🐛 Bug fixes
- 📚 Documentation improvements
- ✨ New exporters (Jaeger, Zipkin, etc.)
- 🎨 UI enhancements
- 🧪 Test coverage
- 🔧 Performance optimizations

## Code of Conduct

Be respectful and inclusive. We welcome contributors of all experience levels.

## Questions?

Open an issue on GitHub or start a discussion.
