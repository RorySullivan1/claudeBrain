import json
import smtplib
import sqlite3


def load_orders(path):
    return json.load(open(path))


def db_connect(path):
    return sqlite3.connect(path)


def send_receipt(to, body):
    smtplib.SMTP("localhost").sendmail("shop@example.com", to, body)


def apply_discount(cents, pct):
    return round(cents * (1 - pct / 100))
