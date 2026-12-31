# Nassaurus v24 integration — Stage 1 foundation

Branch: integration/nassaurus-stage1-foundation

Stage 1 adds a dependency-free configuration contract and a renderer-neutral script adapter. It does not modify generate.py, the production GitHub Actions workflow, the script bank, FFmpeg commands, TTS, or Facebook publishing.

Safety guarantees:
- default_mode = legacy
- production_mode = legacy
- allow_experimental_scheduled_render = false
- audio remains owned by PromptVideo
- background music remains disabled
- unknown character references and invalid scene timing are rejected

Test coverage:
- legacy default and experimental scheduling lock
- invalid production mode rejection
- one-character storyboard fixture
- two-character storyboard fixture
- narration-only storyboard fixture
- invalid character reference rejection
- empty script rejection

These tests validate contracts and adaptation only. They do not claim actual Nassaurus rendering or lip-sync.
