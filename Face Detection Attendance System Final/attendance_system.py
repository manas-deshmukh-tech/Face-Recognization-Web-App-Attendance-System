"""
Face Recognition Attendance System
====================================
Uses: opencv-python, face_recognition, numpy

Install dependencies:
    pip install face_recognition opencv-python numpy

Usage:
    1. Register faces:   python attendance_system.py --register "John Doe"
    2. Run attendance:   python attendance_system.py
    3. View records:     python attendance_system.py --report
"""

import cv2
import face_recognition
import numpy as np
import os
import json
import csv
import argparse
from datetime import datetime

# ── Config ────────────────────────────────────────────────────────────────────
FACES_DIR      = "known_faces"       # folder to store registered face images
ENCODINGS_FILE = "encodings.json"    # saved face encodings
ATTENDANCE_CSV = "attendance.csv"    # attendance log
TOLERANCE      = 0.50                # lower = stricter match (0.4–0.6 works well)
FRAME_SKIP     = 3                   # process every Nth frame (speed boost)
# ──────────────────────────────────────────────────────────────────────────────

os.makedirs(FACES_DIR, exist_ok=True)

BOLD  = "\033[1m"
GREEN = "\033[92m"
CYAN  = "\033[96m"
RED   = "\033[91m"
YELLOW= "\033[93m"
RESET = "\033[0m"
DIM   = "\033[2m"


def open_camera(device_index=0):
    """Open the webcam with a Windows-friendly backend fallback."""
    backends = [cv2.CAP_DSHOW, cv2.CAP_MSMF, cv2.CAP_ANY]
    for backend in backends:
        cap = cv2.VideoCapture(device_index, backend)
        if not cap.isOpened():
            cap.release()
            continue

        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

        # Warm up the camera and validate the first frame.
        for _ in range(3):
            ret, frame = cap.read()
            if not ret or frame is None or frame.size == 0:
                break
        else:
            return cap

        cap.release()

    # Last attempt with default backend if everything else fails.
    cap = cv2.VideoCapture(device_index)
    if cap.isOpened():
        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    return cap


def banner():
    print(f"""
{CYAN}{BOLD}╔══════════════════════════════════════════╗
║   Face Recognition Attendance System    ║
╚══════════════════════════════════════════╝{RESET}
""")

# ── Encoding helpers ──────────────────────────────────────────────────────────

def load_encodings():
    """Load saved face encodings from disk."""
    if not os.path.exists(ENCODINGS_FILE):
        return {}, {}
    with open(ENCODINGS_FILE, "r") as f:
        data = json.load(f)
    names     = data.get("names", [])
    encodings = [np.array(e) for e in data.get("encodings", [])]
    # Build dict: name -> list of encodings
    enc_dict = {}
    for n, e in zip(names, encodings):
        enc_dict.setdefault(n, []).append(e)
    return enc_dict, dict(zip(names, encodings))  # second unused, kept for compat

def save_encodings(enc_dict):
    """Persist face encodings to disk."""
    names, encodings = [], []
    for name, enc_list in enc_dict.items():
        for e in enc_list:
            names.append(name)
            encodings.append(e.tolist())
    with open(ENCODINGS_FILE, "w") as f:
        json.dump({"names": names, "encodings": encodings}, f)

# ── Registration ──────────────────────────────────────────────────────────────

def register_face(person_name: str, camera_index: int = 0):
    """Open webcam, capture N frames, encode the face, save."""
    banner()
    print(f"{BOLD}Registering:{RESET} {person_name}")
    print("  Press  [SPACE]  to capture  |  [Q]  to quit\n")

    cap = open_camera(camera_index)
    if not cap.isOpened():
        print(f"{RED}ERROR: Cannot open webcam.{RESET}")
        return

    enc_dict, _ = load_encodings()
    captures    = []
    needed      = 5          # capture 5 samples for robustness

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        locs = face_recognition.face_locations(rgb)

        # Draw boxes
        for (top, right, bottom, left) in locs:
            cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 120), 2)

        count_text = f"Captured: {len(captures)}/{needed}"
        cv2.putText(frame, count_text, (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 120), 2)
        cv2.imshow(f"Register – {person_name}  (SPACE=capture, Q=quit)", frame)

        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        if key == ord(' '):
            if len(locs) == 0:
                print(f"  {YELLOW}No face detected – move closer.{RESET}")
            elif len(locs) > 1:
                print(f"  {YELLOW}Multiple faces – only one person please.{RESET}")
            else:
                encs = face_recognition.face_encodings(rgb, locs)
                if encs:
                    captures.append(encs[0])
                    print(f"  {GREEN}✓ Captured {len(captures)}/{needed}{RESET}")
                    if len(captures) >= needed:
                        print(f"  {GREEN}All samples collected!{RESET}")
                        break

    cap.release()
    cv2.destroyAllWindows()

    if captures:
        enc_dict.setdefault(person_name, []).extend(captures)
        save_encodings(enc_dict)
        # Save one image for reference
        img_path = os.path.join(FACES_DIR, f"{person_name.replace(' ','_')}.jpg")
        print(f"\n{GREEN}{BOLD}Registered '{person_name}' with {len(captures)} samples.{RESET}")
        print(f"Encodings saved to {ENCODINGS_FILE}")
    else:
        print(f"{RED}No samples captured. Registration cancelled.{RESET}")

# ── Attendance logging ────────────────────────────────────────────────────────

def log_attendance(name: str, marked_today: set) -> bool:
    """Write one attendance record; return True if it's the first mark today."""
    today = datetime.now().strftime("%Y-%m-%d")
    if name in marked_today:
        return False
    marked_today.add(name)
    now = datetime.now().strftime("%H:%M:%S")
    file_exists = os.path.exists(ATTENDANCE_CSV)
    with open(ATTENDANCE_CSV, "a", newline="") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(["Name", "Date", "Time", "Status"])
        writer.writerow([name, today, now, "Present"])
    return True

# ── Live attendance ───────────────────────────────────────────────────────────

def run_attendance(camera_index: int = 0):
    banner()
    enc_dict, _ = load_encodings()
    if not enc_dict:
        print(f"{RED}No registered faces found.{RESET}")
        print(f"  Register someone first:  python {os.path.basename(__file__)} --register \"Name\"\n")
        return

    # Flatten for matching
    all_names     = []
    all_encodings = []
    for name, enc_list in enc_dict.items():
        for e in enc_list:
            all_names.append(name)
            all_encodings.append(e)

    print(f"{BOLD}Registered people ({len(enc_dict)}):{RESET} {', '.join(enc_dict.keys())}")
    print(f"{DIM}Press [Q] to stop.{RESET}\n")
    print(f"{'─'*50}")
    print(f"{'TIME':<10} {'NAME':<25} {'STATUS'}")
    print(f"{'─'*50}")

    cap          = open_camera(camera_index)
    marked_today = set()
    frame_count  = 0

    # Cache detections between frames
    last_names = []
    last_locs  = []

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        frame_count += 1
        small = cv2.resize(frame, (0, 0), fx=0.5, fy=0.5)
        rgb   = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)

        if frame_count % FRAME_SKIP == 0:
            locs  = face_recognition.face_locations(rgb)
            encs  = face_recognition.face_encodings(rgb, locs)

            last_locs  = [(t*2, r*2, b*2, l*2) for (t,r,b,l) in locs]
            last_names = []

            for enc in encs:
                distances = face_recognition.face_distance(all_encodings, enc)
                if len(distances) == 0:
                    last_names.append("Unknown")
                    continue
                best_idx  = np.argmin(distances)
                best_dist = distances[best_idx]
                name = all_names[best_idx] if best_dist <= TOLERANCE else "Unknown"
                last_names.append(name)

                if name != "Unknown":
                    newly_marked = log_attendance(name, marked_today)
                    if newly_marked:
                        now = datetime.now().strftime("%H:%M:%S")
                        print(f"{now:<10} {GREEN}{BOLD}{name:<25}{RESET} {GREEN}✓ Marked Present{RESET}")

        # Draw on full-res frame
        for (top, right, bottom, left), name in zip(last_locs, last_names):
            color = (0, 220, 100) if name != "Unknown" else (60, 60, 220)
            cv2.rectangle(frame, (left, top), (right, bottom), color, 2)
            label_bg_top = bottom + 2 if bottom + 30 < frame.shape[0] else top - 30
            cv2.rectangle(frame, (left, label_bg_top), (right, label_bg_top+28), color, -1)
            cv2.putText(frame, name, (left+6, label_bg_top+20),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 255, 255), 2)

        # Status overlay
        status = f"Marked today: {len(marked_today)}"
        cv2.putText(frame, status, (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 255, 120), 2)

        cv2.imshow("Attendance System  (Q = quit)", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()

    print(f"{'─'*50}")
    print(f"\n{BOLD}Session summary:{RESET}")
    if marked_today:
        for name in sorted(marked_today):
            print(f"  {GREEN}✓{RESET} {name}")
    else:
        print(f"  {YELLOW}Nobody was marked present.{RESET}")
    print(f"\nAttendance saved to {BOLD}{ATTENDANCE_CSV}{RESET}\n")

# ── Report ────────────────────────────────────────────────────────────────────

def show_report():
    banner()
    if not os.path.exists(ATTENDANCE_CSV):
        print(f"{YELLOW}No attendance records found yet.{RESET}\n")
        return

    with open(ATTENDANCE_CSV, newline="") as f:
        rows = list(csv.reader(f))

    if len(rows) <= 1:
        print(f"{YELLOW}Attendance file is empty.{RESET}\n")
        return

    header, records = rows[0], rows[1:]

    # Group by date
    from collections import defaultdict
    by_date = defaultdict(list)
    for r in records:
        by_date[r[1]].append(r)

    print(f"{BOLD}Attendance Report{RESET}  ({len(records)} records)\n")
    for date in sorted(by_date.keys(), reverse=True):
        day_records = by_date[date]
        print(f"{CYAN}{BOLD}{date}{RESET}  ({len(day_records)} present)")
        print(f"  {'NAME':<25} {'TIME'}")
        print(f"  {'─'*35}")
        for r in sorted(day_records, key=lambda x: x[2]):
            print(f"  {r[0]:<25} {DIM}{r[2]}{RESET}")
        print()

# ── CLI ───────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Face Recognition Attendance System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python attendance_system.py                    # run live attendance
  python attendance_system.py --register "Alice" # register a new person
  python attendance_system.py --report           # view attendance log
  python attendance_system.py --list             # list registered people
        """
    )
    parser.add_argument("--register", metavar="NAME",
                        help="Register a new person by name")
    parser.add_argument("--report",   action="store_true",
                        help="Print attendance report")
    parser.add_argument("--list",     action="store_true",
                        help="List all registered people")
    parser.add_argument("--camera",   type=int, default=0,
                        help="Camera device index to use")
    args = parser.parse_args()

    if args.register:
        register_face(args.register, args.camera)
    elif args.report:
        show_report()
    elif args.list:
        banner()
        enc_dict, _ = load_encodings()
        if not enc_dict:
            print(f"{YELLOW}No registered people yet.{RESET}\n")
        else:
            print(f"{BOLD}Registered people:{RESET}")
            for name, encs in enc_dict.items():
                print(f"  {GREEN}•{RESET} {name}  {DIM}({len(encs)} samples){RESET}")
            print()
    else:
        run_attendance(args.camera)

if __name__ == "__main__":
    main()
