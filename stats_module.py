# stats_module.py
"""
Statistics / Visualization module for OrthoCare frontend.

Provides show_stats(parent) which opens a window with controls to:
 - choose metric (Problem vs Gender, Problem vs Age bins, Patients by Gender, Appointments per Doctor)
 - choose chart type (Bar or Pie)
 - generate an embedded matplotlib chart

Dependencies: matplotlib, pandas (pandas optional - plain sqlite fallback implemented)
"""

import os
import sqlite3
import math
from datetime import datetime
import tkinter as tk
import traceback

# matplotlib (embedding)
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# pandas is optional, we prefer it for convenience; fallback implemented
try:
    import pandas as pd
except Exception:
    pd = None

HERE = os.path.dirname(os.path.abspath(__file__))
DB_FILE = os.path.join(HERE, "hospital.db")

# ---------- DB helpers ----------
def _connect():
    return sqlite3.connect(DB_FILE)

def _load_dataframe(sql, params=None):
    """Return pandas.DataFrame if pandas available, else return list of dicts"""
    if pd is None:
        conn = _connect()
        cur = conn.cursor()
        cur.execute(sql) if not params else cur.execute(sql, params)
        cols = [d[0] for d in cur.description]
        rows = cur.fetchall()
        conn.close()
        return [dict(zip(cols, r)) for r in rows]
    else:
        conn = _connect()
        df = pd.read_sql_query(sql, conn, params=params if params else None)
        conn.close()
        return df

# ---------- Data preparation helpers ----------
def _appointments_with_patient_info():
    """
    Return table of appointments joined to patients:
    columns: appointment_date, appointment_time, patient_id, patient_name, doctor_id, doctor_name, age, gender, problem
    """
    sql = """
    SELECT a.id AS appt_id,
           a.appointment_date,
           a.appointment_time,
           a.patient_id,
           a.patient_name,
           a.doctor_id,
           a.doctor_name,
           p.age AS age,
           COALESCE(p.gender, '') AS gender,
           COALESCE(p.problem, '') AS problem
    FROM appointments a
    LEFT JOIN patients p ON a.patient_id = p.id
    """
    return _load_dataframe(sql)

def _patients_table():
    sql = "SELECT id, name, age, COALESCE(gender,'') AS gender, COALESCE(problem,'') AS problem FROM patients"
    return _load_dataframe(sql)

# ---------- plotting helpers ----------
def _create_figure():
    fig = Figure(figsize=(6.5, 4.2), dpi=100)
    return fig

def _plot_bar(ax, labels, values, title):
    ax.clear()
    ax.set_title(title)
    ax.bar(labels, values)
    ax.set_xticklabels(labels, rotation=30, ha='right')

def _plot_pie(ax, labels, values, title):
    ax.clear()
    ax.set_title(title)
    ax.pie(values, labels=labels, autopct='%1.1f%%')

# ---------- logic for metrics ----------
def compute_problem_vs_gender():
    """Count how many appointments (or patients) per problem broken down by gender.
       Output: labels (problems), values (counts)
    """
    df = _appointments_with_patient_info()
    # if pandas DataFrame
    if hasattr(df, "groupby"):
        # ignore empty problems
        df = df[df["problem"].astype(str).str.strip() != ""]
        gb = df.groupby(["problem", "gender"]).size().reset_index(name="count")
        # produce aggregated data: combine genders into problem label (problem (M/F/Oth))? We'll sum counts per problem
        agg = gb.groupby("problem")["count"].sum().sort_values(ascending=False)
        labels = list(agg.index.astype(str))
        values = list(agg.values)
        return labels, values
    else:
        # list of dicts fallback
        rows = [r for r in df if str(r.get("problem","")).strip() != ""]
        counts = {}
        for r in rows:
            p = r.get("problem","") or "Unknown"
            counts[p] = counts.get(p, 0) + 1
        items = sorted(counts.items(), key=lambda x: -x[1])
        labels = [i[0] for i in items]
        values = [i[1] for i in items]
        return labels, values

def compute_problem_vs_agebins(bin_size=10):
    """Group patients (from appointments) by problem and age bins, then sum counts per problem.
       We'll create bins (0-9,10-19,...).
    """
    df = _appointments_with_patient_info()
    if hasattr(df, "assign"):
        df = df[df["problem"].astype(str).str.strip() != ""]
        df["age_filled"] = pd.to_numeric(df["age"], errors="coerce").fillna(0).astype(int)
        # create age bin label
        df["agebin"] = (df["age_filled"] // bin_size) * bin_size
        agg = df.groupby(["problem", "agebin"]).size().reset_index(name="count")
        # Sum counts per problem (so it's comparable)
        agg2 = agg.groupby("problem")["count"].sum().sort_values(ascending=False)
        labels = list(agg2.index.astype(str))
        values = list(agg2.values)
        return labels, values
    else:
        rows = [r for r in df if str(r.get("problem","")).strip() != ""]
        counts = {}
        for r in rows:
            p = r.get("problem","") or "Unknown"
            counts[p] = counts.get(p, 0) + 1
        items = sorted(counts.items(), key=lambda x: -x[1])
        labels = [i[0] for i in items]; values = [i[1] for i in items]
        return labels, values

def compute_patients_by_gender():
    df = _patients_table()
    if hasattr(df, "groupby"):
        df2 = df.copy()
        df2["gender"] = df2["gender"].astype(str).str.strip().replace("", "Unknown")
        agg = df2.groupby("gender").size()
        labels = list(agg.index.astype(str)); values = list(agg.values)
        return labels, values
    else:
        counts={}
        for r in df:
            g = (r.get("gender") or "").strip() or "Unknown"
            counts[g] = counts.get(g,0)+1
        items=sorted(counts.items(), key=lambda x:-x[1])
        labels=[i[0] for i in items]; values=[i[1] for i in items]
        return labels, values

def compute_appointments_per_doctor():
    df = _load_dataframe("SELECT doctor_name FROM appointments WHERE doctor_name IS NOT NULL")
    if hasattr(df, "groupby"):
        df2 = df.copy()
        df2["doctor_name"] = df2["doctor_name"].astype(str).str.strip().replace("", "Unknown")
        agg = df2.groupby("doctor_name").size().sort_values(ascending=False)
        labels = list(agg.index.astype(str)); values = list(agg.values)
        return labels, values
    else:
        counts={}
        for r in df:
            name = r.get("doctor_name") or "Unknown"
            counts[name] = counts.get(name,0)+1
        items = sorted(counts.items(), key=lambda x:-x[1])
        labels=[i[0] for i in items]; values=[i[1] for i in items]
        return labels, values

# mapping of metric names to compute function
_METRICS = {
    "Problem (by count)": compute_problem_vs_gender,
    "Problem (by age groups)": compute_problem_vs_agebins,
    "Patients by Gender": compute_patients_by_gender,
    "Appointments per Doctor": compute_appointments_per_doctor
}

# ---------- Tk UI (embedding matplotlib) ----------
def show_stats(parent):
    """
    parent: any tkinter or customtkinter window (we'll create a tk.Toplevel)
    """
    try:
        top = tk.Toplevel(parent)
        top.title("Statistics & Charts")
        top.geometry("900x620")
        # Controls frame
        ctrl = tk.Frame(top)
        ctrl.pack(side="top", fill="x", padx=8, pady=8)

        tk.Label(ctrl, text="Metric:").pack(side="left", padx=(6,4))
        metric_var = tk.StringVar(value=list(_METRICS.keys())[0])
        metric_menu = tk.OptionMenu(ctrl, metric_var, *list(_METRICS.keys()))
        metric_menu.pack(side="left", padx=6)

        tk.Label(ctrl, text="Chart Type:").pack(side="left", padx=(12,4))
        chart_var = tk.StringVar(value="Bar")
        chart_menu = tk.OptionMenu(ctrl, chart_var, "Bar", "Pie")
        chart_menu.pack(side="left", padx=6)

        tk.Label(ctrl, text="Age bin size (for age metric):").pack(side="left", padx=(12,4))
        bin_entry = tk.Entry(ctrl, width=4)
        bin_entry.insert(0, "10")
        bin_entry.pack(side="left", padx=4)

        status = tk.Label(top, text="", anchor="w")
        status.pack(side="bottom", fill="x", padx=8, pady=(0,6))

        # Matplotlib figure area
        fig = _create_figure()
        canvas = FigureCanvasTkAgg(fig, master=top)
        canvas_widget = canvas.get_tk_widget()
        canvas_widget.pack(fill="both", expand=True, padx=8, pady=8)

        def on_generate():
            try:
                status.config(text="Generating...")
                top.update_idletasks()
                metric = metric_var.get()
                chart_type = chart_var.get()
                bin_size = 10
                try:
                    bin_size = int(bin_entry.get().strip())
                    if bin_size <= 0: bin_size = 10
                except Exception:
                    bin_size = 10

                compute_fn = _METRICS.get(metric)
                if compute_fn is None:
                    status.config(text="Unknown metric")
                    return

                # if metric needs bin size, call accordingly
                if metric == "Problem (by age groups)":
                    labels, values = compute_fn(bin_size)
                else:
                    labels, values = compute_fn()

                ax = fig.subplots()
                ax.clear()
                if not labels or sum(values) == 0:
                    ax.text(0.5, 0.5, "No data available", ha="center", va="center")
                    fig.suptitle(metric)
                    canvas.draw()
                    status.config(text="No data found for this metric.")
                    return

                # plot
                if chart_type == "Bar":
                    _plot_bar(ax, labels, values, metric)
                else:
                    _plot_pie(ax, labels, values, metric)
                canvas.draw()
                status.config(text=f"Plotted: {metric} ({chart_type})")
            except Exception as e:
                tb = traceback.format_exc()
                status.config(text="Error: " + str(e)[:120])
                ax = fig.subplots()
                ax.clear()
                ax.text(0.5, 0.5, "Error generating chart", ha="center", va="center")
                canvas.draw()

        gen_btn = tk.Button(ctrl, text="Generate", command=on_generate)
        gen_btn.pack(side="left", padx=12)

        def on_close():
            try:
                canvas.get_tk_widget().destroy()
            except Exception:
                pass
            top.destroy()

        top.protocol("WM_DELETE_WINDOW", on_close)
    except Exception as e:
        # fallback: show a simple error window
        err = tk.Toplevel(parent)
        tk.Label(err, text="Failed to open statistics window:\n" + str(e)).pack(padx=12, pady=12)
        tk.Button(err, text="OK", command=err.destroy).pack(pady=6)
