from utils import utc_now_iso
import pandas as pd
import streamlit as st
import psutil
from config import LAB_DIR, EVENT_LOG, WINDOW_SECONDS, BASELINE_EVENT_THRESHOLD
from event_collector import EventCollector
from simulator import run_scenario
from features import group_into_windows, extract_window_features
from detector import RansomDetector
from response import simulate_response
from evaluation import run_evaluation

st.set_page_config(page_title="RansomWatch", page_icon="🛡️", layout="wide")
st.title("🛡️ RansomWatch")
st.caption("Local behavioral detection lab · Safe dummy-file simulations only")

if "collector" not in st.session_state:
    st.session_state.collector = EventCollector(LAB_DIR, EVENT_LOG)
if "detector" not in st.session_state:
    st.session_state.detector = RansomDetector(BASELINE_EVENT_THRESHOLD)
if "last_events" not in st.session_state:
    st.session_state.last_events = []
if "last_results" not in st.session_state:
    st.session_state.last_results = []
collector = st.session_state.collector
detector = st.session_state.detector

with st.sidebar:
    st.header("Lab controls")
    scenario = st.selectbox("Scenario", ["Legitimate backup", "Mass-change simulation"])
    count = st.slider("Dummy files", 10, 100, 30 if scenario == "Legitimate backup" else 45)
    if st.button("▶ Generate scenario", type="primary", use_container_width=True):
        collector.start()
        st.session_state.live = False
        events, elapsed = run_scenario(scenario, collector, count)
        st.session_state.last_events = events
        st.session_state.last_results = []
        st.session_state.scenario_elapsed = elapsed
        st.session_state.scenario_name = scenario
        st.session_state.pending_run = True
        st.session_state.alert_time = None
        st.session_state.record_run = True
        st.session_state.run_size = count
    st.divider()
    if st.button("Start live monitoring", use_container_width=True):
        collector.start()
        collector.clear_memory()
        st.session_state.live = True
        st.success("Watching only lab_data/")
    if st.session_state.get("live"):
        st.button("Refresh live events")
        st.session_state.last_events = collector.snapshot()
        st.session_state.scenario_name = "Live monitoring"
    if st.button("Stop live monitoring", use_container_width=True):
        collector.stop()
        st.session_state.live = False
        st.info("Monitoring stopped.")
    st.caption("Scope: project/lab_data/ only. No real user files are touched.")

tab1, tab2, tab3 = st.tabs(["Dashboard", "Evaluation", "About"])

with tab1:
    events = st.session_state.last_events
    groups = group_into_windows(events, WINDOW_SECONDS)
    results = []
    for group in groups:
        feat = extract_window_features(group)
        result = detector.score(feat)
        if result["alert"] and st.session_state.get("pending_run"):
            st.session_state.alert_time = utc_now_iso()
            st.session_state.pending_run = False
        results.append((group, feat, result))
    st.session_state.last_results = results

    total = len(events)
    alerts = sum(1 for _, _, r in results if r["alert"])
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Collected events", total)
    c2.metric("Windows analyzed", len(groups))
    c3.metric("Suspicious windows", alerts)
    c4.metric("CPU usage", f"{psutil.cpu_percent(interval=None):.0f}%")

    st.caption(f"App RAM: {psutil.Process().memory_info().rss / 2**20:.1f} MiB · CPU is system-wide")
    if events:
        st.subheader(f"Latest run: {st.session_state.get('scenario_name', 'Live monitoring')}")
        live = st.session_state.scenario_name == "Live monitoring"
        if not live:
            st.write(f"Scenario generation time: **{st.session_state.scenario_elapsed:.2f} s**")
        first_alert = next((i for i, (_, _, r) in enumerate(results) if r["alert"]), None)
        if first_alert is not None:
            st.error("Suspicious behavior detected")
            stamp = utc_now_iso() if live else st.session_state.alert_time
            delay = (pd.Timestamp(stamp) - pd.Timestamp(events[0]["timestamp"])).total_seconds()
            st.write("Scored at (UTC)", stamp)
            st.metric("First event to batch alert (includes collection wait)", f"{delay:.2f} s")
            evidence, features, detection = results[first_alert]
            st.write(f"**Score:** {detection['score']:.2f} · {detection['reason']}")
            st.write("**Evidence features**")
            st.json(features)
            st.write("**Supporting events**")
            st.dataframe(pd.DataFrame(evidence), use_container_width=True)
            if st.button("Simulate response (non-destructive)"):
                action = simulate_response(detection, len(evidence))
                st.success(f"Response recorded: {action['status']}. No process or file was changed.")
                st.json(action)
        else:
            st.success("No suspicious behavior detected.")
        if not live and st.session_state.get("record_run"):
            st.session_state.setdefault("history", []).append({
                "Scenario": st.session_state.scenario_name, "Files": st.session_state.run_size,
                "Events": total, "Alert": bool(alerts),
                "False positive": bool(alerts) and st.session_state.scenario_name == "Legitimate backup",
                "Batch delay (s)": round(delay, 3) if alerts else None})
            st.session_state.record_run = False
        summary = []
        for idx, (_, feat, det) in enumerate(results, start=1):
            summary.append({"Window": idx, "Events": feat["total_events"],
                "Renames": feat["renamed"], "Extension changes": feat["extension_changes"],
                "RF flag": det["random_forest_flag"], "IF score": det["isolation_score"],
                "Baseline": det["baseline_flag"], "Isolation Forest": det["isolation_flag"],
                "RF probability": det["random_forest_probability"], "Alert": det["alert"],
                "Score": det["score"]})
        st.caption(f"Baseline ≥ {detector.event_threshold} modifications + renames per 5 s · "
                   f"Isolation score < {detector.iso_limit:.4f} · RF probability ≥ {detector.rf_limit:.2f}. "
                   "Alert requires RF plus at least one other detector. Score = RF probability.")
        st.subheader("Window-by-window detector output")
        st.dataframe(pd.DataFrame(summary), use_container_width=True)
        st.subheader("Event timeline")
        st.dataframe(pd.DataFrame(events), use_container_width=True)
    else:
        st.info("Generate a safe scenario from the sidebar, or start monitoring and create harmless test files in lab_data/.")

with tab2:
    if st.session_state.get("history"):
        st.subheader("Watchdog runs this session")
        st.dataframe(pd.DataFrame(st.session_state.history))
    st.subheader("Synthetic model evaluation")
    st.write("This repeatable test set is generated in memory; it does not use real ransomware samples.")
    if st.button("Run evaluation"):
        metrics, matrix, breakdown = run_evaluation(detector=detector)
        st.session_state.breakdown = breakdown
        st.session_state.eval_metrics = metrics
        st.session_state.eval_matrix = matrix
    if "eval_metrics" in st.session_state:
        a, b, c, d = st.columns(4)
        a.metric("Precision", f"{st.session_state.eval_metrics['Precision']:.3f}")
        b.metric("Recall", f"{st.session_state.eval_metrics['Recall']:.3f}")
        c.metric("F1", f"{st.session_state.eval_metrics['F1']:.3f}")
        d.metric("False-positive rate", f"{st.session_state.eval_metrics['False-positive rate']:.3f}")
        st.dataframe(pd.DataFrame([st.session_state.eval_metrics]).T.rename(columns={0:"Value"}))
        st.write("Flagged windows per detector and combined false positives")
        st.dataframe(st.session_state.breakdown)
        st.write("Confusion matrix")
        st.dataframe(st.session_state.eval_matrix)
    st.caption("Metrics describe synthetic feature distributions, not real-world ransomware efficacy.")

with tab3:
    st.subheader("Architecture")
    st.markdown("""
    1. **Collection:** watchdog records create, modify and rename events.
    2. **Windowing:** events are grouped into 5-second windows.
    3. **Features:** event counts, unique paths, rename ratio and extension diversity.
    4. **Detection:** threshold baseline + Isolation Forest + Random Forest.
    5. **Decision:** an alert requires Random Forest plus the baseline or Isolation Forest.
    6. **Response simulation:** logs analyst-notification and evidence-preservation
       recommendations only. No automatic blocking or file changes.
    """)
    st.warning("Educational prototype. Synthetic training data and simplified features; not an endpoint security product.")
    st.code(f"Monitored directory: {LAB_DIR}\nEvent log: {EVENT_LOG}")
