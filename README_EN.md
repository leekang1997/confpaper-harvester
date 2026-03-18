# ConfPaper-Harvester

[中文](./README.md) | [English](./README_EN.md)

`ConfPaper-Harvester` is a lightweight paper collection and PDF downloading tool for academic literature search. It supports conference/year targeting plus keyword-based filtering and local file organization.

## At A Glance

- Project type: multi-conference paper harvesting and PDF downloading tool
- Core goal: reduce repetitive manual work in browsing proceedings, filtering titles, and saving PDFs
- Best for: researchers doing literature review, topic scouting, and paper collection
- Dependency: requires internet access and reachable conference websites or APIs
- Current stage: initial open-source release focused on automated harvesting and filtering

## Project Positioning

During literature review, a surprising amount of time is spent not on reading papers, but on:

- browsing conference pages one by one
- checking titles manually for relevance
- opening PDFs, saving them, and reorganizing folders
- repeating the same process for each new topic

This project automates that repetitive front-end work so topic-driven paper collection becomes easier.

## Current Capabilities

- harvests paper lists by conference and year
- supports sources such as ACL Anthology, OpenReview, PMLR, and AAAI pages
- filters papers by title keywords
- creates keyword-based subfolders automatically
- downloads and saves matching PDFs

## Prerequisites

This repository is not an official paper database and does not guarantee permanent compatibility with every site structure. It depends on the current availability of target websites and endpoints.

Before using it, you should have:

1. a working Python environment
2. internet access to the target conference websites or APIs
3. a clear list of target conferences, years, and keywords
4. a local download directory

## How To Use It

A typical workflow looks like this:

1. define `targets` in `HarvestConfig`
2. define your keyword list
3. set the local download directory
4. run `harvest_papers`
5. let the script harvest, filter, and download matching PDFs

It is useful for:

- fast topic scouting across major conferences
- early-stage survey material collection
- tracking new papers in one topic area
- yearly keyword-based paper screening

## How The Project Works

The current design has three main layers:

- source layer
  - uses different harvesting logic for different sources such as ACL Anthology, OpenReview, and PMLR
- filtering layer
  - matches titles against keyword rules
- download layer
  - downloads matching PDFs and stores them in keyword-based folders

The value is not just downloading PDFs, but connecting discovery, filtering, and local organization into one automation flow.

## What Needs To Be Configured

At minimum, you should define:

- `targets`
  - for example `{\"acl\": [\"2025\"], \"iclr\": [\"2025\"]}`
- `keywords`
  - the topic keywords you care about
- `base_download_dir`
  - the local output directory
- `request_delay_seconds`
  - delay between requests
- `timeout_seconds`
  - request timeout settings

## How It Helps Others

- helps researchers accelerate first-pass literature collection
- helps survey writers reduce manual downloading work
- helps teams organize papers under shared keyword folders
- helps topic tracking become more automated

## What Is Already Included In This Repo

- `confpaper_harvester/config.py`
  - harvesting configuration model
- `confpaper_harvester/harvester.py`
  - harvesting, filtering, and downloading logic
- `examples/run_harvester.py`
  - minimal usage example

## Good Technical Highlights

- multi-source proceedings scraping
- academic paper filtering automation
- keyword-driven PDF archiving
- lightweight literature search workflow automation

## Quick Start

```bash
pip install -r requirements.txt
python examples/run_harvester.py
```
