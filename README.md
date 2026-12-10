# BitTrace: Bitcoin Transaction Forensics and Investigation System

BitTrace is a Python-based Bitcoin transaction forensics and investigation system designed to analyse Bitcoin addresses, explore transaction relationships, detect potentially suspicious transaction patterns, and present investigation findings through an interactive dashboard.

---

## Table of Contents

- [Overview](#overview)
- [Objectives](#objectives)
- [Features](#features)
- [Project Report](#project-report)
- [Technology Stack](#technology-stack)
- [Screenshots](#screenshots)
- [Project Structure](#project-structure)
- [System Requirements](#system-requirements)
- [Installation and Setup](#installation-and-setup)
- [How to Use BitTrace](#how-to-use-bittrace)
- [Testing](#testing)
- [Limitations](#limitations)
- [Future Scope](#future-scope)
- [Developer](#developer)
- [Disclaimer](#disclaimer)

---

## Overview

BitTrace brings multiple blockchain investigation features together in one application. Users can initiate investigations, explore transaction graphs, review transaction activity over time, examine statistical summaries, and ask investigation-related questions through an AI assistant.

The project demonstrates how blockchain data analysis, transaction visualisation, and analytical techniques can support Bitcoin investigations.

## Objectives

The main objectives of BitTrace are to:

- Investigate Bitcoin addresses and analyse related transaction activity.
- Visualise relationships between Bitcoin addresses and transactions.
- Identify transaction patterns that may require further investigation.
- Group potentially related Bitcoin addresses using analytical methods.
- Calculate and display address risk scores with supporting findings.
- Match addresses against the bundled threat-intelligence lists and infer possible entity types from transaction behaviour.
- Present transaction activity through graphs, timelines, and statistical summaries.
- Maintain a history of investigations where supported by the application.
- Generate PDF reports containing investigation findings.
- Provide an AI assistant to help interpret investigation results.

## Features

### 1. Bitcoin Investigation

The Investigation module allows users to enter a Bitcoin address and initiate an investigation.

Users can configure the maximum number of transaction hops to analyse and add optional investigation notes. The application processes available data and presents the resulting findings.

### 2. Transaction Graph Explorer

The Graph Explorer provides a visual representation of relationships between Bitcoin addresses and transaction flows.

It helps users explore connections within the investigated transaction graph, search for addresses, and inspect available address details.

### 3. Address Clustering

Address clustering analyses transaction relationships to identify groups of addresses that may be associated with the same wallet or entity.

> **Note:** Clustering results are analytical estimates and do not independently prove common ownership.

### 4. Transaction Pattern Detection

BitTrace supports the analysis of transaction patterns that may be relevant during blockchain investigations, including:

- Fan-in patterns
- Fan-out patterns
- Peel chains
- CoinJoin-like transaction patterns
- Circular transaction flows

These patterns can help investigators identify transaction structures that deserve closer examination.

> **Note:** A detected pattern alone does not establish illegal activity.

### 5. Transaction Timeline

The Timeline module presents available transaction activity over time.

It provides a view of incoming, outgoing, and related transactions, helping users understand the sequence and distribution of transaction activity.

### 6. Investigation History

The History module allows users to review previously recorded investigations supported by the application.

This helps users revisit earlier investigation results.

### 7. Statistics Dashboard

The Statistics module presents aggregated information from available investigations.

Depending on the available data, it can display investigation counts, scored addresses, risk distributions, and detected transaction patterns.

### 8. AI Investigation Assistant

The AI Assistant provides an interface for asking questions about an investigation in natural language.

The application integrates with Ollama for local language-model processing. The assistant can help explain transaction flows, summarise findings, and answer questions using available investigation information.

> **Note:** AI-generated interpretations should be checked against the recorded investigation data.

### 9. Forensic Report Generation

BitTrace includes investigation export and PDF report-generation functionality for presenting available investigation information in structured formats.

The application supports exporting investigation findings as:

- **PDF** reports for documentation and review.
- **JSON** files containing machine-readable investigation results.
- **CSV** files containing address risk-score information.
- **PNG** images of the transaction graph.

## Project Report

The complete project report provides further details about BitTrace, including its objectives, methodology, system design, implementation, and features.

[View the BitTrace Project Report (PDF)](docs/BitTrace__Bitcoin_Transaction_Forensics_and_Investigation_System__.pdf)

## Technology Stack

| Technology | Purpose |
| --- | --- |
| Python | Main programming language |
| Streamlit | Web-based application interface |
| SQLite | Local database storage |
| Requests | Communication with blockchain data APIs |
| Blockstream Esplora API | Primary source for Bitcoin blockchain data |
| mempool.space Esplora API | Fallback source for blockchain data |
| NetworkX | Transaction graph construction and analysis |
| python-louvain | Community detection in transaction graphs |
| NumPy and SciPy | Numerical and analytical operations |
| Pandas | Data handling and statistical summaries |
| Plotly and Matplotlib | Interactive charts and graph visualisation |
| ReportLab | PDF report generation |
| Ollama | Local AI model integration |

The exact dependencies are specified in the project's `requirements.txt`. The AI Assistant uses Ollama locally and retrieves relevant investigation information through the project's RAG functionality.

## Screenshots

The following screenshots show the main modules of the BitTrace application.

<table>
  <tr>
    <th>Home Page</th>
    <th>Investigation Workspace</th>
  </tr>
  <tr>
    <td><img src="docs/screenshots/01-home.png" alt="BitTrace Home Page" width="420"></td>
    <td><img src="docs/screenshots/02-investigation.png" alt="Investigation Workspace" width="420"></td>
  </tr>
  <tr>
    <th>Graph Explorer</th>
    <th>Transaction Timeline</th>
  </tr>
  <tr>
    <td><img src="docs/screenshots/03-graph-explorer.png" alt="Graph Explorer" width="420"></td>
    <td><img src="docs/screenshots/04-timeline.png" alt="Transaction Timeline" width="420"></td>
  </tr>
  <tr>
    <th>Statistics Dashboard</th>
    <th>AI Investigation Assistant</th>
  </tr>
  <tr>
    <td><img src="docs/screenshots/05-statistics.png" alt="Statistics Dashboard" width="420"></td>
    <td><img src="docs/screenshots/06-ai-assistant.png" alt="AI Investigation Assistant" width="420"></td>
  </tr>
</table>

## Project Structure

The following structure represents the main directories and files of the project. Some internal files are omitted for readability.

```text
bittrace/
├── .streamlit/
├── ai/
│   ├── assistant.py
│   ├── investigation_context.py
│   ├── ollama_client.py
│   └── rag_engine.py
├── app/
│   ├── Home.py
│   └── pages/
│       ├── 1_Investigate.py
│       ├── 2_Graph_Explorer.py
│       ├── 3_Timeline.py
│       ├── 4_History.py
│       ├── 5_Statistics.py
│       └── 6_AI_Assistant.py
├── assets/
│   └── bittrace.png
├── core/
│   ├── clustering.py
│   ├── dashboard_data.py
│   ├── data_fetcher.py
│   ├── demo_data.py
│   ├── entity_attribution.py
│   ├── graph_analytics.py
│   ├── graph_builder.py
│   ├── graph_view.py
│   ├── pattern_detector.py
│   ├── pipeline.py
│   ├── report_generator.py
│   ├── risk_engine.py
│   ├── threat_intel.py
│   └── validation.py
├── data/
│   ├── threat_intel/
│   │   ├── DarknetMarket.json
│   │   ├── OFAC_SDN.json
│   │   └── WannaCry.json
│   ├── bittrace.db
│   └── threat_intel_README.txt
├── db/
│   ├── database.py
│   └── schema.sql
├── docs/
│   ├── BitTrace__Bitcoin_Transaction_Forensics_and_Investigation_System__.pdf
│   └── screenshots/
├── reports/
├── tests/
├── config.py
├── requirements.txt
├── ui_theme.py
├── run_bittrace.bat
└── run_bittrace_lan.bat
```

The project also includes launcher scripts, configuration files, and additional modules that support its functionality.

## System Requirements

The general requirements for running BitTrace are:

- Windows or another operating system supported by the project's dependencies.
- A compatible Python version.
- The required Python packages.
- Internet access when live blockchain data retrieval requires it.
- Ollama and the configured model (`qwen3:8b` by default) if the AI Assistant is enabled.

Check the project's dependencies and configuration for the exact Python version and setup requirements.

## Installation and Setup

### 1. Clone the Repository

Open a terminal and run:

```bash
git clone https://github.com/dipangshu-dey/-BitTrace.git
cd -BitTrace/bittrace
```

The repository contains the project in the `bittrace` directory. If the repository name or folder structure has changed, use the current repository URL and actual project directory.

### 2. Create a Virtual Environment

A virtual environment keeps the project's Python packages separate from other Python installations.

For Windows PowerShell, run:

```powershell
py -3.10 -m venv venv
```

Use the Python version required by the project's dependencies if it differs from Python 3.10.

### 3. Install Dependencies

Install the project's required packages:

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

If installation fails, check your internet connection, Python version, and package compatibility.

### 4. Start the Application

Run the following command from the project directory:

```powershell
.\venv\Scripts\python.exe -m streamlit run app\Home.py
```

### 5. Open BitTrace

After starting the application, Streamlit displays a local address in the terminal. Open that address in your browser to access BitTrace.

On Windows, you can also start the application using `run_bittrace.bat` after creating the virtual environment and installing the dependencies. The `run_bittrace_lan.bat` launcher starts Streamlit so it can be accessed from other devices on the local network; use it only on a trusted network.

### Data Sources

BitTrace retrieves live Bitcoin transaction data from the Blockstream Esplora API and can fall back to the mempool.space Esplora API if the primary source is unavailable.

The application also provides an optional demo mode that uses synthetic transactions for repeatable demonstrations and offline testing; demo results are clearly identified and are not live blockchain data. The AI Assistant requires Ollama and the configured local model.

## How to Use BitTrace

1. Start the BitTrace application.
2. Open the **Investigate** page from the sidebar.
3. Enter a Bitcoin address, or enable the built-in demo-data option to use synthetic transactions.
4. Select the investigation depth and provide optional notes.
5. Run the investigation.
6. Review the available investigation findings.
7. Open **Graph Explorer** to examine address relationships.
8. Open **Timeline** to review transaction activity over time.
9. Use **History** to revisit previously recorded investigations.
10. Review the **Statistics** dashboard for aggregate results.
11. Open **AI Assistant** to ask questions about an investigation, if the local AI service is available.
12. Generate a PDF report when the report-generation functionality is available.

The information displayed depends on the selected address, the data retrieved, and the application's configuration.

## Testing

The project includes tests for several components, including:

- Bitcoin address validation
- Blockchain data retrieval and error handling
- Transaction processing
- Address clustering
- Transaction pattern detection
- Risk-score calculation
- Graph generation
- Investigation history
- PDF report generation
- AI Assistant integration

> **Note:** Only tests that have actually been executed should be reported as passed. The presence of a test file does not, by itself, confirm that the application has passed the tests.

## Limitations

BitTrace has several limitations that should be considered when interpreting investigation results:

- Address clustering may identify potential relationships but cannot independently confirm wallet ownership.
- Transaction patterns may have legitimate explanations and should not automatically be considered evidence of criminal activity.
- Live blockchain data retrieval may depend on external services and network availability.
- Risk scores depend on the application's analytical rules and available information.
- AI-generated explanations may be inaccurate and should be verified against the underlying data.
- Identifying the real-world person or organisation controlling a Bitcoin address requires additional evidence.
- The completeness of an investigation depends on the data sources and analysis available to the application.

## Future Scope

Potential areas for future development include:

- Integration with additional blockchain data sources.
- Improvements to transaction graph exploration.
- Enhanced transaction pattern analysis.
- Additional investigation and reporting options.
- Improved error handling and automated testing.
- Expanded threat-intelligence integration.
- Further improvements to AI-assisted investigation workflows.

These are possible future enhancements and should not be interpreted as features that are already implemented.

## Developer

**Dipangshu Dey**
MSc Cyber Security
National Forensic Sciences University (NFSU)

- GitHub: [dipangshu-dey](https://github.com/dipangshu-dey)
- LinkedIn: [Dipangshu Dey](https://www.linkedin.com/in/dipangshu-dey-251a80264/)

## Disclaimer

BitTrace is an educational blockchain analysis and cybersecurity project intended to support the examination and visualisation of Bitcoin transaction activity.

Investigation results are analytical outputs and should not be treated as conclusive proof of criminal activity or definitive identification of a Bitcoin address owner.