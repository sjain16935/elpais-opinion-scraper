El País Opinion Scraper

This project was built as part of the BrowserStack Customer Engineering technical assignment.

It uses Selenium to scrape the first 5 articles from the Opinion section of El País (Spanish edition), translates the titles to English, performs basic word frequency analysis, and supports parallel execution on BrowserStack.

What This Project Does

Opens El País in Spanish

Navigates to the Opinion section

Scrapes:

Article title (Spanish)

Article content

Cover image (if available)

Downloads images locally

Translates article titles to English

Runs basic text analysis on translated titles

Can execute across 5 parallel BrowserStack browsers/devices

Project Structure
project/
│
├── main.py                 # Entry point
├── scraper.py              # Selenium scraping logic
├── translator.py           # Title translation logic
├── text_analysis.py        # Word frequency analysis
├── browserstack_runner.py  # Parallel BrowserStack execution
│
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
└── images/                 # Downloaded article images

Requirements

Python 3.10+

Google Chrome (for local run)

BrowserStack account (only required for cross-browser mode)

Dependencies are listed in requirements.txt.

Setup
1. Clone the repository
git clone https://github.com/<your-username>/elpais-scraper.git
cd elpais-scraper

2. Create virtual environment
python -m venv venv

# macOS/Linux
source venv/bin/activate

# Windows
venv\Scripts\activate

3. Install dependencies
pip install -r requirements.txt

4. Configure environment variables

Copy the example file:

cp .env.example .env


Then edit .env and add:

BROWSERSTACK_USERNAME=your_username
BROWSERSTACK_ACCESS_KEY=your_access_key
MYMEMORY_API_KEY=your_email@example.com   # optional


Make sure .env is not committed to GitHub.

Running Locally
python main.py


This will:

Launch a headless Chrome browser

Open El País in Spanish

Navigate to the Opinion section

Scrape the first 5 articles

Download cover images into the images/ folder

Translate titles from Spanish to English

Run word frequency analysis on translated titles

Output is printed directly in the terminal.

Running on BrowserStack

First, ensure your .env contains:

BROWSERSTACK_USERNAME=...
BROWSERSTACK_ACCESS_KEY=...


Then run:

python main.py --browserstack


This executes the scraper in parallel across:

Chrome (Windows 11)

Firefox (Windows 11)

Safari (macOS)

Chrome (Android – Samsung Galaxy S23)

Safari (iOS – iPhone 14)

You can view results in the BrowserStack Automate dashboard:
https://automate.browserstack.com/builds

Each session is marked as pass/fail depending on execution.

Translation Provider

By default, the project uses the MyMemory API (free).

You can optionally switch to Google Cloud Translate by setting:

TRANSLATION_PROVIDER=google
GOOGLE_TRANSLATE_API_KEY=your_key


If no API key is provided, the system falls back gracefully.

Notes

The scraper uses multiple CSS selector fallbacks to handle minor layout changes.

Each BrowserStack thread runs an isolated WebDriver session.

The images/ folder is created automatically if it doesn’t exist.

Exit codes:

0 → success

1 → scraping/runtime error

2 → missing BrowserStack credentials

Common Issues

Page not in Spanish
El País sometimes redirects based on region. If this happens locally, try again or run via BrowserStack.

Translation limit exceeded
Set MYMEMORY_API_KEY to your email to increase the daily limit.

No articles found
El País may have updated its DOM. Inspect and update selectors in scraper.py.

BrowserStack session failure
Check the Automate dashboard for logs and screenshots.