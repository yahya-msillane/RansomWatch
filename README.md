# RansomWatch — local behavioral ransomware-simulation detector

RansomWatch is a **safe, local academic demonstrator**. It watches only a dedicated
laboratory folder, converts file-system events into time-window features, scores
windows with a threshold baseline, Isolation Forest and Random Forest, and displays
alerts in Streamlit.

It does not contain ransomware, encrypt files, delete files, or touch folders outside
`lab_data/`. The "mass-change" scenario only creates/renames harmless dummy text files.
The response simulation writes a recommendation to the dashboard/log; it does not
kill processes or alter files.

## 1. Requirements

- Python 3.10–3.12 recommended
- Linux, macOS or Windows
- Internet access once, to install Python packages

## 2. Install (Linux Mint / Ubuntu)

Open a terminal in the extracted `RansomWatch` folder:

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

On Windows PowerShell, create/activate the environment with:
```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 3. Start the dashboard

```bash
source .venv/bin/activate
streamlit run app.py
```

Open the local URL Streamlit prints (normally http://localhost:8501).

## 4. Run the demo

1. Open the sidebar.
2. Choose **Legitimate backup** and click **Generate scenario**.
3. Review event count, detection delay, score, and the event evidence.
4. Repeat with **Mass-change simulation**.
5. Compare false positives and detection behavior in the Evaluation tab.

Both scenarios use fake files under `lab_data/`. The mass-change simulation creates
many dummy files and renames them to `.simulated`; it never encrypts content.

## 5. Live monitoring (optional)

The dashboard starts a watchdog observer on `lab_data/` when you click **Start live
monitoring**. Create, modify, or rename harmless test files in that folder to see
events with Refresh live events. Stop monitoring before closing the app. Do not point the watcher at
your home directory, system folders, real user documents, or a production share.

## 6. Project structure

```text
RansomWatch/
├── app.py                 # Streamlit dashboard
├── config.py              # safe lab paths and detector settings
├── event_collector.py     # watchdog event collection
├── features.py            # time-window feature extraction
├── detector.py            # baseline + Isolation Forest + Random Forest
├── simulator.py           # benign scenarios using dummy files
├── response.py            # non-destructive sandbox response simulation
├── evaluation.py          # metrics and scenario comparison
├── utils.py               # helpers
├── requirements.txt
├── README.md
└── lab_data/              # created automatically; dummy files only
```

## 7. How the AI works

Each 5-second window is represented by numeric features:
- number of created, modified, and renamed files
- total events and unique paths
- ratio of rename events
- number of distinct file extensions
- renames changing any extension

**Baseline:** flags a window when modifications plus renames reach the configured threshold.

**Isolation Forest:** unsupervised anomaly detector trained on synthetic normal windows.
The cutoff is the second percentile of benign validation scores.

**Random Forest:** supervised classifier trained on generated normal and simulated
mass-change feature vectors. It returns a probability for the simulated suspicious
class. This is a teaching model, not a production ransomware classifier.

The three scores are shown separately. The combined alert is raised when Random Forest and at least one
other detector flag the window. The score is the RF probability.

## 8. Evaluation and interpretation

The Evaluation tab runs a reproducible synthetic test set and reports precision,
recall, F1, false-positive rate and a confusion matrix. The demo also reports elapsed
time from the first event to batch scoring, including the queue wait. Results depend on the
synthetic scenarios and should not be presented as real-world ransomware performance.

For a stronger report, explain:
- the difference between anomaly detection (Isolation Forest) and classification
  (Random Forest);
- why a legitimate backup may create many writes but few renames;
- why a mass-change simulation can be suspicious without proving ransomware;
- limitations: synthetic data, fixed window size, small feature set, no content
  inspection, and no process lineage.

## 9. Troubleshooting

- `ModuleNotFoundError`: activate `.venv`, then run `pip install -r requirements.txt`.
- Port busy: `streamlit run app.py --server.port 8502`.
- Watcher permission error: use the project folder under your home directory.
- To reset the demo: stop monitoring and delete only the generated contents of
  `lab_data/` (keep the folder). Each run uses a new folder and leaves previous runs untouched.

## 10. Reproduce the checks

Run `python test_lab.py` with the environment active. It uses a temporary folder
and watchdog. The Evaluation tab keeps generated runs in session memory.
The synthetic benchmark uses the same generator with separate seeds for training
(17), validation (18) and testing (2026). The RF threshold is selected starting
at 0.50 with a target of at most 1% benign validation flags. The modification
baseline stays fixed at 18 per five seconds. The test has 300 windows per class
of activity. Synthetic metrics measure this generator only. Short or split bursts
and changes without renaming may be missed. Legitimate bulk extension changes
can trigger alerts. Timing is batch latency, not continuous early detection.
Dummy files accumulate in lab_data/run_* and event logs in logs/.
