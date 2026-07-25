"""
models.py
---------
This file defines the "shape" of our data using Flask-SQLAlchemy.

Think of the Donor class below as a blueprint for a table in the database.
Each class attribute (name, blood_group, age...) becomes a COLUMN in that table.
Each time we save a donor, it becomes a ROW in that table.

SQLAlchemy is an ORM (Object Relational Mapper) — it lets us work with Python
objects (Donor(name="Amit", ...)) instead of writing raw SQL like:
    INSERT INTO donor (name, blood_group, ...) VALUES (...)
"""

from flask_sqlalchemy import SQLAlchemy

# `db` is the SQLAlchemy object that connects Flask to our database.
# We create it here (not in app.py) so both app.py and models.py can
# import the SAME `db` instance without circular imports.
db = SQLAlchemy()


class Donor(db.Model):
    """Represents one donor record / one row in the 'donor' table."""

    # Primary key: a unique auto-incrementing ID for every donor.
    id = db.Column(db.Integer, primary_key=True)

    # Basic required info. nullable=False means the database will refuse
    # to save a row where this field is empty.
    name = db.Column(db.String(100), nullable=False)
    blood_group = db.Column(db.String(5), nullable=False)
    age = db.Column(db.Integer, nullable=False)
    gender = db.Column(db.String(10), nullable=False)

    # Phone stored as String, not Integer — because phone numbers can start
    # with 0 and we never do math on them. unique=True stops duplicate emails.
    phone = db.Column(db.String(10), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)

    city = db.Column(db.String(100), nullable=False)

    # Nullable — a donor might not have donated before, so this is optional.
    last_donation = db.Column(db.Date, nullable=True)

    # Boolean toggle for availability. Defaults to True (available) when
    # a new donor is added, unless the form says otherwise.
    available = db.Column(db.Boolean, default=True)

    # Optional free-text medical notes.
    notes = db.Column(db.Text, nullable=True)

    def __repr__(self):
        # This just makes debugging easier — when you print a Donor object
        # in the Python shell, you'll see something readable.
        return f"<Donor {self.id}: {self.name} ({self.blood_group})>"
