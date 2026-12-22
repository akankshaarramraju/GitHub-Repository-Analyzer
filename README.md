# GitHub Repository Analyzer

An interactive web application built with **Python and Streamlit** that analyzes public GitHub repositories and converts repository data into meaningful statistics, visualizations, and insights.

Users can enter a GitHub repository URL and explore its programming languages, commits, contributors, issues, pull requests, repository structure, and other important metrics through an interactive dashboard.

## Overview

GitHub Repository Analyzer helps developers understand repository activity and project structure without manually exploring multiple GitHub pages.

The application integrates with the GitHub REST API to collect repository information, processes the retrieved data using Python, and presents the results through interactive charts, tables, and automated insights.

## Key Features

- **Repository Overview:** Displays repository information, including stars, forks, watchers, description, license, and other statistics.
- **Programming Language Analysis:** Identifies programming languages and displays their distribution by percentage and bytes.
- **Commit Analysis:** Explores recent commits and weekly commit activity.
- **Contributor Analysis:** Displays contributors and their contribution counts.
- **Issues and Pull Requests:** Provides information about open and closed issues and pull requests.
- **File Structure Analysis:** Displays repository files, folders, file extensions, and directory distribution.
- **Interactive Visualizations:** Generates charts using Plotly.
- **Automated Insights:** Provides meaningful observations based on analyzed repository data.
- **Custom Chart Builder:** Allows users to create charts using available analysis tables.
- **Input Validation:** Checks repository URLs and handles invalid inputs.
- **Error Handling:** Handles missing data, API errors, and unavailable repository sections.
- **GitHub API Authentication:** Supports an optional personal access token to increase API rate limits.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.11 | Core programming language |
| Streamlit | Interactive web application |
| Pandas | Data processing and analysis |
| Requests | GitHub API integration |
| Plotly | Interactive charts and visualizations |
| GitHub REST API | Repository data collection |

## Project Architecture

The project follows a modular structure to maintain clean, reusable, and organized code.

```text
GitHub-Repository-Analyzer/
│
├── app.py
├── requirements.txt
├── .python-version
│
├── .streamlit/
│   ├── config.toml
│   └── secrets.toml.example
│
├── src/
│   ├── config.py
│   ├── exceptions.py
│   │
│   ├── validation/
│   │   └── repository.py
│   │
│   ├── api/
│   │   ├── github_client.py
│   │   └── collector.py
│   │
│   ├── analysis/
│   │   ├── normalize.py
│   │   ├── statistics.py
│   │   ├── profiling.py
│   │   ├── insights.py
│   │   └── pipeline.py
│   │
│   ├── charts/
│   │   └── builders.py
│   │
│   └── ui/
│       ├── sidebar.py
│       ├── data_loader.py
│       └── sections.py
│
└── tests/
    ├── __init__.py
    ├── test_analysis.py
    ├── test_charts.py
    └── test_repository_validation.py
```

## How It Works

The application follows these steps:

1. **Input:** The user enters a public GitHub repository URL.
2. **Validation:** The application validates the URL and extracts the repository owner and name.
3. **Data Collection:** The GitHub REST API retrieves repository details and activity information.
4. **Data Processing:** Raw API responses are cleaned and converted into structured data.
5. **Data Analysis:** Python and Pandas calculate statistics, percentages, and repository metrics.
6. **Visualization:** Plotly generates interactive charts and graphs.
7. **Insights:** The application generates observations based on the analyzed data.
8. **Dashboard:** Results are displayed through an interactive Streamlit interface.

## Future Enhancements

- Compare multiple GitHub repositories.
- Support pagination for larger repositories.
- Add repository release history.
- Include dependency analysis.
- Export analysis results as CSV and Markdown reports.
- Maintain previous repository analysis history.
- Integrate GitHub Actions for automated testing.
- Improve repository insights with advanced data analysis.

## Author

**Akanksha Arram Raju**

GitHub: [@akankshaarramraju](https://github.com/akankshaarramraju)

Project Repository: [GitHub Repository Analyzer](https://github.com/akankshaarramraju/GitHub-Repository-Analyzer)