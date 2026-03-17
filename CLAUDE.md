# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This repository contains a SQL seed file for a **yacht evaluation checklist database**. It is a data file, not an application — no build system, tests, or runtime environment are defined here.

## Database Schema

The SQL file (`yacht evaluator.sql`) defines and populates a single table:

- **Table name in CREATE:** `items`
- **Table name in INSERT:** `yacht_evaluator` (note the mismatch — this is a bug in the file)
- **Columns:** `Item_Number` (INT), `Item` (VARCHAR(255) CHARACTER SET utf8)

Item numbers are spaced in increments of 5 to allow inserting new items between existing ones without renumbering.

## Checklist Category Structure

Items are grouped by number ranges into logical sections:

| Range | Category |
|-------|----------|
| 90–305 | General (seller info, dimensions, hardware, fit/finish) |
| 310–505 | Engines & Transmission |
| 510–905 | Safety, Hull, Propulsion, Bilge |
| 910–1045 | Electrical (gen set, batteries, inverter, shore power) |
| 1050–1320 | Fresh water, heads, appliances, HVAC |
| 1325–1525 | Navigation & Upper Helm |
| 1530–1570 | Lower Helm / Pilothouse |
| 1575–1935 | Living spaces (aft deck, salon, galley, staterooms) |

## Known Issue

The `CREATE TABLE` statement names the table `items`, but the `INSERT INTO` statement targets `yacht_evaluator`. These need to be reconciled when deploying.
