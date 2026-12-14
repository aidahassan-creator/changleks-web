# =========================================
# .\.venv\Scripts\Activate.ps1
# =========================================

from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
from db import get_db_connection

app = Flask(__name__)

import os
from dotenv import load_dotenv

load_dotenv()

app.secret_key = os.getenv("SECRET_KEY")

# =========================================
# COVER PAGE
# =========================================
@app.route("/")
def index():
    return render_template("index.html")

# =========================================
# LOGIN PAGE
# =========================================
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        connection = get_db_connection()

        try:
            with connection.cursor() as cursor:

                cursor.execute(
                    "SELECT * FROM users WHERE email = %s",
                    (email,)
                )

                user = cursor.fetchone()

                # Akaun tidak ditemukan
                if not user:
                    flash("Akaun tidak ditemukan. Sila daftar akaun terlebih dahulu.")
                    return redirect(url_for("login"))

                # Semak kata laluan
                if not check_password_hash(user["password_hash"], password):
                    flash("Kata laluan tidak betul. Sila cuba lagi.")
                    return redirect(url_for("login"))

                # Semak status akaun
                if user["account_status"] != "aktif":
                    flash("Akaun anda tidak aktif. Sila hubungi pihak pengurusan.")
                    return redirect(url_for("login"))

                # Simpan session pengguna
                session["user_id"] = user["user_id"]
                session["email"] = user["email"]

                flash("Log masuk berjaya! Selamat datang ke Changleks.")

                # Bawa pengguna ke Dashboard
                return redirect(url_for("dashboard"))

        finally:
            connection.close()

    return render_template("login.html")

# =========================================
# REGISTER PAGE
# =========================================
@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        # Semak kata laluan
        if password != confirm_password:
            flash("Kata laluan tidak sepadan. Sila cuba lagi.")
            return redirect(url_for("register"))

        # Semak panjang kata laluan
        if len(password) < 8:
            flash("Kata laluan mestilah sekurang-kurangnya 8 aksara.")
            return redirect(url_for("register"))

        connection = get_db_connection()

        try:
            with connection.cursor() as cursor:

                # Semak e-mel sedia ada
                cursor.execute(
                    "SELECT user_id FROM users WHERE email = %s",
                    (email,)
                )

                existing_user = cursor.fetchone()

                if existing_user:
                    flash("E-mel ini telah didaftarkan. Sila log masuk.")
                    return redirect(url_for("register"))

                # Hash kata laluan
                password_hash = generate_password_hash(password)

                # Simpan akaun baharu
                cursor.execute(
                    """
                    INSERT INTO users (email, password_hash)
                    VALUES (%s, %s)
                    """,
                    (email, password_hash)
                )

                connection.commit()

            flash("Pendaftaran berjaya! Sila log masuk.")
            return redirect(url_for("login"))

        finally:
            connection.close()

    return render_template("register.html")

# =========================================
# DASHBOARD
# =========================================
@app.route("/dashboard")
def dashboard():

    # Pastikan pengguna sudah log masuk
    if "user_id" not in session:
        flash("Sila log masuk terlebih dahulu.")
        return redirect(url_for("login"))

    return render_template("dashboard.html")

# =========================================
# LOGOUT
# =========================================
@app.route("/logout")
def logout():

    session.clear()

    return render_template("logout.html")

# =========================================
# DICTIONARY SEARCH & DETAIL (AHLI 2)
# =========================================
def fetch_dictionary_words(query_text):
    cleaned = (query_text or "").strip().lower()
    if not cleaned:
        return []

    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT *
                FROM dictionary_words
                WHERE LOWER(word) = %s
                   OR LOWER(word) LIKE %s
                ORDER BY
                    CASE WHEN LOWER(word) = %s THEN 0 ELSE 1 END,
                    word ASC
                """,
                (cleaned, f"%{cleaned}%", cleaned),
            )
            return cursor.fetchall()
    finally:
        connection.close()


def fetch_all_dictionary_words():
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT * FROM dictionary_words ORDER BY word_id ASC")
            return cursor.fetchall()
    finally:
        connection.close()


def fetch_word_detail(word_id):
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT * FROM dictionary_words WHERE word_id = %s",
                (word_id,),
            )
            return cursor.fetchone()
    finally:
        connection.close()


@app.route("/search")
def search_word():
    if "user_id" not in session:
        flash("Sila log masuk terlebih dahulu.")
        return redirect(url_for("login"))

    query_text = request.args.get("q", "").strip()
    all_words = fetch_all_dictionary_words()
    results = fetch_dictionary_words(query_text) if query_text else []

    return render_template(
        "search_result.html",
        query=query_text,
        results=results,
        all_words=all_words,
    )


@app.route("/word/<int:word_id>")
def word_detail(word_id):
    if "user_id" not in session:
        flash("Sila log masuk terlebih dahulu.")
        return redirect(url_for("login"))

    word_data = fetch_word_detail(word_id)
    if not word_data:
        flash("Perkataan tidak ditemukan.")
        return redirect(url_for("search_word"))

        # REKOD SEJARAH PERKATAAN DILIHAT
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                INSERT INTO word_history (user_id, word_id)
                VALUES (%s, %s)
                ON DUPLICATE KEY UPDATE
                viewed_at = CURRENT_TIMESTAMP
            """, (session["user_id"], word_id))

        connection.commit()
    finally:
        connection.close()

    meaning_choice = request.args.get("meaning", "1")
    if meaning_choice not in ("1", "2"):
        meaning_choice = "1"

    return render_template(
        "word_detail.html",
        word_data=word_data,
        meaning_choice=meaning_choice,
    )


# =========================================
# NAVIGATION & INTERACTION
# =========================================

# =========================================
# LATEST WORDS / SEJARAH PERKATAAN
# =========================================
@app.route("/latest")
def latest_words():

    if "user_id" not in session:
        flash("Sila log masuk terlebih dahulu.")
        return redirect(url_for("login"))

    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT
                    h.word_id,
                    d.word,
                    d.meaning_1,
                    d.image_path,
                    h.viewed_at
                FROM word_history h
                JOIN dictionary_words d
                    ON h.word_id = d.word_id
                WHERE h.user_id = %s
                ORDER BY h.viewed_at DESC
            """, (session["user_id"],))

            latest_words = cursor.fetchall()
    finally:
        connection.close()

    return render_template(
        "latest.html",
        latest_words=latest_words
    )

# ABOUT CHANGLEKS
@app.route("/about")
def about():
    if "user_id" not in session:
        flash("Sila log masuk terlebih dahulu.")
        return redirect(url_for("login"))

    return render_template("about.html")


# USER GUIDE
@app.route("/guide")
def guide():
    if "user_id" not in session:
        flash("Sila log masuk terlebih dahulu.")
        return redirect(url_for("login"))

    return render_template("guide.html")


# =========================================
# FAVOURITE
# =========================================
@app.route("/favourite")
def favourite():

    if "user_id" not in session:
        flash("Sila log masuk terlebih dahulu.")
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            f.favourite_id,
            f.word_id,
            d.word,
            d.meaning_1,
            d.image_path
        FROM favourites f
        JOIN dictionary_words d
            ON f.word_id = d.word_id
        WHERE f.user_id = %s
        ORDER BY f.created_at DESC
    """, (session["user_id"],))

    favourite_words = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "favourite.html",
        favourite_words=favourite_words
    )

# TAMBAH FAVOURITE
@app.route("/add-favourite/<int:word_id>", methods=["POST"])
def add_favourite(word_id):

    if "user_id" not in session:
        flash("Sila log masuk terlebih dahulu.")
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT IGNORE INTO favourites (user_id, word_id)
        VALUES (%s, %s)
    """, (session["user_id"], word_id))

    connection.commit()

    cursor.close()
    connection.close()

    flash("Perkataan berjaya ditambah ke kegemaran!")
    return redirect(url_for("favourite"))

# BUANG FAVOURITE
@app.route("/remove-favourite/<int:word_id>", methods=["POST"])
def remove_favourite(word_id):

    if "user_id" not in session:
        flash("Sila log masuk terlebih dahulu.")
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("""
        DELETE FROM favourites
        WHERE user_id = %s AND word_id = %s
    """, (session["user_id"], word_id))

    connection.commit()

    cursor.close()
    connection.close()

    flash("Perkataan berjaya dibuang daripada kegemaran!")
    return redirect(url_for("favourite"))

# =========================================
# FEEDBACK 
# =========================================

@app.route("/feedback", methods=["GET", "POST"])
def feedback():

    if "user_id" not in session:
        flash("Sila log masuk terlebih dahulu.")
        return redirect(url_for("login"))

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        rating = request.form.get("rating")
        categories = request.form.getlist("category")
        message = request.form.get("message", "").strip()

        category = ", ".join(categories)

        if not name or not rating or not message:
            flash("Sila lengkapkan maklumat maklum balas.")
            return redirect(url_for("feedback"))

        connection = get_db_connection()

        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO feedback
                    (user_id, name, rating, category, message)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (
                        session["user_id"],
                        name,
                        int(rating),
                        category,
                        message
                    )
                )

                connection.commit()

            return render_template(
                "feedback.html",
                show_success=True,
                show_thanks=False
            )

        finally:
            connection.close()

    return render_template(
        "feedback.html",
        show_success=False,
        show_thanks=(request.args.get("page") == "thanks")
    )


# =========================================
# THANK YOU PAGE
# =========================================
@app.route("/thank-you")
def thank_you():

    if "user_id" not in session:
        return redirect(url_for("login"))

    return render_template("thank_you.html")

# =========================================
# RUN APPLICATION
# =========================================
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)