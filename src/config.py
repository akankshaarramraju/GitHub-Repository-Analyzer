"""Settings that are easier to change when they live in one file."""

# Base address for GitHub's REST API. The app adds paths such as /repos/owner/name.
API_BASE_URL = "https://api.github.com"

# GitHub asks clients to send an API version and a User-Agent header.
API_VERSION = "2022-11-28"
USER_AGENT = "github-repository-analyzer"

# GitHub allows up to 100 records per page. The app requests one page per list.
PAGE_SIZE = 100

# Stop waiting if GitHub does not answer within this many seconds.
REQUEST_TIMEOUT_SECONDS = 20

# Reuse a successful response for 10 minutes so button clicks do not refetch immediately.
CACHE_TTL_SECONDS = 600

# Shared chart color. GitHub's documentation blue keeps the charts consistent.
PRIMARY_COLOR = "#0969da"

# Large repositories can have dozens of languages or contributors.
# The preset charts keep the most important rows so labels stay readable.
MAX_BAR_ROWS = 15
MAX_PIE_SLICES = 8

# The file table can be very long. Counts still use the full list.
MAX_FILE_ROWS_DISPLAY = 300
