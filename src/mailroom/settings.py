# Fixed values that are the same for every subscriber
COMPANY_ADDRESS = "12 Leaf Lane, Portland, OR 97201"
UNSUBSCRIBE_URL = "https://yoyo40plus.example/unsubscribe"

# Every email comes from Resend's test sender
FROM_ADDRESS = "onboarding@resend.dev"

# Used when RESEND_API_URL and RESEND_API_KEY are not set in the environment
DEFAULT_API_URL = "http://localhost:4000"
DEFAULT_API_KEY = "re_practice"

# How to start the practice server (run in the mailroom folder)
START_COMMAND = "npx emulate@0.12.3 start --service resend"

# Retrying a send: at most 3 tries, waiting 0.5 then 1 second between them
RETRY_WAITS = [0.5, 1.0]
# seconds one try may take before it is stopped (--timeout changes it)
DEFAULT_TIMEOUT = 5.0
