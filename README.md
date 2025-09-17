# Daily Logs Parser

A Python CLI tool that processes daily operational logs to extract technical incidents using AI-powered structured data extraction.

## Features

- **Log Splitting**: Automatically splits daily logs by "DZIEŃ <nr>" markers
- **Noise Filtering**: Removes common operational noise and duplicates
- **AI Extraction**: Uses OpenAI's structured outputs to extract technical incidents
- **Multiple Output Formats**: Generates both JSONL and CSV files for analysis
- **Root Cause Analysis**: Identifies root causes vs. effects in incident chains

## Installation

1. Clone this repository:
   ```bash
   git clone <repository-url>
   cd daily-logs-parser
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Set up environment variables:
   ```bash
   cp env.example .env
   # Edit .env and add your OpenAI API key
   ```

## Usage

```bash
python main.py data/sample_report.txt
```

This will:
- Process the input log file
- Extract incidents using AI
- Generate `out/incidents.jsonl` and `out/incidents_flat.csv`

## Output Schema

Each incident includes:
- Equipment identification and type
- Failure mode and root cause status
- Timing information (start/end times, duration)
- Plant impact description
- Actions taken and current status
- Confidence score and source text spans

## Requirements

- Python 3.8+
- OpenAI API key
- See `requirements.txt` for Python dependencies

## Project Structure

```
├── main.py              # Main application logic
├── schema.py            # Pydantic schema for incident extraction
├── requirements.txt     # Python dependencies
├── data/               # Sample input files
├── out/                # Generated output files
└── README.md           # This file
```