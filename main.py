# main.py
from db_setup import setup_db
from doctor_module import doctor_menu
from patient_module import patient_menu
from appointment_module import appointment_menu
from calendar_view import display_calendar
from rich.console import Console
from report_module import generate_report
console = Console()

# main.py
"""
Launcher: ensures DB init if present and runs frontend_tk.run_app().
"""
import os, sys, traceback
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

def try_call_create_tables():
    names = ("database", "db_setup", "dbhelper")
    fnames = ("create_tables", "setup_db", "init_db", "initialize_db", "create_db")
    for modname in names:
        try:
            mod = __import__(modname)
        except Exception:
            continue
        for fname in fnames:
            if hasattr(mod, fname):
                try:
                    fn = getattr(mod, fname)
                    print(f"[main] Calling {modname}.{fname}() to ensure DB schema...")
                    fn()
                    return True
                except Exception as e:
                    print(f"[main] Warning: calling {modname}.{fname} raised an exception:\n{e}")
    return False

def check_required_packages():
    missing = []
    try:
        import customtkinter
    except Exception:
        missing.append("customtkinter")
    try:
        from PIL import Image
    except Exception:
        missing.append("pillow")
    try:
        import psutil
    except Exception:
        missing.append("psutil")
    return missing

def show_missing_and_exit(missing):
    print("\nMissing packages:", ", ".join(missing))
    print("Install with: python -m pip install " + " ".join(missing))
    sys.exit(1)

def launch_frontend():
    try:
        import frontend_tk
    except Exception as e:
        print("Error importing frontend_tk.py. Ensure file exists and has no syntax errors.")
        traceback.print_exc()
        sys.exit(1)
    if hasattr(frontend_tk, "run_app"):
        try:
            frontend_tk.run_app()
        except Exception:
            traceback.print_exc()
            sys.exit(1)
    else:
        print("frontend_tk.run_app() not found.")
        sys.exit(1)

def main():
    os.chdir(HERE)
    try_call_create_tables()
    missing = check_required_packages()
    if missing:
        show_missing_and_exit(missing)
    launch_frontend()

if __name__ == "__main__":
    main()
