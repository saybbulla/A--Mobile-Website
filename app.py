from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = 'your_secret_key'  # change this to your own key
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
db = SQLAlchemy(app)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150))
    phone = db.Column(db.String(20))
    email = db.Column(db.String(150), unique=True)
    password = db.Column(db.String(200))


class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer)
    name = db.Column(db.String(100))
    phone = db.Column(db.String(20))
    address = db.Column(db.Text)
    total_amount = db.Column(db.Integer)
    payment_method = db.Column(db.String(50))  # 'COD' or 'GPay'



@app.route('/')
def home():
    return render_template('home.html')

# Register route
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        phone = request.form['phone']
        email = request.form['email']
        password = generate_password_hash(request.form['password'])  # ✅ IMPORTANT!

        existing = User.query.filter_by(email=email).first()
        if existing:
            flash('Email already registered. Please login.', 'danger')
            return redirect('/login')

        new_user = User(name=name, phone=phone, email=email, password=password)
        db.session.add(new_user)
        db.session.commit()
        flash('Registered successfully! Please login.', 'success')
        return redirect('/login')

    return render_template('register.html')


# Login route
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password_input = request.form['password']
        user = User.query.filter_by(email=email.strip().lower()).first()

        if user and check_password_hash(user.password, password_input):
            session['user_id'] = user.id
            session['user_name'] = user.name
            session['user_email'] = user.email
            flash('Login successful!', 'success')

            if user.email.strip().lower() == 'sayakhil@gmail.com':
                return redirect('/admin-portal-8745')
            else:
                return redirect('/')
        else:
            flash('Invalid email or password.', 'danger')
            return redirect('/login')
    return render_template('login.html')


# Logout route
@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully!', 'info')
    return redirect('/login')



import os
from werkzeug.utils import secure_filename

# Add upload folder
UPLOAD_FOLDER = 'static/uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Service model
class ServiceRequest(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer)
    name = db.Column(db.String(100))
    phone = db.Column(db.String(20))
    mobile_model = db.Column(db.String(100))
    issue = db.Column(db.Text)
    image_filename = db.Column(db.String(200))

@app.route('/direct-services', methods=['GET', 'POST'])
def service_form():
    if 'user_id' not in session:
        flash("You must register and login to access this page.", "danger")
        return redirect('/login')

    if request.method == 'POST':
        name = request.form['name']
        phone = request.form['phone']
        mobile_model = request.form['mobile_model']
        issue = request.form['issue']
        image = request.files['image']

        filename = None
        if image:
            filename = secure_filename(image.filename)
            image.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

        new_service = ServiceRequest(
            user_id=session['user_id'],
            name=name,
            phone=phone,
            mobile_model=mobile_model,
            issue=issue,
            image_filename=filename
        )
        db.session.add(new_service)
        db.session.commit()

        flash("Service request submitted successfully!", "success")
        return redirect('/direct-services')

    return render_template('service_form.html')

# Cart Item Model
class CartItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer)
    product_name = db.Column(db.String(100))
    price = db.Column(db.Integer)



@app.route('/cart', methods=['GET', 'POST'])
def cart():
    if 'user_id' not in session:
        flash('Please login to view cart.', 'danger')
        return redirect('/login')

    cart_items = CartItem.query.filter_by(user_id=session['user_id']).all()
    total = sum(item.price for item in cart_items)

    if request.method == 'POST':
        name = request.form['name']
        phone = request.form['phone']
        address = request.form['address']
        payment_method = request.form['payment']

        # Save order
        order = Order(
            user_id=session['user_id'],
            name=name,
            phone=phone,
            address=address,
            total_amount=total,
            payment_method=payment_method
        )
        db.session.add(order)

        # Clear cart after placing order
        CartItem.query.filter_by(user_id=session['user_id']).delete()
        db.session.commit()

        if payment_method == 'GPay':
            flash('Redirecting to GPay...', 'info')
            return redirect(f"upi://pay?pa=saybbulla@okhdfcbank&pn=A+MobileShop&cu=INR&am={total}")
        else:
            flash('Order placed successfully (Cash on Delivery).', 'success')
            return redirect('/cart')

    return render_template('cart.html', items=cart_items, total=total)

@app.route('/add-to-cart/<product_name>/<int:price>')
def add_to_cart(product_name, price):
    if 'user_id' not in session:
        flash("Please login to add items to cart.", "danger")
        return redirect('/login')

    cart_item = CartItem(
        user_id=session['user_id'],
        product_name=product_name,
        price=price
    )
    db.session.add(cart_item)
    db.session.commit()

    flash(f"{product_name} added to cart!", "success")
    return redirect('/products')


class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    actual_price = db.Column(db.Integer)
    offer_price = db.Column(db.Integer)
    image_filename = db.Column(db.String(200))

@app.route('/upload-product', methods=['GET', 'POST'])
def upload_product():
    if 'user_id' not in session:
        flash("Login required", "danger")
        return redirect('/login')

    if session.get('user_email') != 'sayakhil@gmail.com':
        flash("Unauthorized access", "danger")
        return redirect('/')

    if request.method == 'POST':
        name = request.form['name']
        actual_price = int(request.form['actual_price'])
        offer_price = int(request.form['offer_price'])
        image = request.files['image']

        filename = None
        if image:
            filename = secure_filename(image.filename)
            image.save(os.path.join('static/product_images', filename))

        product = Product(
            name=name,
            actual_price=actual_price,
            offer_price=offer_price,
            image_filename=filename
        )
        db.session.add(product)
        db.session.commit()
        flash('Product uploaded successfully!', 'success')
        return redirect('/upload-product')

    return render_template('upload_product.html')

@app.route('/products')
def products():
    search = request.args.get('search', '').lower()
    products = Product.query.all()
    if search:
        products = [p for p in products if search in p.name.lower()]
    return render_template('products.html', products=products, search=search)

@app.route('/edit-product/<int:id>', methods=['GET', 'POST'])
def edit_product(id):
    product = Product.query.get_or_404(id)

    if request.method == 'POST':
        product.name = request.form['name']
        product.actual_price = int(request.form['actual_price'])
        product.offer_price = int(request.form['offer_price'])

        # Handle image update
        image = request.files['image']
        if image:
            filename = secure_filename(image.filename)
            image.save(os.path.join('static/product_images', filename))
            product.image_filename = filename

        db.session.commit()
        flash('Product updated successfully!', 'success')
        return redirect('/products')

    return render_template('edit_product.html', product=product)

@app.route('/delete-product/<int:id>')
def delete_product(id):
    product = Product.query.get_or_404(id)
    db.session.delete(product)
    db.session.commit()
    flash('Product deleted successfully!', 'info')
    return redirect('/products')

@app.route('/admin-portal-8745')
def admin_dashboard():
    if 'user_email' not in session or session['user_email'] != 'sayakhil@gmail.com':
        flash("Unauthorized access", "danger")
        return redirect('/')

    users = User.query.all()
    services = ServiceRequest.query.all()
    orders = Order.query.all()
    return render_template('admin_dashboard.html', users=users, services=services, orders=orders)


@app.route('/delete-cart-item/<int:item_id>')
def delete_cart_item(item_id):
    item = CartItem.query.get_or_404(item_id)
    db.session.delete(item)
    db.session.commit()
    flash('Item removed from cart.', 'info')
    return redirect('/cart')

class Contact(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    email = db.Column(db.String(120))
    phone = db.Column(db.String(20))
    message = db.Column(db.Text)
@app.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        phone = request.form['phone']
        message = request.form['message']

        # Optional: Save to database
        contact = Contact(name=name, email=email, phone=phone, message=message)
        db.session.add(contact)
        db.session.commit()

        flash("Your message has been sent successfully!", "success")
        return redirect('/contact')

    return render_template('contact.html')
   
# ONLY for testing! Remove after use.
@app.route('/reset-admin-password')
def reset_admin_password():
    user = User.query.filter_by(email='sayakhil@gmail.com').first()
    if user:
        user.password = generate_password_hash('admin123')  # replace with your password
        db.session.commit()
        return "Admin password reset successfully."
    return "Admin not found."



if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
