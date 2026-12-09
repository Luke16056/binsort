"""AI accuracy test from D1 1.6: run every photo in a folder through the real AI twice.

Usage (with BINSORT_AI=gemini and your key in .env):
    python accuracy_test.py test_photos

It writes accuracy_results.csv with every item the AI found on each run.
Compare it with your own answer sheet and count how many items were right.
It also prints whether the two runs gave the same bins, because the AI's
answer can change from one run to the next.
"""
import csv
import sys
import time
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

from binsort.bin_rules import BinRules  # noqa: E402
from binsort.database import Database  # noqa: E402
from binsort.item_detector import get_detector  # noqa: E402
from binsort.photo_prep import BadPhoto, prepare  # noqa: E402
from binsort.sorting import Sorter  # noqa: E402

PHOTO_TYPES = {".jpg", ".jpeg", ".png", ".webp", ".heic"}


def main(folder):
    sorter = Sorter(prepare, get_detector(), BinRules(Database("accuracy_test.db")))
    photos = sorted(p for p in Path(folder).iterdir() if p.suffix.lower() in PHOTO_TYPES)
    rows, same = [], 0
    for photo in photos:
        runs = []
        for run in (1, 2):
            try:
                result = sorter.sort(photo.read_bytes())
            except BadPhoto as error:
                result = {"items": [], "message": str(error)}
            runs.append(sorted(item["bin"] for item in result["items"]))
            if not result["items"]:
                rows.append([photo.name, run, "", "", "", "", "", result["message"]])
            for item in result["items"]:
                rows.append([photo.name, run, item["name"], item["material"], item["condition"],
                             item["bin"], item["confidence"], result["message"]])
            time.sleep(4)  # stay under the free-tier limit
        same += runs[0] == runs[1]
        print(f"{photo.name}: run 1 found {len(runs[0])}, run 2 found {len(runs[1])}, "
              f"{'same bins' if runs[0] == runs[1] else 'DIFFERENT bins'}")

    with open("accuracy_results.csv", "w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out)
        writer.writerow(["photo", "run", "item", "material", "condition", "bin", "confidence", "message"])
        writer.writerows(rows)
    print(f"\n{same} of {len(photos)} photos gave the same bins on both runs.")
    print("Results saved to accuracy_results.csv")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "test_photos")
