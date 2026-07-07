# pi-extensions

Collection of extension skills for the pi coding agent.

## Repository

https://github.com/rfryer/pi-extensions

## Skills

| Skill | Description |
|-------|-------------|
| gh-comment-review | Automated PR comment evaluation and fix-planning |
| pr-auto-fix | PR comment patch application and critical review |

## Usage

Each skill is standalone. Clone or copy the skill directory and run:

    cd skills/<skill-name>
    python <skill_name>.py

## Contributing

PRs welcome! Follow the existing skill layout:

    skills/<name>/
    |-- <skill_name>.py        # Main executable
    |-- requirements.txt       # Dependencies
    |-- .env.example           # Required environment variables
    |-- README.md              # Documentation
    |-- comment-fix-plans/     # Output directory (for review skills)

## License

MIT
