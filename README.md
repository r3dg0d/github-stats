# github-stats

Self-hosted GitHub stats cards for [@r3dg0d](https://github.com/r3dg0d), in the same palette as
[r3dg0d.github.io](https://r3dg0d.github.io) (iNiR's generated Material scheme from my NixOS desktop).

![Overview](generated/overview.svg)
![Languages](generated/languages.svg)
![Contributions](generated/activity.svg)

## How it works

A scheduled GitHub Action runs `stats.py` every six hours. The script asks GitHub's GraphQL API for
public data, renders three static SVGs into [`generated/`](generated), and commits them only when a
number changed. The profile README embeds them straight from this repo.

- **No third-party service.** No Vercel/Heroku card server, nothing outside GitHub.
- **Public data only.** Repositories are queried with `privacy: PUBLIC`, and the workflow's own
  `GITHUB_TOKEN` cannot see private repositories or private contributions.
- **Standard library only.** One Python file, no dependencies. Cards are plain SVG with a
  `<title>`/`<desc>` for screen readers, no scripts, and every text value XML-escaped.

| Card | Shows |
|------|-------|
| `overview.svg` | Contributions, commits, PRs and issues in the last 12 months; current and longest streak; public repos, stars, forks |
| `languages.svg` | Language share by code size across public, non-fork repositories |
| `activity.svg` | Weekly contributions over the last 12 months |

`generated/stats.json` has the same numbers as data.

## Use it

```md
![GitHub stats](https://raw.githubusercontent.com/r3dg0d/github-stats/main/generated/overview.svg)
```

To run it for another account, fork the repo, set `STATS_USER` in the workflow's `env`, and run the
workflow once from the Actions tab.

```sh
GITHUB_TOKEN=... python3 stats.py   # fetch and render into generated/
python3 tests/test_stats.py         # offline tests (fixture data)
```

Running it locally with a personal token may include private contribution counts that token can see,
so let the workflow produce the committed cards.

MIT — see [LICENSE](LICENSE).
