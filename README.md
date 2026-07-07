# pi-extensions

Collection of extension skills for the [pi](https://github.com/anthropics/pi) coding agent.

## Skills

| Skill | Description |
|-------|-------------|
| `gh-comment-review` | Automated PR comment evaluation & fix-planning |
| `pr-auto-fix` | PR comment patch application & critical review |

## Usage

Each skill is standalone. Clone this repo and run the skill scripts directly:
```bash
cd skills/<skill-name>
python <skill_name>.py
```

## Contributing

PRs welcome! Follow the existing skill layout:
- `skills/<name>/<name>_main.py`
- `skills/<name>/requirements.txt`
- `skills/<name>/.env.example`
- `skills/<name>/README.md`

## License
MIT
