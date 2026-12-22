# GitHub Repository Analyzer

An interactive Streamlit app that turns a public GitHub repository URL into a readable analysis: summary numbers, language breakdowns, commit activity, contributors, issues, pull requests, the file tree, charts, and short written observations.

![Python](https://img.shields.io/badge/Python-3.11-3776AB)
![Streamlit](https://img.shields.io/badge/Streamlit-app-FF4B4B)
![Status](https://img.shields.io/badge/status-portfolio%20project-0969da)

## Short project description

Paste a public repository link. The app calls the GitHub API, cleans the response, and presents the result in tabs. It is a data analysis project with a shareable interface, built for someone who wants to practice the full path from raw API data to a chart and a sentence.

## Why this project was built

Reading a repository page shows stars and a file list, but it does not train the steps a data scientist actually does:

1. Collect data from an API.
2. Check that the input is valid.
3. Clean messy JSON into tables.
4. Profile what arrived and what is missing.
5. Summarize the tables.
6. Draw charts.
7. Write careful observations that match the data.
8. Share the result in an app other people can run.

GitHub Repository Analyzer is a portfolio project for that workflow. The subject is familiar, the data is real, and the finished app can be deployed for free.

## Key features

- Accepts a public GitHub URL, an `owner/repository` shortcut, or an SSH clone URL
- Loads repository details: name, owner, description, stars, forks, watchers, open issues, license, topics, and dates
- Summarizes programming languages by bytes and percentage
- Shows up to 100 recent commits and a weekly commit-activity line
- Ranks contributors by the contribution counts GitHub returns
- Shows a sample of issues and pull requests, with open and closed counts
- Lists files and folders, plus extension and top-level folder charts
- Writes short automatic observations from the calculated tables
- Includes a custom chart builder for the prepared tables
- Stays on the page when the URL is invalid, a section is empty, or GitHub omits data
- Optional GitHub token for a higher API rate limit

## Tech stack

| Piece | Role |
| --- | --- |
| Python 3.11 | Language used for the whole project |
| Streamlit | Interactive application and layout |
| Requests | HTTP calls to the GitHub REST API |
| pandas | Tables, grouping, and percentages |
| Plotly | Bar, pie, and line charts |

Streamlit Community Cloud installs these from `requirements.txt`.

## Screenshots

The image links below are placeholders. After you run the app, save PNG files into `docs/screenshots/` using these exact names. GitHub will then show them in this section.

| Screen | File |
| --- | --- |
| Welcome page and sidebar | `docs/screenshots/01-welcome.png` |
| Overview tab | `docs/screenshots/02-overview.png` |
| Languages tab | `docs/screenshots/03-languages.png` |
| Commits tab | `docs/screenshots/04-commits.png` |
| Contributors tab | `docs/screenshots/05-contributors.png` |
| Issues and pull requests tab | `docs/screenshots/06-issues-pull-requests.png` |
| Files tab | `docs/screenshots/07-files.png` |
| Insights tab | `docs/screenshots/08-insights.png` |
| Custom chart builder | `docs/screenshots/09-custom-charts.png` |
| Invalid URL message | `docs/screenshots/10-invalid-url.png` |

![Welcome page](docs/screenshots/01-welcome.png)
![Overview tab](docs/screenshots/02-overview.png)
![Languages tab](docs/screenshots/03-languages.png)
![Commits tab](docs/screenshots/04-commits.png)
![Contributors tab](docs/screenshots/05-contributors.png)
![Issues and pull requests](docs/screenshots/06-issues-pull-requests.png)
![Files tab](docs/screenshots/07-files.png)
![Insights tab](docs/screenshots/08-insights.png)
![Custom chart builder](docs/screenshots/09-custom-charts.png)
![Invalid URL](docs/screenshots/10-invalid-url.png)

## Project architecture

The app is split by responsibility so each file can be read on its own. `app.py` only connects the steps. It does not contain the analysis rules.

```text
GitHub-Repository-Analyzer/
├── app.py                          # Streamlit entry point and controller
├── requirements.txt                # Python packages to install
├── .python-version                 # Python 3.11 for Streamlit Community Cloud
├── .streamlit/
│   ├── config.toml                 # Theme settings
│   └── secrets.toml.example        # Example token file (copy it, do not commit secrets)
├── src/
│   ├── config.py                   # Page size, timeout, colors, display limits
│   ├── exceptions.py               # Errors with messages safe to show in the app
│   ├── validation/
│   │   └── repository.py           # URL checks and owner/name parsing
│   ├── api/
│   │   ├── github_client.py        # One function per GitHub endpoint
│   │   └── collector.py            # Loads every section and records partial failures
│   ├── analysis/
│   │   ├── normalize.py            # JSON to small records
│   │   ├── statistics.py           # Tables, shares, and file counts
│   │   ├── profiling.py            # Ready / empty / unavailable profile
│   │   ├── insights.py             # Written observations
│   │   └── pipeline.py             # Runs the analysis steps in order
│   ├── charts/
│   │   └── builders.py             # Plotly figures, including the custom builder
│   └── ui/
│       ├── sidebar.py              # URL, token, and buttons
│       ├── data_loader.py          # Cache and token lookup
│       └── sections.py             # Tabs and layout
├── tests/                          # Checks that do not need a browser
└── docs/screenshots/               # Add your PNG files here
```

```mermaid
flowchart TD
    sidebar[Sidebar URL] --> validate[validation/repository.py]
    validate --> collect[api/collector.py]
    collect --> client[api/github_client.py]
    client --> github[GitHub REST API]
    collect --> pipeline[analysis/pipeline.py]
    pipeline --> stats[statistics profiling insights]
    stats --> charts[charts/builders.py]
    charts --> ui[ui/sections.py]
    ui --> browser[Browser]
```

## How the app works

When you click **Analyze repository**, the app does the following:

1. **Validate.** `validate_repository_url()` accepts a normal GitHub link, a `www` link, a `/tree/...` link, a `.git` clone link, `owner/repository`, or `git@github.com:owner/repository.git`. Anything else raises a message and the app does not call GitHub.
2. **Collect.** `collect_repository_data()` requests the repository, languages, commits, weekly activity, contributors, issues, pull requests, and the file tree. The repository request is required. If a later request fails, that section is marked unavailable and the rest of the page still renders.
3. **Normalize.** GitHub JSON is reduced to the columns the app shows: dates, counts, titles, paths, and labels.
4. **Analyze.** Language shares, weekly counts, open/closed totals, extension counts, and folder counts are calculated with pandas.
5. **Profile.** A small table says whether each section is Ready, Empty, Estimated, Partial, or Unavailable.
6. **Insights.** Rule-based sentences describe only the numbers that were calculated. If a section failed to load, the text says it could not be loaded. It does not pretend the repository is empty.
7. **Render.** Streamlit draws the tabs. Plotly draws the charts. Changing a custom chart reuses the cached GitHub response for 10 minutes.

Two limits are easy to misread, so the app states them in the interface:

- Commit, contributor, issue, and pull request lists are the latest **100** records, not the full history.
- GitHub's **open issue count includes open pull requests**.

Weekly activity prefers GitHub's own one-year statistic. If GitHub is still calculating it, the line chart is labeled as an estimate from the recent commit sample.

## How to run locally

Use Python 3.10 or newer. Python 3.11 is the version this project targets.

Open PowerShell in the project folder:

```powershell
cd F:\GitHub-Repository-Analyzer
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Streamlit prints a local address, usually [http://localhost:8501](http://localhost:8501), and opens a browser tab.

If `python` is not recognized, install Python from [python.org](https://www.python.org/downloads/) and tick **Add python.exe to PATH**, then open a new PowerShell window.

Optional checks that do not start the app:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

### Optional GitHub token

Public repositories work without a token. Unauthenticated calls share a limit of about 60 requests per hour, and one analysis uses about 8 requests.

To raise the limit:

1. Open [GitHub token settings](https://github.com/settings/tokens/new).
2. Generate a classic personal access token. For public repositories, you do not need to tick any scopes.
3. Paste it into the sidebar, **or** save it outside the code:
   - Environment variable: `GITHUB_TOKEN`
   - Or copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and set `GITHUB_TOKEN`

`.streamlit/secrets.toml` is listed in `.gitignore`. Do not commit a token.

The sidebar value is used first, then the environment variable, then Streamlit secrets.

## How to analyze a GitHub repository

1. Start the app with the command above.
2. Paste a public repository URL into **Repository URL**.
3. Leave the token blank unless you have already hit the rate limit.
4. Click **Analyze repository**.
5. Read the green success line. Yellow warnings mean a section was skipped or estimated.
6. Walk through the tabs from Overview to Custom charts.
7. On **Custom charts**, pick a table, a category column, a number column, and a chart type.
8. Click **Clear results** to return to the welcome page.

Useful first repositories:

- [https://github.com/octocat/Hello-World](https://github.com/octocat/Hello-World) is small and fast.
- [https://github.com/psf/requests](https://github.com/psf/requests) has a normal project shape.
- [https://github.com/pandas-dev/pandas](https://github.com/pandas-dev/pandas) is large, so the 100-row samples and the file-tree note are easier to see.

You can also type `psf/requests` without the `https://github.com` part.

## GitHub API integration

The client uses the public REST API at `https://api.github.com`. Each function in `src/api/github_client.py` calls one endpoint:

| App section | Endpoint |
| --- | --- |
| Overview | `GET /repos/{owner}/{repo}` |
| Languages | `GET /repos/{owner}/{repo}/languages` |
| Recent commits | `GET /repos/{owner}/{repo}/commits` |
| Weekly activity | `GET /repos/{owner}/{repo}/stats/commit_activity` |
| Contributors | `GET /repos/{owner}/{repo}/contributors` |
| Issues | `GET /repos/{owner}/{repo}/issues` |
| Pull requests | `GET /repos/{owner}/{repo}/pulls` |
| Files and folders | `GET /repos/{owner}/{repo}/git/trees/{branch}?recursive=1` |

Request details that matter:

- The app sends `Accept: application/vnd.github+json`, a User-Agent, and `X-GitHub-Api-Version: 2022-11-28`.
- A token, when present, is sent as `Authorization: Bearer <token>`.
- List endpoints request `per_page=100`, which is GitHub's maximum page size. The app does not walk later pages.
- The issues endpoint also returns pull requests. Rows that contain a `pull_request` field are removed so issues and pull requests stay separate.
- `watchers_count` currently mirrors stars. The app shows `subscribers_count` as watchers.
- The weekly statistic can answer with HTTP 202 while GitHub calculates it. The client waits briefly, tries once more, then falls back to the commit sample.
- An empty repository often returns HTTP 409 for commits. That becomes an empty table, not a crash.
- HTTP 404 on the repository becomes "repository was not found".
- HTTP 403 or 429 caused by the rate limit stops later requests and shows one explanation.

Official reference: [GitHub REST API documentation](https://docs.github.com/en/rest).

## Deployment

This project is set up for [Streamlit Community Cloud](https://share.streamlit.io).

The cloud service needs:

- `requirements.txt` so it can install the packages
- `app.py` in the repository root, which is the main file
- `.python-version` containing `3.11`

### Deploy steps

1. Push the project to a **public** GitHub repository. The next section lists the Git commands.
2. Sign in at [share.streamlit.io](https://share.streamlit.io) with the same GitHub account.
3. Click **Create app**.
4. Choose the repository, branch `main`, and main file path `app.py`.
5. In advanced settings, choose Python 3.11 if the page asks. `.python-version` should already select it.
6. Optional: open **Secrets** and add the same line used in `.streamlit/secrets.toml.example`:

   ```toml
   GITHUB_TOKEN = "paste-your-token-here"
   ```

7. Click **Deploy**.

The live address looks like `https://github-repository-analyzer.streamlit.app`. The first visit after a quiet period can take a moment because Community Cloud apps sleep when nobody is using them.

Redeploy by pushing a new commit to `main`. The cloud app updates from that branch.

Do not put a real token in `config.toml`, `README.md`, or any tracked file. Community Cloud secrets stay on Streamlit's side.

## Future improvements

- Fetch more than one page so large repositories are not limited to 100 commits, issues, or contributors
- Compare two repositories on the same screen
- Add release history and dependency files to the profile
- Export the tables and observations as a Markdown or CSV report
- Save previous searches locally so a refresh does not require another API call
- Run the unit tests in GitHub Actions on every push

## License

No license file is included yet. Add one before you invite other people to reuse the code.
