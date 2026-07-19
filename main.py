from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy import Integer, String, Boolean
import re

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here-change-in-production'
app.config['SQLALCHEMY_DATABASE_URI'] = "sqlite:///Assignment-cafes.db"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False


class Base(DeclarativeBase):
    pass


db = SQLAlchemy(model_class=Base)
db.init_app(app)


class Cafe(db.Model):
    __tablename__ = 'cafe'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(250), unique=True, nullable=False)
    map_url: Mapped[str] = mapped_column(String(500), nullable=False)
    img_url: Mapped[str] = mapped_column(String(500), nullable=False)
    location: Mapped[str] = mapped_column(String(250), nullable=False)
    seats: Mapped[str] = mapped_column(String(250), nullable=False)
    has_toilet: Mapped[bool] = mapped_column(Boolean, nullable=False)
    has_wifi: Mapped[bool] = mapped_column(Boolean, nullable=False)
    has_sockets: Mapped[bool] = mapped_column(Boolean, nullable=False)
    can_take_calls: Mapped[bool] = mapped_column(Boolean, nullable=False)
    coffee_price: Mapped[str] = mapped_column(String(250), nullable=False)

    def to_dict(self):
        return {column.name: getattr(self, column.name) for column in self.__table__.columns}


with app.app_context():
    db.create_all()


@app.route("/", methods=["GET", "POST"])
def index():
    try:
        cafees = db.session.execute(db.select(Cafe).order_by(Cafe.name)).scalars().all()
        total_cafes = len(cafees)
        locations = set()
        for cafe in cafees:
            if cafe.location:
                locations.add(cafe.location)
        prices = []
        for cafe in cafees:
            if cafe.coffee_price:
                try:
                    clean_price = re.sub(r'[^\d.]', '', cafe.coffee_price)
                    if clean_price:
                        prices.append(float(clean_price))
                except (ValueError, AttributeError):
                    continue
        avg_price = sum(prices) / len(prices) if prices else 0
        stats = {
            "total": total_cafes,
            "areas": len(locations),
            "avg_price": round(avg_price, 2)
        }
        shops = [cafe.to_dict() for cafe in cafees]

        print(f"Found {len(shops)} cafes")
        if shops:
            print(f"First cafe: {shops[0]['name']} - {shops[0]['location']}")

        return render_template("index.html", shops=shops, stats=stats)
    except Exception as e:
        print(f"Error: {e}")
        return render_template("index.html", shops=[], stats={"total": 0, "areas": 0, "avg_price": 0})


@app.route("/add", methods=["GET", "POST"])
def add_shop():
    if request.method == "POST":  # ✅ FIXED: "POST" (uppercase)
        try:
            # ✅ FIXED: Proper boolean handling
            has_toilet = True if request.form.get('has_toilet') else False
            has_wifi = True if request.form.get('has_wifi') else False
            has_sockets = True if request.form.get('has_sockets') else False
            can_take_calls = True if request.form.get('can_take_calls') else False
            
            cafe = Cafe(
                name=request.form.get('name', '').strip(),
                map_url=request.form.get('map_url', '').strip(),
                img_url=request.form.get('img_url', '').strip(),
                location=request.form.get('location', '').strip(),
                seats=request.form.get('seats', '').strip(),
                has_toilet=has_toilet,
                has_wifi=has_wifi,
                has_sockets=has_sockets,
                can_take_calls=can_take_calls,
                coffee_price=request.form.get('coffee_price', '').strip()
            )

            if not cafe.name or not cafe.location:
                flash("Name and Location are required fields.", "error")
                return redirect(url_for('add_shop'))
                
            db.session.add(cafe)
            db.session.commit()
            flash(f"Successfully added {cafe.name} to the database!", "success")
            return redirect(url_for('index'))
            
        except Exception as e:
            flash(f'Error adding cafe: {str(e)}', 'danger')
            return render_template('add_shop.html')
            
    return render_template('add_shop.html')


@app.route("/edit/<int:cafe_id>", methods=["GET", "POST"])
def edit_shop(cafe_id):
    cafe = db.session.get(Cafe, cafe_id)
    if not cafe:
        flash("cafe not found", "danger")
        return redirect(url_for("index"))
        
    if request.method == "POST":  # ✅ FIXED: "POST" (uppercase)
        try:
            cafe.name = request.form.get("name", "").strip()
            cafe.map_url = request.form.get("map_url", "").strip()
            cafe.img_url = request.form.get("img_url", "").strip()  # ✅ FIXED: Removed duplicate
            cafe.location = request.form.get("location", "").strip()
            cafe.seats = request.form.get("seats", "").strip()
            
            # ✅ FIXED: Proper boolean handling
            cafe.has_toilet = True if request.form.get("has_toilet") else False
            cafe.has_wifi = True if request.form.get("has_wifi") else False
            cafe.has_sockets = True if request.form.get("has_sockets") else False
            cafe.can_take_calls = True if request.form.get("can_take_calls") else False
            
            cafe.coffee_price = request.form.get("coffee_price", "").strip()

            db.session.commit()
            flash("Cafe updated successfully", "success")  # ✅ FIXED: Removed extra "fully"
            return redirect(url_for("index"))  # ✅ FIXED: Removed extra parentheses
            
        except Exception as e:
            flash(f"Error updating cafe: {str(e)}", "danger")
            
    return render_template("edit_shop.html", shop=cafe.to_dict())


@app.route("/delete/<int:cafe_id>", methods=["GET", "POST"])  # ✅ FIXED: Added methods
def delete_shop(cafe_id):
    try:
        cafe = db.session.get(Cafe, cafe_id)
        if cafe:
            db.session.delete(cafe)
            db.session.commit()
            flash("Cafe deleted successfully", "success")
        else:
            flash("cafe not found", "danger")
    except Exception as e:
        flash(f"error deleting cafe: {str(e)}", "danger")
    
    return redirect(url_for("index"))


@app.route("/api/cafes")
def api_cafes():
    cafes = db.session.execute(db.select(Cafe).order_by(Cafe.name)).scalars().all()
    return jsonify([cafe.to_dict() for cafe in cafes])


if __name__ == "__main__":
    app.run(debug=True)