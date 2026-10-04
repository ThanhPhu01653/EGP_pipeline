# EGP Data Pipeline

Data engineering project for collecting and processing public procurement data from Vietnam's E-Government Procurement (EGP) system.

## Pipeline

```text
EGP API
   ↓
Extract
   ↓
Bronze / Raw Data
   ↓
Transform / Cleaning
   ↓
Data Warehouse
   ↓
BI / Analytics
```

## Project Structure

```text
EGP_pipeline/
├── config/
├── data/
├── src/
├── .gitignore
├── requirements.txt
└── README.md
```

Raw crawled data in `data/` is not tracked by Git.

## Setup

Create a virtual environment and install dependencies:

```bash
pip install -r requirements.txt
```

## Data Source

Vietnam National E-Procurement System (EGP / Mua Sắm Công).

## Status

Project under development.