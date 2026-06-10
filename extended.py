import os
import threading
import tkinter as tk
from decimal import Decimal
from tkinter import messagebox, ttk

import mysql.connector
from dotenv import load_dotenv

from gold_services import TIKAL_TO_GRAM, fetch_gold_prices, parse_positive_decimal

load_dotenv()

API_KEY = os.getenv("API_KEY")
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", ""),
    "database": os.getenv("DB_NAME", "gold_tracker_db"),
}


def format_number(value):
    text = str(value).replace(",", "").strip()
    if not text:
        return ""
    sign = ""
    if text.startswith("-"):
        sign, text = "-", text[1:]
    if not text:
        return sign
    if text.count(".") > 1:
        return sign + text
    whole, separator, fraction = text.partition(".")
    if (whole and not whole.isdigit()) or (fraction and not fraction.isdigit()):
        return sign + text
    formatted_whole = f"{int(whole or '0'):,}"
    return f"{sign}{formatted_whole}{separator}{fraction}"


class GoldApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Gold Tracker")
        self.root.geometry("680x440")
        self.updating = False

        form = tk.Frame(root)
        form.pack(fill="x", padx=12, pady=12)
        form.grid_columnconfigure(0, weight=1)
        form.grid_columnconfigure(1, weight=1)

        tk.Label(form, text="Weight (Gram)").grid(row=0, column=0, sticky="w")
        tk.Label(form, text="Weight (Tikal)").grid(row=0, column=1, sticky="w", padx=(8, 0))

        self.entry_gram = tk.Entry(form)
        self.entry_tikal = tk.Entry(form)
        self.entry_gram.grid(row=1, column=0, sticky="ew", padx=(0, 8), pady=(2, 0))
        self.entry_tikal.grid(row=1, column=1, sticky="ew", padx=(8, 0), pady=(2, 0))
        self.entry_gram.bind("<KeyRelease>", self.from_gram)
        self.entry_tikal.bind("<KeyRelease>", self.from_tikal)

        tk.Label(root, text="Total Price Paid").pack()
        self.entry_price = tk.Entry(root, width=22, justify="center")
        self.entry_price.pack(pady=(4, 8))
        self.entry_price.bind("<KeyRelease>", self.format_price)

        self.save_button = tk.Button(root, text="Log Gold Purchase", command=self.save_gold)
        self.save_button.pack(pady=6)

        self.table = ttk.Treeview(root, columns=("unit", "usd", "mmk", "thb"), show="headings", height=4)
        for column, label, width in (
            ("unit", "Unit", 130),
            ("usd", "USD", 150),
            ("mmk", "MMK", 180),
            ("thb", "THB", 150),
        ):
            self.table.heading(column, text=label)
            self.table.column(column, anchor="center", width=width)
        self.table.pack(fill="both", expand=True, padx=12, pady=10)

        self.status = tk.Label(root, text="Loading live prices...")
        self.status.pack(pady=(0, 10))
        self.load_summary()

    def format_price(self, _event=None):
        self._replace_entry(self.entry_price, format_number(self.entry_price.get()))

    def from_gram(self, _event=None):
        self._convert_weight(self.entry_gram, self.entry_tikal, lambda value: value / TIKAL_TO_GRAM)

    def from_tikal(self, _event=None):
        self._convert_weight(self.entry_tikal, self.entry_gram, lambda value: value * TIKAL_TO_GRAM)

    def _replace_entry(self, entry, text):
        if entry.get() != text:
            entry.delete(0, tk.END)
            entry.insert(0, text)

    def _convert_weight(self, source, target, converter):
        if self.updating:
            return
        self._replace_entry(source, format_number(source.get()))
        text = source.get().replace(",", "").strip()
        self.updating = True
        try:
            target.delete(0, tk.END)
            if text:
                value = Decimal(text)
                if value.is_finite():
                    target.insert(0, format_number(f"{converter(value):.4f}"))
        except Exception:
            pass
        finally:
            self.updating = False

    def save_gold(self):
        try:
            weight = parse_positive_decimal(self.entry_gram.get(), "Weight")
            paid = parse_positive_decimal(self.entry_price.get(), "Total price paid")
        except ValueError as exc:
            messagebox.showerror("Invalid input", str(exc))
            return

        connection = cursor = None
        try:
            connection = mysql.connector.connect(**DB_CONFIG)
            cursor = connection.cursor()
            cursor.execute(
                "INSERT INTO gold_holdings "
                "(weight_grams, weight_tikal, purchase_price_total) VALUES (%s, %s, %s)",
                (str(weight), str(weight / TIKAL_TO_GRAM), str(paid)),
            )
            connection.commit()
        except mysql.connector.Error as exc:
            if connection:
                connection.rollback()
            messagebox.showerror("Database error", str(exc))
            return
        finally:
            if cursor:
                cursor.close()
            if connection and connection.is_connected():
                connection.close()

        messagebox.showinfo("Success", "Investment logged")
        for entry in (self.entry_gram, self.entry_tikal, self.entry_price):
            entry.delete(0, tk.END)

    def load_summary(self):
        self.status.config(text="Loading live prices...")
        threading.Thread(target=self._fetch_prices, daemon=True).start()

    def _fetch_prices(self):
        try:
            prices = fetch_gold_prices(API_KEY)
            self.root.after(0, self._show_prices, prices)
        except Exception as exc:
            self.root.after(0, self.status.config, {"text": f"Price API error: {exc}"})

    def _show_prices(self, prices):
        for row in self.table.get_children():
            self.table.delete(row)
        values = (
            prices.usd_per_gram,
            prices.mmk_per_gram,
            prices.thb_per_gram,
        )
        tikal_values = tuple(value * TIKAL_TO_GRAM for value in values)
        self.table.insert("", "end", values=("Per Gram", f"${values[0]:,.2f}", f"{values[1]:,.2f} Ks", f"{values[2]:,.2f}"))
        self.table.insert("", "end", values=("Per Tikal", f"${tikal_values[0]:,.2f}", f"{tikal_values[1]:,.2f} Ks", f"{tikal_values[2]:,.2f}"))
        updated = prices.updated_at.astimezone().strftime("%Y-%m-%d %H:%M %Z")
        self.status.config(text=f"Source: {prices.source} | Updated: {updated}")


def main():
    root = tk.Tk()
    GoldApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
