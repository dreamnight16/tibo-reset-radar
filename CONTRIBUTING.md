# Contributing to Tibo Reset Radar

Thanks for your interest in contributing!

## Getting Started

```bash
git clone https://github.com/dreamnight16/tibo-reset-radar.git
cd tibo-reset-radar

# No third-party dependencies are required for the core project.
python -m unittest discover -s tests -v
```

## Development Workflow

1. Fork the repo and create a branch from `main`
2. Make your changes
3. Run `python -m unittest discover -s tests -v` to verify all tests pass
4. Add tests for new functionality
5. Commit using [Conventional Commits][conv] format
6. Push and open a pull request

## Commit Convention

```
feat: detect reset card issuance as a separate event type
fix: apply DST-aware Pacific to Beijing conversion
refactor: extract view assembly into app/viewapi.py
test: cover lognormal conditional probability
docs: document Vercel framework preset requirement
```

Types: `feat` `fix` `refactor` `test` `docs` `chore` `perf` `ci`

## Code Style

- Python standard library only — do not add third-party runtime dependencies
- Full type hints on all public functions
- Follow PEP 8
- Keep functions small and single-purpose
- Error handling: raise typed exceptions, no bare `except:`
- Frontend stays plain HTML/CSS/JS with no build step

## Testing

- Add unit tests for new behaviour under `tests/`
- Prefer deterministic tests: pass an explicit `now` instead of relying on the clock
- Do not hit the network in tests — feed fixtures into the parsing and prediction functions

## Pull Request Checklist

- [ ] All tests pass (`python -m unittest discover -s tests -v`)
- [ ] Type hints added for new public APIs
- [ ] New tests added for new behavior
- [ ] `CHANGELOG.md` updated
- [ ] Frontend changes still follow DNDL 3.0 (`public/vendor/dndl3/` is unmodified)
- [ ] UI changes include a current-build screenshot and do not introduce gradients, Acrylic, or hardcoded brand colours

## Questions?

Open an [issue](https://github.com/dreamnight16/tibo-reset-radar/issues).

[conv]: https://www.conventionalcommits.org/
