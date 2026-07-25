"""
app.py
------
This is the "brain" of the application. Every URL a user visits (a "route")
is handled by a Python function here. A function:
  1. Reads the request (form data, query params like ?search=...)
  2. Talks to the database via our Donor model
  3. Picks a template (HTML file) and hands it the data
  4. Returns the rendered HTML back to the browser

Run this file with:  python app.py
"""

import re
from datetime import datetime, date

from flask import Flask, render_template, request, redirect, url_for, flash
from models import db, Donor

# ---------------------------------------------------------------------------
# APP CONFIGURATION
# ---------------------------------------------------------------------------
app = Flask(__name__)

# secret_key is required for flash messages (and any session data) to work.
# In a real production app you'd load this from an environment variable —
# for a college/portfolio project, a hardcoded string is fine.
app.config["SECRET_KEY"] = "lifelink-secret-key-change-in-production"

# This tells Flask-SQLAlchemy WHERE the database file lives.
# 'sqlite:///database.db' creates database.db inside the instance/ folder
# automatically the first time the app runs.
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///database.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False  # turns off an unused feature to save memory

# Connect the db object (defined in models.py) to this specific Flask app.
db.init_app(app)

DONORS_PER_PAGE = 10
BLOOD_GROUPS = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]


# ---------------------------------------------------------------------------
# HELPER: FORM VALIDATION
# ---------------------------------------------------------------------------
def validate_donor_form(form, current_donor_id=None):
    """
    Checks the submitted form data against our rules:
      - required fields must not be empty
      - phone must be exactly 10 digits
      - age must be between 18 and 65
      - email must be unique (unless it belongs to the donor being edited)

    Returns a list of error strings. An empty list means "all good".
    We do this validation on the SERVER, not just in the browser, because
    a user could bypass browser-side checks (or disable JavaScript).
    """
    errors = []

    required_fields = ["name", "blood_group", "age", "gender", "phone", "email", "city"]
    for field in required_fields:
        if not form.get(field, "").strip():
            errors.append(f"'{field.replace('_', ' ').title()}' is required.")

    phone = form.get("phone", "").strip()
    if phone and not re.fullmatch(r"\d{10}", phone):
        errors.append("Phone number must be exactly 10 digits.")

    age = form.get("age", "").strip()
    if age:
        if not age.isdigit() or not (18 <= int(age) <= 65):
            errors.append("Age must be a number between 18 and 65.")

    email = form.get("email", "").strip()
    if email:
        existing = Donor.query.filter_by(email=email).first()
        # If an existing donor has this email AND it's not the donor we're
        # currently editing, the email is a duplicate.
        if existing and existing.id != current_donor_id:
            errors.append("This email is already registered to another donor.")

    return errors


# ---------------------------------------------------------------------------
# ROUTES
# ---------------------------------------------------------------------------

@app.route("/")
def home():
    # Visiting the bare site ("/") just sends the user to the dashboard.
    return redirect(url_for("dashboard"))


@app.route("/dashboard")
def dashboard():
    """Summary cards: total donors, available donors, distinct blood groups, distinct cities."""
    total_donors = Donor.query.count()
    available_donors = Donor.query.filter_by(available=True).count()

    # .distinct() + counting gives us "how many DIFFERENT blood groups/cities are in use"
    blood_groups_count = db.session.query(Donor.blood_group).distinct().count()
    cities_count = db.session.query(Donor.city).distinct().count()

    return render_template(
        "dashboard.html",
        total_donors=total_donors,
        available_donors=available_donors,
        blood_groups_count=blood_groups_count,
        cities_count=cities_count,
    )


@app.route("/donors")
def donors():
    """
    The main donor list page. Handles search, filtering, sorting and
    pagination all at once, based on the URL's query string, e.g.:
    /donors?search=amit&blood_group=A%2B&city=Jalandhar&availability=available&sort=name_asc&page=2
    """
    search = request.args.get("search", "").strip()
    blood_group = request.args.get("blood_group", "")
    city = request.args.get("city", "")
    availability = request.args.get("availability", "")
    sort = request.args.get("sort", "")
    page = request.args.get("page", 1, type=int)

    # Start with "all donors" and narrow it down step by step.
    query = Donor.query

    if search:
        like_pattern = f"%{search}%"
        query = query.filter(
            db.or_(
                Donor.name.ilike(like_pattern),
                Donor.phone.ilike(like_pattern),
                Donor.city.ilike(like_pattern),
            )
        )

    if blood_group:
        query = query.filter(Donor.blood_group == blood_group)

    if city:
        query = query.filter(Donor.city == city)

    if availability == "available":
        query = query.filter(Donor.available.is_(True))
    elif availability == "unavailable":
        query = query.filter(Donor.available.is_(False))

    sort_map = {
        "name_asc": Donor.name.asc(),
        "name_desc": Donor.name.desc(),
        "age": Donor.age.asc(),
        "last_donation": Donor.last_donation.desc(),
        "blood_group": Donor.blood_group.asc(),
    }
    query = query.order_by(sort_map.get(sort, Donor.id.desc()))

    pagination = query.paginate(page=page, per_page=DONORS_PER_PAGE, error_out=False)

    # For the City dropdown, we pull the list of cities actually present
    # in the database rather than hardcoding it, so it stays accurate.
    cities = [c[0] for c in db.session.query(Donor.city).distinct().order_by(Donor.city)]

    return render_template(
        "donors.html",
        donors=pagination.items,
        pagination=pagination,
        blood_groups=BLOOD_GROUPS,
        cities=cities,
        # We pass all current filter values back to the template so the
        # form fields and pagination links "remember" the active filters.
        search=search,
        selected_blood_group=blood_group,
        selected_city=city,
        selected_availability=availability,
        selected_sort=sort,
    )


@app.route("/donors/add", methods=["GET", "POST"])
def add_donor():
    if request.method == "POST":
        errors = validate_donor_form(request.form)

        if errors:
            for error in errors:
                flash(error, "danger")
            # Re-show the form with the data the user already typed, so
            # they don't have to retype everything after a mistake.
            return render_template("add_donor.html", form_data=request.form, blood_groups=BLOOD_GROUPS)

        last_donation_str = request.form.get("last_donation", "").strip()
        last_donation = datetime.strptime(last_donation_str, "%Y-%m-%d").date() if last_donation_str else None

        new_donor = Donor(
            name=request.form["name"].strip(),
            blood_group=request.form["blood_group"],
            age=int(request.form["age"]),
            gender=request.form["gender"],
            phone=request.form["phone"].strip(),
            email=request.form["email"].strip(),
            city=request.form["city"].strip(),
            last_donation=last_donation,
            available=("available" in request.form),
            notes=request.form.get("notes", "").strip(),
        )
        db.session.add(new_donor)
        db.session.commit()

        flash("Donor Added Successfully", "success")
        return redirect(url_for("donors"))

    # GET request: just show a blank form.
    return render_template("add_donor.html", form_data={}, blood_groups=BLOOD_GROUPS)


@app.route("/donors/edit/<int:donor_id>", methods=["GET", "POST"])
def edit_donor(donor_id):
    # get_or_404 automatically shows a "Not Found" page if the ID doesn't exist,
    # instead of crashing with a confusing error.
    donor = Donor.query.get_or_404(donor_id)

    if request.method == "POST":
        errors = validate_donor_form(request.form, current_donor_id=donor.id)

        if errors:
            for error in errors:
                flash(error, "danger")
            # Re-show the form with what the user just typed (not the old
            # saved values), so their in-progress edits aren't lost.
            return render_template("edit_donor.html", donor_id=donor.id, values=request.form, blood_groups=BLOOD_GROUPS)

        last_donation_str = request.form.get("last_donation", "").strip()
        donor.name = request.form["name"].strip()
        donor.blood_group = request.form["blood_group"]
        donor.age = int(request.form["age"])
        donor.gender = request.form["gender"]
        donor.phone = request.form["phone"].strip()
        donor.email = request.form["email"].strip()
        donor.city = request.form["city"].strip()
        donor.last_donation = datetime.strptime(last_donation_str, "%Y-%m-%d").date() if last_donation_str else None
        donor.available = "available" in request.form
        donor.notes = request.form.get("notes", "").strip()

        db.session.commit()
        flash("Donor Updated Successfully", "success")
        return redirect(url_for("donors"))

    # GET: build a plain dict from the saved donor so the template can use
    # the exact same `values.get(...)` pattern as the failed-validation case above.
    values = {
        "name": donor.name,
        "blood_group": donor.blood_group,
        "age": donor.age,
        "gender": donor.gender,
        "phone": donor.phone,
        "email": donor.email,
        "city": donor.city,
        "last_donation": donor.last_donation.strftime("%Y-%m-%d") if donor.last_donation else "",
        "available": "available" if donor.available else "",
        "notes": donor.notes or "",
    }
    return render_template("edit_donor.html", donor_id=donor.id, values=values, blood_groups=BLOOD_GROUPS)


@app.route("/donors/delete/<int:donor_id>", methods=["POST"])
def delete_donor(donor_id):
    # Deletion only accepts POST (never GET) so a donor can't be deleted
    # just by someone clicking/visiting a link accidentally.
    donor = Donor.query.get_or_404(donor_id)
    db.session.delete(donor)
    db.session.commit()
    flash("Donor Deleted Successfully", "success")
    return redirect(url_for("donors"))


@app.route("/about")
def about():
    return render_template("about.html")


# ---------------------------------------------------------------------------
# ENTRY POINT
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    with app.app_context():
        # Creates database.db and all tables defined in models.py,
        # but ONLY if they don't already exist. Safe to run every time.
        db.create_all()
    app.run(debug=True)
