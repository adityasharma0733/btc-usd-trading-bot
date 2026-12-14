import os
from pathlib import Path
from datetime import datetime, timezone

class DailyTracker:
    """Track realized P&L per day for risk management.

    Stores a simple CSV file in the workspace.
    """

    def __init__(self, tracker_file: str = "daily_tracker.csv"):
        self.tracker_file = Path(tracker_file)
        self._ensure_file()

    def _ensure_file(self):
        if not self.tracker_file.exists():
            # Create header if new file
            self.tracker_file.write_text("date,realized_pnl_usd\n")

    def log_realized_pnl(self, realized_pnl_usd: float):
        """Log today's realized P&L.

        Args:
            realized_pnl_usd: The realized P&L for the current day (can be negative).
        """
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        # Read existing data to find today's entry
        lines = self.tracker_file.read_text().strip().split("\n")
        today_pnl = None
        new_lines = []
        for line in lines:
            if line.startswith(today):
                # Update today's P&L
                today_pnl = line
                # We'll append the new value to the end of the day
                # (simplifies logic: just append new line for today)
                # We'll handle aggregation later in analysis
                pass
            else:
                new_lines.append(line)

        # Append new entry (keep all entries for audit trail)
        with self.tracker_file.open("a") as f:
            f.write(f"{today},{realized_pnl_usd}\n")

    def get_daily_realized_pnl(self) -> float:
        """Calculate total realized P&L for today.
        """
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        total = 0.0
        with self.tracker_file.open("r") as f:
            for line in f:
                if line.startswith(today):
                    try:
                        _, pnl_str = line.strip().split(",")
                        total += float(pnl_str)
                    except ValueError:
                        continue
        return total

    def reset_daily_tracker(self):
        """Clear today's entries for a fresh start tomorrow.
        """
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        # Read all lines, filter out today's
        lines = self.tracker_file.read_text().strip().split("\n")
        filtered = [l for l in lines if not l.startswith(today)]
        self.tracker_file.write_text("\n".join(filtered) + "\n" if filtered else "")
