from flask import Flask, render_template, request, redirect,flash
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from models import db, User, Crop, Order
from config import Config

app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# ---------------- HOME ----------------
@app.route('/')
def home():
    return redirect('/login')


# ---------------- REGISTER ----------------
@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        user = User(
            name=request.form['name'],
            email=request.form['email'],
            password=request.form['password'],
            role=request.form['role']
        )
        db.session.add(user)
        db.session.commit()
        flash("Registration Successful! Please Login.", "success")
        return redirect('/login')

    return render_template('register.html')


# ---------------- LOGIN ----------------
@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        user = User.query.filter_by(email=request.form['email']).first()

        if user and user.password == request.form['password']:
            login_user(user)
            flash("Login Successful!", "success")
            return redirect('/dashboard')
        else:
            flash("Invalid Email or Password!", "danger")

    return render_template('login.html')


# ---------------- DASHBOARD ----------------
@app.route('/dashboard')
@login_required
def dashboard():
    crops = Crop.query.all()
    return render_template('dashboard.html', crops=crops)


# ---------------- ADD CROP ----------------
@app.route('/add_crop', methods=['GET', 'POST'])
@login_required
def add_crop():
    # Only farmers can add crops
    if current_user.role != "farmer":
        flash("Only farmers can add crops!", "danger")
        return redirect('/dashboard')

    if request.method == 'POST':
        crop_name = request.form['crop_name']
        quantity = request.form['quantity']
        price = request.form['price']

        crop = Crop(
            crop_name=crop_name,
            quantity=int(quantity),
            price=float(price),
            farmer_id=current_user.id
        )

        db.session.add(crop)
        db.session.commit()

        flash("Crop Added Successfully!", "success")
        return redirect('/dashboard')

    return render_template('add_crop.html')

@app.route('/edit_crop/<int:crop_id>', methods=['GET', 'POST'])
@login_required
def edit_crop(crop_id):
    crop = Crop.query.get_or_404(crop_id)

    # Only the farmer who added it can edit
    if crop.farmer_id != current_user.id:
        flash("You are not authorized to edit this crop!", "danger")
        return redirect('/dashboard')

    if request.method == 'POST':
        crop.crop_name = request.form['crop_name']
        crop.quantity = request.form['quantity']
        crop.price = request.form['price']

        db.session.commit()
        flash("Crop Updated Successfully!", "success")
        return redirect('/dashboard')

    return render_template('edit_crop.html', crop=crop)

@app.route('/delete_crop/<int:crop_id>')
@login_required
def delete_crop(crop_id):
    crop = Crop.query.get_or_404(crop_id)

    if crop.farmer_id != current_user.id:
        flash("You are not authorized to delete this crop!", "danger")
        return redirect('/dashboard')

    db.session.delete(crop)
    db.session.commit()
    flash("Crop Deleted Successfully!", "info")
    return redirect('/dashboard')

# ---------------- ORDER ----------------
@app.route('/order/<int:crop_id>')
@login_required
def order(crop_id):
    crop = Crop.query.get(crop_id)

    order = Order(
        crop_id=crop.id,
        business_id=current_user.id,
        quantity=1,
        total_price=crop.price,
        status="Pending"
    )
    db.session.add(order)
    db.session.commit()

    flash("Order Placed Successfully!", "success")
    return redirect('/dashboard')


# ---------------- SEARCH ----------------
@app.route('/search')
@login_required
def search():
    keyword = request.args.get('keyword')

    if keyword:
        crops = Crop.query.filter(Crop.crop_name.contains(keyword)).all()
    else:
        crops = Crop.query.all()

    return render_template('search.html', crops=crops)


# ---------------- MY ORDERS ----------------
@app.route('/my_orders')
@login_required
def my_orders():
    if current_user.role == "business":
        orders = Order.query.filter_by(business_id=current_user.id).all()
    else:
        farmer_crops = Crop.query.filter_by(farmer_id=current_user.id).all()
        crop_ids = [crop.id for crop in farmer_crops]
        orders = Order.query.filter(Order.crop_id.in_(crop_ids)).all()

    return render_template('my_orders.html', orders=orders)


# ---------------- LOGOUT ----------------
@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash("Logged Out Successfully!", "info")
    return redirect('/login')


# ---------------- CREATE TABLES ----------------
with app.app_context():
    db.create_all()


if __name__ == "__main__":
    app.run(debug=True)