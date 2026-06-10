"""Compatibility launcher for the canonical Gold Tracker application."""

from extended import GoldApp, main

GoldTrackerApp = GoldApp
__all__ = ["GoldTrackerApp", "main"]


if __name__ == "__main__":
    main()
