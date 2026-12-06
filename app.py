import os, csv, io
from datetime import datetime, date, timedelta
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, Response, abort
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import or_, func

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-only-change-this-secret")
db_url = os.getenv("DATABASE_URL", "sqlite:///stockflow.db")
if db_url.startswith("postgres://"):
    db_url = db_url.replace("postgres://", "postgresql://", 1)
app.config["SQLALCHEMY_DATABASE_URI"] = db_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"

staff_locations = db.Table(
    "staff_locations",
    db.Column("user_id", db.Integer, db.ForeignKey("user.id"), primary_key=True),
    db.Column("location_id", db.Integer, db.ForeignKey("location.id"), primary_key=True)
)

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(160), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="staff")
    locations = db.relationship("Location", secondary=staff_locations, backref="staff")
    def set_password(self, value): self.password_hash = generate_password_hash(value)
    def check_password(self, value): return check_password_hash(self.password_hash, value)
    @property
    def is_manager(self): return self.role == "manager"

class Location(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    code = db.Column(db.String(20), unique=True, nullable=False)
    active = db.Column(db.Boolean, default=True)

class Category(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(70), unique=True, nullable=False)

class Item(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sku = db.Column(db.String(50), unique=True, nullable=False)
    name = db.Column(db.String(140), nullable=False, index=True)
    description = db.Column(db.Text, default="")
    unit = db.Column(db.String(25), default="units")
    reorder_level = db.Column(db.Integer, nullable=False, default=0)
    category_id = db.Column(db.Integer, db.ForeignKey("category.id"), nullable=False)
    category = db.relationship("Category")
    archived = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    @property
    def total_on_hand(self):
        # Transfers do not change global stock; they only change its location.
        return total_stock(self.id)
    @property
    def low_stock(self): return self.total_on_hand <= self.reorder_level

class Movement(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    item_id = db.Column(db.Integer, db.ForeignKey("item.id"), nullable=False, index=True)
    kind = db.Column(db.String(20), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    location_id = db.Column(db.Integer, db.ForeignKey("location.id"), nullable=False)
    destination_id = db.Column(db.Integer, db.ForeignKey("location.id"))
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    reason = db.Column(db.String(255))
    note = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False, index=True)
    item = db.relationship("Item", backref="movements")
    location = db.relationship("Location", foreign_keys=[location_id])
    destination = db.relationship("Location", foreign_keys=[destination_id])
    actor = db.relationship("User")

class AuditEvent(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    item_id = db.Column(db.Integer, db.ForeignKey("item.id"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    event_type = db.Column(db.String(30), nullable=False)
    field_name = db.Column(db.String(60))
    old_value = db.Column(db.Text)
    new_value = db.Column(db.Text)
    note = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    actor = db.relationship("User")
    item = db.relationship("Item", backref="timeline")

class AlertDismissal(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    item_id = db.Column(db.Integer, db.ForeignKey("item.id"), nullable=False)
    dismissed_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    cleared_at = db.Column(db.DateTime)
    item = db.relationship("Item")

@login_manager.user_loader
def load_user(user_id): return db.session.get(User, int(user_id))

def manager_required(fn):
    @wraps(fn)
    @login_required
    def wrapped(*args, **kwargs):
        if not current_user.is_manager:
            abort(403)
        return fn(*args, **kwargs)
    return wrapped

def allowed_location(location_id):
    return current_user.is_manager or any(loc.id == location_id for loc in current_user.locations)

def stock_at(item_id, location_id):
    receipts = db.session.query(func.coalesce(func.sum(Movement.quantity), 0)).filter_by(
        item_id=item_id, location_id=location_id, kind="receipt").scalar()
    issues = db.session.query(func.coalesce(func.sum(Movement.quantity), 0)).filter_by(
        item_id=item_id, location_id=location_id, kind="issue").scalar()
    sent = db.session.query(func.coalesce(func.sum(Movement.quantity), 0)).filter_by(
        item_id=item_id, location_id=location_id, kind="transfer").scalar()
    received = db.session.query(func.coalesce(func.sum(Movement.quantity), 0)).filter_by(
        item_id=item_id, destination_id=location_id, kind="transfer").scalar()
    adjustments = db.session.query(func.coalesce(func.sum(Movement.quantity), 0)).filter_by(
        item_id=item_id, location_id=location_id, kind="adjustment").scalar()
    return int(receipts - issues - sent + received + adjustments)

def total_stock(item_id):
    return sum(stock_at(item_id, loc.id) for loc in Location.query.all())

def record_audit(item, event_type, field=None, old=None, new=None, note=None):
    db.session.add(AuditEvent(item_id=item.id, user_id=current_user.id, event_type=event_type,
                              field_name=field, old_value=str(old) if old is not None else None,
                              new_value=str(new) if new is not None else None, note=note))

@app.context_processor
def inject_globals():
    low_count = 0
    if current_user.is_authenticated:
        low_count = sum(1 for i in Item.query.filter_by(archived=False).all()
                        if total_stock(i.id) <= i.reorder_level and not active_dismissal(i.id))
    return {"low_count": low_count, "today": date.today()}

def active_dismissal(item_id):
    d = AlertDismissal.query.filter_by(item_id=item_id, cleared_at=None).order_by(AlertDismissal.id.desc()).first()
    if not d: return False
    if total_stock(item_id) > Item.query.get(item_id).reorder_level:
        d.cleared_at = datetime.utcnow()
        db.session.commit()
        return False
    return True

@app.route("/")
@login_required
def dashboard():
    items = Item.query.filter_by(archived=False).all()
    low_items = [i for i in items if total_stock(i.id) <= i.reorder_level and not active_dismissal(i.id)]
    today_start = datetime.combine(date.today(), datetime.min.time())
    week_start = datetime.utcnow() - timedelta(days=7)
    movements_today = Movement.query.filter(Movement.created_at >= today_start).count()
    distinct_week = db.session.query(Movement.item_id).filter(Movement.created_at >= week_start).distinct().count()
    category_data = {}
    for item in items:
        category_data[item.category.name] = category_data.get(item.category.name, 0) + total_stock(item.id)
    location_data = {loc.name: sum(stock_at(i.id, loc.id) for i in items) for loc in Location.query.all()}
    weeks, receipts, issues = [], [], []
    for n in range(7, -1, -1):
        start = datetime.utcnow() - timedelta(days=(n+1)*7)
        end = start + timedelta(days=7)
        weeks.append(start.strftime("%d %b"))
        receipts.append(db.session.query(func.coalesce(func.sum(Movement.quantity),0)).filter(
            Movement.kind=="receipt", Movement.created_at>=start, Movement.created_at<end).scalar())
        issues.append(db.session.query(func.coalesce(func.sum(Movement.quantity),0)).filter(
            Movement.kind=="issue", Movement.created_at>=start, Movement.created_at<end).scalar())
    return render_template("dashboard.html", active_items=len(items), low_items=low_items,
        movements_today=movements_today, distinct_week=distinct_week, category_data=category_data,
        location_data=location_data, weeks=weeks, receipts=receipts, issues=issues)

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        user = User.query.filter_by(email=request.form.get("email","").lower().strip()).first()
        if user and user.check_password(request.form.get("password","")):
            login_user(user)
            flash("Welcome back to STOCKFLOW.", "success")
            return redirect(url_for("dashboard"))
        flash("Email or password is incorrect.", "danger")
    return render_template("login.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").lower().strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")
        if not name or not email or not password:
            flash("Please complete all required fields.", "danger")
        elif len(password) < 8:
            flash("Choose a password with at least 8 characters.", "danger")
        elif password != confirm:
            flash("The passwords do not match.", "danger")
        elif User.query.filter_by(email=email).first():
            flash("An account with this email already exists. Please sign in.", "warning")
        else:
            # Public registration is deliberately limited to staff.
            # Manager privileges can only be granted by an existing manager.
            user = User(name=name, email=email, role="staff")
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            login_user(user)
            flash("Your staff account is ready. Ask a manager to assign your warehouse location.", "success")
            return redirect(url_for("dashboard"))
    return render_template("register.html")


@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))

@app.route("/items")
@login_required
def items():
    # Stock filtering, sorting and pagination are performed by the database.
    search = request.args.get("q","").strip()
    category_id = request.args.get("category","")
    archived = request.args.get("archived","false")
    location_id = request.args.get("location","")
    low = request.args.get("low","")
    sort = request.args.get("sort","name")
    q = Item.query.filter(Item.archived == (archived == "true"))
    if search:
        q = q.filter(or_(Item.name.ilike(f"%{search}%"), Item.sku.ilike(f"%{search}%")))
    if category_id:
        q = q.filter(Item.category_id == int(category_id))
    if location_id:
        loc = int(location_id)
        receipts = db.session.query(func.coalesce(func.sum(Movement.quantity),0)).filter(
            Movement.item_id==Item.id, Movement.location_id==loc, Movement.kind=="receipt").correlate(Item).scalar_subquery()
        issues = db.session.query(func.coalesce(func.sum(Movement.quantity),0)).filter(
            Movement.item_id==Item.id, Movement.location_id==loc, Movement.kind=="issue").correlate(Item).scalar_subquery()
        sent = db.session.query(func.coalesce(func.sum(Movement.quantity),0)).filter(
            Movement.item_id==Item.id, Movement.location_id==loc, Movement.kind=="transfer").correlate(Item).scalar_subquery()
        received = db.session.query(func.coalesce(func.sum(Movement.quantity),0)).filter(
            Movement.item_id==Item.id, Movement.destination_id==loc, Movement.kind=="transfer").correlate(Item).scalar_subquery()
        adjustments = db.session.query(func.coalesce(func.sum(Movement.quantity),0)).filter(
            Movement.item_id==Item.id, Movement.location_id==loc, Movement.kind=="adjustment").correlate(Item).scalar_subquery()
        stock_expr = receipts - issues - sent + received + adjustments
    else:
        receipts = db.session.query(func.coalesce(func.sum(Movement.quantity),0)).filter(
            Movement.item_id==Item.id, Movement.kind=="receipt").correlate(Item).scalar_subquery()
        issues = db.session.query(func.coalesce(func.sum(Movement.quantity),0)).filter(
            Movement.item_id==Item.id, Movement.kind=="issue").correlate(Item).scalar_subquery()
        adjustments = db.session.query(func.coalesce(func.sum(Movement.quantity),0)).filter(
            Movement.item_id==Item.id, Movement.kind=="adjustment").correlate(Item).scalar_subquery()
        stock_expr = receipts - issues + adjustments
    if low:
        q = q.filter(stock_expr <= Item.reorder_level)
    if sort == "reorder":
        q = q.order_by(Item.reorder_level.desc())
    elif sort == "on_hand":
        q = q.order_by(stock_expr.desc())
    else:
        q = q.order_by(Item.name.asc())
    page = max(1, int(request.args.get("page",1)))
    pagination = q.paginate(page=page, per_page=10, error_out=False)
    rows = [(item, stock_at(item.id, int(location_id)) if location_id else total_stock(item.id))
            for item in pagination.items]
    return render_template("items.html", rows=rows, pagination=pagination,
        categories=Category.query.order_by(Category.name).all(), locations=Location.query.all(),
        filters=request.args)

@app.route("/items/new", methods=["GET","POST"])
@manager_required
def item_new():
    locations = Location.query.order_by(Location.name).all()
    categories = Category.query.order_by(Category.name).all()
    if request.method == "POST":
        try:
            initial_quantity = int(request.form.get("initial_quantity", 0))
            if initial_quantity < 0:
                raise ValueError("Initial quantity cannot be negative.")
            location_id = request.form.get("initial_location_id", "").strip()
            if initial_quantity > 0 and not location_id:
                raise ValueError("Choose a location for the initial stock.")
            if initial_quantity > 0 and not Location.query.get(int(location_id)):
                raise ValueError("The selected stock location does not exist.")

            item = Item(sku=request.form["sku"].strip().upper(), name=request.form["name"].strip(),
                description=request.form.get("description",""), unit=request.form.get("unit","units").strip(),
                reorder_level=int(request.form.get("reorder_level",0)), category_id=int(request.form["category_id"]))
            if not item.sku or not item.name:
                raise ValueError("SKU and item name are required.")
            if item.reorder_level < 0:
                raise ValueError("Reorder level cannot be negative.")

            db.session.add(item)
            db.session.flush()
            record_audit(item, "created", note="Item created")
            # Opening stock is stored as a receipt ledger entry so every on-hand
            # unit is traceable and is counted exactly once by stock_at().
            if initial_quantity > 0:
                db.session.add(Movement(item_id=item.id, kind="receipt", quantity=initial_quantity,
                    location_id=int(location_id), user_id=current_user.id,
                    reason="opening_stock", note="Initial stock recorded during item creation"))
                record_audit(item, "opening_stock", field="quantity", new=initial_quantity,
                    note=f"Opening stock recorded at {Location.query.get(int(location_id)).name}")
            db.session.commit()
            flash("Item created." + (f" Initial stock of {initial_quantity} recorded." if initial_quantity else ""), "success")
            return redirect(url_for("items"))
        except Exception as e:
            db.session.rollback()
            flash(f"Could not create item: {e}", "danger")
    return render_template("item_form.html", item=None, categories=categories, locations=locations)

@app.route("/items/<int:item_id>/edit", methods=["GET","POST"])
@manager_required
def item_edit(item_id):
    item = Item.query.get_or_404(item_id)
    if request.method == "POST":
        fields = ["name","category_id","reorder_level"]
        for field in fields:
            old = getattr(item, field)
            new = int(request.form[field]) if field in ("category_id","reorder_level") else request.form[field].strip()
            if str(old) != str(new):
                setattr(item,field,new); record_audit(item,"field_change",field,old,new)
        item.description=request.form.get("description","")
        item.unit=request.form.get("unit","units")
        db.session.commit(); flash("Item details updated and recorded in timeline.", "success")
        return redirect(url_for("item_detail", item_id=item.id))
    return render_template("item_form.html", item=item, categories=Category.query.all())

@app.route("/items/<int:item_id>")
@login_required
def item_detail(item_id):
    item=Item.query.get_or_404(item_id)
    movements=Movement.query.filter_by(item_id=item.id).order_by(Movement.created_at.desc()).all()
    timeline=AuditEvent.query.filter_by(item_id=item.id).order_by(AuditEvent.created_at.desc()).all()
    return render_template("item_detail.html", item=item, movements=movements, timeline=timeline,
        locations=Location.query.all(), stocks={l.id:stock_at(item.id,l.id) for l in Location.query.all()})

@app.route("/items/<int:item_id>/archive", methods=["POST"])
@manager_required
def item_archive(item_id):
    item=Item.query.get_or_404(item_id); item.archived=not item.archived
    record_audit(item,"archived" if item.archived else "restored",note="Item archived" if item.archived else "Item restored")
    db.session.commit(); flash("Item status updated.", "success")
    return redirect(url_for("items", archived=str(item.archived).lower()))

@app.route("/movements", methods=["GET","POST"])
@login_required
def movements():
    if request.method == "POST":
        try:
            item=Item.query.get_or_404(int(request.form["item_id"]))
            kind=request.form["kind"]; qty=int(request.form["quantity"])
            loc_id=int(request.form["location_id"]); dest_id=int(request.form["destination_id"]) if request.form.get("destination_id") else None
            reason=request.form.get("reason","").strip()
            if item.archived: raise ValueError("Archived items cannot receive new movements.")
            if qty <= 0: raise ValueError("Quantity must be greater than zero.")
            if not allowed_location(loc_id): abort(403)
            if kind=="adjustment" and not current_user.is_manager: abort(403)
            if kind=="transfer":
                if not dest_id or dest_id==loc_id: raise ValueError("Choose a different destination location.")
                if not allowed_location(dest_id): abort(403)
                if stock_at(item.id,loc_id) < qty: raise ValueError("Transfer refused: source location would become negative.")
            if kind=="issue" and stock_at(item.id,loc_id) < qty: raise ValueError("Issue refused: location has insufficient stock.")
            if kind=="adjustment" and not reason: raise ValueError("An adjustment reason is required.")
            movement=Movement(item_id=item.id,kind=kind,quantity=qty,location_id=loc_id,
                destination_id=dest_id if kind=="transfer" else None,user_id=current_user.id,
                reason=reason,note=request.form.get("note",""))
            db.session.add(movement)
            if request.form.get("note","").strip():
                record_audit(item,"note",note=request.form["note"].strip())
            db.session.commit()
            flash("Stock movement recorded in the permanent ledger.", "success")
            return redirect(url_for("item_detail",item_id=item.id))
        except Exception as e:
            db.session.rollback(); flash(str(e), "danger")
    visible_locations = Location.query.all() if current_user.is_manager else current_user.locations
    return render_template("movement_form.html", items=Item.query.filter_by(archived=False).all(), locations=visible_locations)

@app.route("/categories", methods=["GET","POST"])
@manager_required
def categories():
    if request.method=="POST":
        name=request.form.get("name","").strip()
        if name:
            db.session.add(Category(name=name)); db.session.commit(); flash("Category added.", "success")
        return redirect(url_for("categories"))
    return render_template("categories.html", categories=Category.query.order_by(Category.name).all())

@app.route("/locations", methods=["GET","POST"])
@manager_required
def locations():
    if request.method=="POST":
        db.session.add(Location(name=request.form["name"].strip(),code=request.form["code"].strip().upper()))
        db.session.commit(); flash("Location created.", "success"); return redirect(url_for("locations"))
    return render_template("locations.html", locations=Location.query.all(), staff=User.query.filter_by(role="staff").all())

@app.route("/assignments", methods=["POST"])
@manager_required
def assignments():
    user=User.query.get_or_404(int(request.form["user_id"]))
    user.locations=Location.query.filter(Location.id.in_([int(x) for x in request.form.getlist("location_ids")])).all()
    db.session.commit(); flash("Staff location assignments saved.", "success")
    return redirect(url_for("locations"))

@app.route("/users", methods=["GET","POST"])
@manager_required
def users():
    if request.method=="POST":
        u=User(name=request.form["name"],email=request.form["email"].lower().strip(),role=request.form["role"])
        u.set_password(request.form["password"]); db.session.add(u); db.session.commit()
        flash("User created.", "success"); return redirect(url_for("users"))
    return render_template("users.html", users=User.query.all())

@app.route("/alerts")
@login_required
def alerts():
    all_low=[i for i in Item.query.filter_by(archived=False).all() if total_stock(i.id)<=i.reorder_level]
    visible=[i for i in all_low if not active_dismissal(i.id)]
    return render_template("alerts.html", items=visible, all_low=all_low)

@app.route("/alerts/<int:item_id>/dismiss", methods=["POST"])
@manager_required
def dismiss_alert(item_id):
    db.session.add(AlertDismissal(item_id=item_id)); db.session.commit()
    flash("Alert dismissed until stock recovers above the reorder level.", "success")
    return redirect(url_for("alerts"))

@app.route("/import/items", methods=["GET","POST"])
@manager_required
def import_items():
    report=[]
    if request.method=="POST":
        f=request.files.get("file")
        if not f: flash("Choose a CSV file.", "danger")
        else:
            reader=csv.DictReader(io.StringIO(f.stream.read().decode("utf-8-sig")))
            for rownum,row in enumerate(reader,start=2):
                try:
                    cat=Category.query.filter_by(name=row["category"].strip()).first()
                    if not cat: raise ValueError("Unknown category")
                    item=Item(sku=row["sku"].strip().upper(),name=row["name"].strip(),
                        description=row.get("description",""),unit=row.get("unit","units"),
                        reorder_level=int(row.get("reorder_level",0)),category_id=cat.id)
                    db.session.add(item); db.session.flush()
                    record_audit(item,"created",note="Created via CSV import")
                    db.session.commit(); report.append((rownum,"Imported"))
                except Exception as e:
                    db.session.rollback(); report.append((rownum,str(e)))
    return render_template("import.html", report=report, title="Import items")

@app.route("/import/receipts", methods=["GET","POST"])
@manager_required
def import_receipts():
    report=[]
    if request.method=="POST":
        f=request.files.get("file")
        if f:
            reader=csv.DictReader(io.StringIO(f.stream.read().decode("utf-8-sig")))
            for rownum,row in enumerate(reader,start=2):
                try:
                    item=Item.query.filter_by(sku=row["sku"].strip().upper(),archived=False).first()
                    loc=Location.query.filter_by(code=row["location_code"].strip().upper()).first()
                    qty=int(row["quantity"])
                    if not item or not loc or qty<=0: raise ValueError("Unknown SKU/location or invalid quantity")
                    db.session.add(Movement(item_id=item.id,kind="receipt",quantity=qty,location_id=loc.id,user_id=current_user.id))
                    db.session.commit(); report.append((rownum,"Imported"))
                except Exception as e:
                    db.session.rollback(); report.append((rownum,str(e)))
    return render_template("import.html", report=report, title="Import stock receipts")

@app.route("/export/stock.csv")
@login_required
def export_stock():
    output=io.StringIO(); writer=csv.writer(output)
    writer.writerow(["SKU","Item","Category","Location","On hand","Unit"])
    for item in Item.query.filter_by(archived=False).order_by(Item.name).all():
        for loc in Location.query.order_by(Location.name).all():
            writer.writerow([item.sku,item.name,item.category.name,loc.name,stock_at(item.id,loc.id),item.unit])
    return Response(output.getvalue(), mimetype="text/csv",
        headers={"Content-Disposition":"attachment; filename=stockflow-stock-position.csv"})

@app.route("/health")
def health(): return {"status":"ok","app":"STOCKFLOW"}

# Ensure database tables exist when the application starts on Render

# Ensure database tables and Manager account exist on Render
with app.app_context():
    db.create_all()

    manager_email = os.getenv("MANAGER_EMAIL", "").strip().lower()
    manager_password = os.getenv("MANAGER_PASSWORD", "")

    if manager_email and manager_password:
        manager = User.query.filter_by(email=manager_email).first()

        if manager is None:
            manager = User(
                name="Demo Manager",
                email=manager_email,
                role="manager"
            )
            db.session.add(manager)

        manager.role = "manager"
        manager.set_password(manager_password)
        db.session.commit()


@app.cli.command("init-db")
def init_db():
    db.create_all()
    if not User.query.filter_by(email="manager@stockflow.demo").first():
        manager=User(name="Demo Manager",email="manager@stockflow.demo",role="manager"); manager.set_password("Stockflow@123")
        staff=User(name="Demo Staff",email="staff@stockflow.demo",role="staff"); staff.set_password("Stockflow@123")
        db.session.add_all([manager,staff])
        categories=[Category(name=x) for x in ["Electronics","Office Supplies","Packaging","Accessories"]]
        locations=[Location(name="Central Warehouse",code="WH-01"),Location(name="City Retail Floor",code="RT-01"),Location(name="North Project Site",code="ST-02")]
        db.session.add_all(categories+locations); db.session.commit()
        staff.locations=[locations[0],locations[1]]
        demo_items=[
            ("EL-1001","Wireless Barcode Scanner","Handheld 2D scanner","pcs",8,categories[0]),
            ("OF-2001","A4 Copy Paper","80 GSM paper ream","ream",20,categories[1]),
            ("PK-3001","Shipping Carton - Medium","Double wall carton","pcs",30,categories[2]),
            ("AC-4001","USB-C Hub","Seven port adapter","pcs",10,categories[3]),
            ("EL-1002","Thermal Label Printer","Desktop label printer","pcs",5,categories[0])]
        for sku,name,desc,unit,reorder,cat in demo_items:
            item=Item(sku=sku,name=name,description=desc,unit=unit,reorder_level=reorder,category=cat); db.session.add(item); db.session.flush()
            record=Movement(item_id=item.id,kind="receipt",quantity=reorder*3+12,location_id=locations[0].id,user_id=manager.id)
            db.session.add(record)
            if sku=="OF-2001":
                db.session.add(Movement(item_id=item.id,kind="issue",quantity=reorder*2,location_id=locations[0].id,user_id=staff.id))
        db.session.commit()
    print("STOCKFLOW database initialized. Demo users: manager@stockflow.demo / staff@stockflow.demo")

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
