from flask import Flask, make_response, render_template, request, redirect, url_for, session
import mysql.connector
from flask import flash
from datetime import datetime,date
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4 , landscape
from reportlab.lib import colors
from reportlab.lib.units import cm
from flask import send_file
import os
import io
from datetime import date
from config import Config
from auth import auth_bp
from werkzeug.security import generate_password_hash, check_password_hash
from flask import abort



app = Flask(__name__)
app.secret_key = "secretkey"
#app.secret_key = 'retribusi_secret_key'
app.secret_key = 'parkir_secret'
app.config.from_object('config')
app.secret_key = app.config['SECRET_KEY']


# CONFIG DATABASE
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = ''
app.config['MYSQL_DB'] = 'db_retribusi'

# register blueprint auth
app.register_blueprint(auth_bp)

# ====== ERROR HANDLER ======
@app.errorhandler(403)
def forbidden(e):
    return render_template("403.html"), 403

@app.errorhandler(404)
def not_found(e):
    return render_template("404.html"), 404

@app.errorhandler(500)
def server_error(e):
    return render_template("500.html"), 500



# ========= Menu Dashboard ========
@app.route("/", methods=["GET"])
def dashboard():
    if 'login' not in session:
        return redirect(url_for('auth.login'))
    
    # contoh pembatasan
    if session.get('role') not in ['admin', 'petugas']:
        abort(403)
    
    db = mysql.connector.connect(
        host="localhost",
        user="root",
        password="",
        database="db_retribusi"
    )

    cursor = db.cursor(dictionary=True, buffered=True)

    

    tanggal_awal = request.args.get('tanggal_awal')
    today = date.today()
    

    # ===== TOTAL RETRIBUSI =====
    query_retribusi = """SELECT tanggal, dewasa, anak, kategori_rombongan, total 
    FROM penarikan_retribusi"""

    params = []

    if tanggal_awal:
        query_retribusi += " WHERE tanggal = %s"
        params.append(tanggal_awal)
    else:
        query_retribusi += " WHERE tanggal = %s"
        params.append(today)

    query_retribusi += " ORDER BY tanggal DESC"


    cursor.execute(query_retribusi, params)
    detail_retribusi = cursor.fetchall()

    total_dewasa = sum(row['dewasa'] for row in detail_retribusi)
    total_anak = sum(row['anak'] for row in detail_retribusi)
    total_retribusi_detail = sum(row["total"] for row in detail_retribusi)

    # ===== TOTAL PARKIR =====
    query_parkir = """
    SELECT tanggal, motor, mobil, bus, truck, total FROM parkir
    """

    params_parkir = []

    if tanggal_awal:
        query_parkir += " WHERE tanggal = %s"
        params_parkir.append(tanggal_awal)
    else:
        query_parkir += "WHERE tanggal = %s"
        params_parkir.append(today)

    query_parkir += "ORDER BY tanggal DESC"

    cursor.execute(query_parkir, params_parkir)
    detail_parkir = cursor.fetchall()

    total_motor = sum(row['motor'] for row in detail_parkir)
    total_mobil = sum(row['mobil'] for row in detail_parkir)
    total_bus = sum(row['bus'] for row in detail_parkir)
    total_truck = sum(row['truck'] for row in detail_parkir)
    total_parkir_detail = sum(row["total"] for row in detail_parkir)
    #======= TOTAL =======

    total_keseluruhan_detail = total_retribusi_detail + total_parkir_detail
    grand_total = total_retribusi_detail + total_parkir_detail

    cursor.close()
    db.close()

    return render_template(
        "dashboard.html",
        detail_retribusi=detail_retribusi,
        detail_parkir=detail_parkir,
        total_retribusi_detail=total_retribusi_detail,
        total_dewasa=total_dewasa,
        total_anak=total_anak,
        total_motor=total_motor,
        total_mobil=total_mobil,
        total_bus=total_bus,
        total_truck=total_truck,
        total_parkir_detail=total_parkir_detail,
        total_keseluruhan_detail=total_keseluruhan_detail,
        grand_total=grand_total,
        tanggal_awal=tanggal_awal,
        today=today
    )



db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="",
    database="db_retribusi",
    autocommit=True
)

cursor = db.cursor(dictionary=True, buffered=True)


HARI_ID = {
    0: "Senin",
    1: "Selasa",
    2: "Rabu",
    3: "Kamis",
    4: "Jumat",
    5: "Sabtu",
    6: "Minggu",
}





#  ROUTE REGISTER 
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        fullname = request.form['fullname']
        email = request.form['email']
        password = request.form['password']
        confirm = request.form['confirm_password']

        if password != confirm:
            flash("Password tidak sama!")
            return redirect(url_for('register'))

        db = mysql.connector.connect(
            host="localhost",
            user="root",
            password="",
            database="db_retribusi"
        )
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE email=%s", (email,))
        if cursor.fetchone():
            flash("Email sudah terdaftar!")
            cursor.close()
            db.close()
            return redirect(url_for('register'))

        hash_pw = generate_password_hash(password)
        cursor.execute(
            "INSERT INTO users (fullname, email, password) VALUES (%s, %s, %s)",
            (fullname, email, hash_pw)
        )
        db.commit()
        cursor.close()
        db.close()

        flash("Registrasi berhasil, silakan login")
        return redirect(url_for('login'))

    return render_template("register.html")


# ROUTE LOGIN 
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form['email']
        password = request.form['password']

        db = mysql.connector.connect(
            host="localhost",
            user="root",
            password="",
            database="db_retribusi"
        )
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE email=%s", (email,))
        user = cursor.fetchone()
        cursor.close()
        db.close()

        if user and check_password_hash(user['password'], password):
            session['login'] = True
            session['user_id'] = user['id']
            session['fullname'] = user['fullname']
            session['email'] = user['email']
            return redirect(url_for('dashboard'))
        else:
            flash("Email atau password salah!")
            return redirect(url_for('login'))

    return render_template("login.html")

# ROUTE LOG OUT
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for('login'))



# fungsi bantu 
def hitung_rombongan(total_orang):
    if total_orang <= 15:
        return '0–15 orang', 52000
    elif total_orang <= 30:
        return '16–30 orang', 87000
    elif total_orang <= 50:
        return '31–50 orang', 164000
    elif total_orang <= 75:
        return '51–75 orang', 267000
    elif total_orang <= 100:
        return '76–100 orang', 392000
    else:
        return 'Lebih dari 100', 392000



def format_range_tanggal(tgl_awal, tgl_akhir):
    if tgl_awal and not tgl_akhir:
        d = datetime.strptime(tgl_awal, "%Y-%m-%d")
        return d.strftime("%d %B %Y")

    if not tgl_awal and not tgl_akhir:
        return "-"

    d1 = datetime.strptime(tgl_awal, "%Y-%m-%d")
    d2 = datetime.strptime(tgl_akhir, "%Y-%m-%d")

    if d1.month == d2.month and d1.year == d2.year:
        return f"{d1.day} – {d2.day} {d1.strftime('%B %Y')}"
    else:
        return f"{d1.strftime('%d %B %Y')} – {d2.strftime('%d %B %Y')}"

def tanggal_penarikan_dari_data(data):
    if not data:
        return "-"

    tanggal_list = [row["tanggal"] for row in data]

    tgl_awal = min(tanggal_list)
    tgl_akhir = max(tanggal_list)

    if tgl_awal == tgl_akhir:
        return tgl_awal.strftime("%d %B %Y")

    if tgl_awal.month == tgl_akhir.month and tgl_awal.year == tgl_akhir.year:
        return f"{tgl_awal.day} – {tgl_akhir.day} {tgl_awal.strftime('%B %Y')}"

    return f"{tgl_awal.strftime('%d %B %Y')} – {tgl_akhir.strftime('%d %B %Y')}"



#cursor=db.cursor(dictionary=True)

#================
# FORM PENARIKAN
#================

@app.route("/penarikan", methods=["GET", "POST"])
def penarikan():
    db = mysql.connector.connect(
        host="localhost",
        user="root",
        password="",
        database="db_retribusi"
    )

    cursor = db.cursor(dictionary=True, buffered=True)

    if request.method == 'POST':
        jenis = request.form['jenis_penarikan']
        tanggal = request.form["tanggal"]
        keterangan = request.form.get('keterangan')

        #============
        # JENIS INDIVIDU
        #============

        if jenis == 'individu':
            dewasa = int(request.form["dewasa"])
            anak = int(request.form["anak"])
            tarif_dewasa = float(request.form["tarif_dewasa"])
            tarif_anak = float(request.form["tarif_anak"])

            total_orang = dewasa + anak
            total = (dewasa * tarif_dewasa) + (anak * tarif_anak)
            cursor.execute("""
            INSERT INTO penarikan_retribusi (
                tanggal,
                jenis_penarikan,
                dewasa,
                anak,
                tarif_dewasa,
                tarif_anak,
                total_orang,
                kategori_rombongan,
                total,
                keterangan
            ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """, (
                tanggal,
                'individu',
                dewasa,
                anak,
                tarif_dewasa,
                tarif_anak,
                total_orang,
                None,
                total,
                keterangan
            ))


            #==========
            # JIKA ROMBONGAN
            #==========

        else:
            total_orang = int(request.form.get('total_orang') or 0)
            kategori_rombongan, total = hitung_rombongan(total_orang)

            #total_orang = 15
            #tarif_rombongan = 52000
            #total = tarif_rombongan
        #kategori_rombongan = None
        #if jenis == 'rombongan' and total_orang <= 15:
            #kategori_rombongan = 'Rombongan 0–15 Orang'
        #else:
            #total = (dewasa * tarif_dewasa) + (anak * tarif_anak)

            cursor.execute("""
            INSERT INTO penarikan_retribusi (
                tanggal,
                jenis_penarikan,
                dewasa,
                anak,
                tarif_dewasa,
                tarif_anak,
                total_orang,
                kategori_rombongan,
                total,
                keterangan
            ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """, (
                tanggal,
                'rombongan',
                0,
                0,
                0,
                0,
                total_orang,
                kategori_rombongan,
                total,
                keterangan
            ))

        db.commit()
        cursor.close()
        db.close()

        flash('Data berhasil Disimpan', 'success')
        return redirect("/laporan")
    return render_template("penarikan.html")
#==================
# LAPORAN PENARIKAN
#==================

@app.route("/laporan")
def laporan():
    db = mysql.connector.connect(
        host="localhost",
        user="root",
        password="",
        database="db_retribusi"
    )

    cursor = db.cursor(dictionary=True, buffered=True)    
    tanggal = request.args.get('tanggal')
    query = ("""
        SELECT id, tanggal,jenis_penarikan, dewasa, anak, total_orang, kategori_rombongan, total, keterangan
        FROM penarikan_retribusi 
    """)

    params = []

    if tanggal :
        query += "WHERE tanggal =%s"
        params.append(tanggal)

    query += "ORDER BY tanggal DESC, id DESC"

    cursor.execute(query,tuple(params))
    data = cursor.fetchall()
    # hitung jumlah keseluruhan 
    total_keseluruhan = sum(row['total'] for row in data)

    cursor.close()
    db.close()

    return render_template("laporan.html", data=data, tanggal=tanggal, total_keseluruhan=total_keseluruhan)
#================
# EDIT PENARIKAN
#================

@app.route('/edit/<int:id>', methods=['GET','POST'])
def edit(id):
    db = mysql.connector.connect(
        host="localhost",
        user="root",
        password="",
        database="db_retribusi"
    )

    cursor = db.cursor(dictionary=True, buffered=True)
    cursor.execute("SELECT * FROM penarikan_retribusi WHERE id=%s", (id,))
    data=cursor.fetchone()

    if request.method == "POST":
        tanggal = request.form["tanggal"]
        jenis = request.form['jenis_penarikan']
        keterangan = request.form["keterangan"]

        if jenis == 'individu':
            dewasa = int(request.form["dewasa"])
            anak = int(request.form["anak"])
            tarif_dewasa = float(request.form["tarif_dewasa"])
            tarif_anak = float(request.form["tarif_anak"])

            total_orang = dewasa + anak
            total = (dewasa * tarif_dewasa) + (anak * tarif_anak)

            cursor.execute("""
                UPDATE penarikan_retribusi SET
                tanggal=%s,
                jenis_penarikan='individu',           
                dewasa=%s,
                anak=%s,
                tarif_dewasa=%s,
                tarif_anak=%s,
                total_orang=%s,
                kategori_rombongan=NULL,
                total=%s,
                keterangan=%s
                WHERE id=%s
            """, (
            tanggal,
            dewasa,
            anak,
            tarif_dewasa,
            tarif_anak,
            total_orang,
            total,
            keterangan,
            id
            ))
        else:
            total_orang = int(request.form.get('total_orang') or 0)
            kategori_rombongan, total = hitung_rombongan(total_orang)


            cursor.execute("""
                UPDATE penarikan_retribusi SET
                tanggal=%s,
                jenis_penarikan='rombongan',
                dewasa=0,
                anak=0,
                tarif_dewasa=0,
                tarif_anak=0,
                total_orang=%s,
                kategori_rombongan=%s,
                total=%s,
                keterangan=%s
                WHERE id=%s
            """, (
                tanggal, total_orang,
                kategori_rombongan, total,
                keterangan, id
            ))

        db.commit()
        cursor.close()
        db.close()
        return redirect(url_for("laporan"))

    return render_template("edit.html", data=data)

#========================
#        HAPUS data
#========================

@app.route("/hapus/<int:id>")
def hapus(id):
    db = mysql.connector.connect(
        host="localhost",
        user="root",
        password="",
        database="db_retribusi"
    )

    cursor = db.cursor(dictionary=True, buffered=True)
    cursor.execute("DELETE FROM penarikan_retribusi WHERE id=%s", (id,))
    db.commit()
    cursor.close()
    db.close()

    flash('Data Berhasil Dihapus', 'success')
    return redirect(url_for("laporan"))

@app.route("/retribusi")
def menu_retribusi():
    return render_template("menu_retribusi.html")

# Menu Retribusi Parkir
def get_tarif(jenis):
    tarif = {
        'motor': 5000,
        'mobil': 10000,
        'bus': 13000,
        'truk': 15000
    }
    return tarif.get(jenis, 0)

def to_int(val):
    try:
        return int(val)
    except (TypeError, ValueError):
        return 0


@app.route('/parkir', methods=['GET', 'POST'])
def parkir():
    db = mysql.connector.connect(
        host="localhost",
        user="root",
        password="",
        database="db_retribusi"
    )

    cursor = db.cursor(dictionary=True, buffered=True)
    if request.method == 'POST':
        tanggal = request.form['tanggal']

        motor = to_int(request.form.get('motor'))
        mobil = to_int(request.form.get('mobil'))
        bus   = to_int(request.form.get('bus'))
        truck = to_int(request.form.get('truck'))

        TARIF = {
            'motor': 5000,
            'mobil': 10000,
            'bus': 13000,
            'truck': 15000
        }

        total = (
            motor * TARIF['motor'] +
            mobil * TARIF['mobil'] +
            bus   * TARIF['bus'] +
            truck * TARIF['truck']
        )

        keterangan = request.form.get('keterangan')

        sql = """
        INSERT INTO parkir
        (tanggal, motor, mobil, bus, truck,
         tarif_motor, tarif_mobil, tarif_bus, tarif_truck,
         total, keterangan)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """

        cursor.execute(sql, (
            tanggal, motor, mobil, bus, truck,
            TARIF['motor'], TARIF['mobil'], TARIF['bus'], TARIF['truck'],
            total, keterangan
        ))

        db.commit()
        cursor.close()
        db.close()

        return redirect(url_for('laporan_parkir'))

    return render_template('parkir.html')


@app.route('/laporan_parkir')
def laporan_parkir():
    db = mysql.connector.connect(
        host="localhost",
        user="root",
        password="",
        database="db_retribusi"
    )

    cursor = db.cursor(dictionary=True, buffered=True)
    tanggal = request.args.get("tanggal")

    # Ambil semua data parkir
    query = """
             SELECT id, tanggal, motor, mobil, bus, truck,
            total FROM parkir
             """
    params = []
    
    if tanggal :
        query += "WHERE tanggal =%s"
        params.append(tanggal)

    query += "ORDER BY tanggal DESC, id DESC"

    cursor.execute(query, tuple(params))
    data_parkir = cursor.fetchall()

    total_keseluruhan = sum(row['total'] or 0 for row in data_parkir)
    cursor.close()
    db.close()

    # Hitung total keseluruhan
    #cursor.execute("SELECT SUM(total) AS grand_total FROM parkir")
    #result = cursor.fetchone()
    #grand_total = result['grand_total'] or 0

    return render_template(
        'laporan_parkir.html',
        data_parkir=data_parkir,
        tanggal=tanggal,
        total_keseluruhan=total_keseluruhan
    )


@app.route('/edit_parkir/<int:id>', methods=['GET', 'POST'])
def edit_parkir(id):
    db = mysql.connector.connect(
        host="localhost",
        user="root",
        password="",
        database="db_retribusi"
    )

    cursor = db.cursor(dictionary=True, buffered=True)
    # ===== AMBIL DATA PARKIR =====
    cursor.execute("SELECT * FROM parkir WHERE id = %s", (id,))
    data = cursor.fetchone()

    if not data:
        flash("Data parkir tidak ditemukan", "danger")
        return redirect(url_for('laporan_parkir'))

    # ===== PROSES UPDATE =====
    if request.method == 'POST':
        motor = int(request.form.get('motor') or 0)
        mobil = int(request.form.get('mobil') or 0)
        bus = int(request.form.get('bus') or 0)
        truck = int(request.form.get('truck') or 0)

        tarif_motor = int(request.form.get('tarif_motor') or 0)
        tarif_mobil = int(request.form.get('tarif_mobil') or 0)
        tarif_bus = int(request.form.get('tarif_bus') or 0)
        tarif_truck = int(request.form.get('tarif_truck') or 0)

        keterangan = request.form.get('keterangan')

        total = (
            motor * tarif_motor +
            mobil * tarif_mobil +
            bus * tarif_bus +
            truck * tarif_truck
        )

        cursor.execute("""
            UPDATE parkir SET
                motor = %s,
                mobil = %s,
                bus = %s,
                truck = %s,
                tarif_motor = %s,
                tarif_mobil = %s,
                tarif_bus = %s,
                tarif_truck = %s,
                total = %s,
                keterangan = %s
            WHERE id = %s
        """, (
            motor, mobil, bus, truck,
            tarif_motor, tarif_mobil, tarif_bus, tarif_truck,
            total, keterangan, id
        ))

        db.commit()
        cursor.close()
        db.close()

        flash("Data parkir berhasil diperbarui", "success")
        return redirect(url_for('laporan_parkir'))

    # ===== TAMPILKAN FORM EDIT =====
    return render_template('edit_parkir.html', data=data)



    # GET DATA
    #cursor.execute("SELECT * FROM parkir WHERE id = %s", (id,))
    #data = cursor.fetchone()

    #return render_template('edit_parkir.html', data=data)




@app.route('/hapus_parkir/<int:id>', methods=['POST'])
def hapus_parkir(id):
    db = mysql.connector.connect(
        host="localhost",
        user="root",
        password="",
        database="db_retribusi"
    )

    cursor = db.cursor(dictionary=True, buffered=True)
    cursor.execute("DELETE FROM parkir WHERE id = %s", (id,))
    db.commit()
    cursor.close()
    db.close()
    return redirect(url_for('laporan_parkir'))

# ========== Data Karcis ========

@app.route("/input_karcis", methods=["GET", "POST"])
def input_karcis():
    db = mysql.connector.connect(
        host="localhost",
        user="root",
        password="",
        database="db_retribusi"
    )

    cursor = db.cursor(dictionary=True, buffered=True)

    if request.method == "POST":
        tanggal = request.form.get("tanggal")
        jenis_penarikan = request.form.get("jenis_penarikan")
        nomor_awal = int(request.form.get("nomor_awal"))
        nomor_akhir = int(request.form.get("nomor_akhir"))
        petugas = request.form.get("petugas")

        # ================= VALIDASI =================
        if int(nomor_awal) > int(nomor_akhir):
            flash("Nomor karcis awal tidak boleh lebih besar dari nomor akhir!", "danger")
            return redirect(url_for("input_karcis"))

        # ================= INSERT DB =================
        query = """
            INSERT INTO karcis (tanggal, jenis_penarikan, nomor_awal, nomor_akhir, petugas)
            VALUES (%s, %s, %s, %s, %s)
        """
        cursor.execute(query, (tanggal, jenis_penarikan, nomor_awal, nomor_akhir, petugas))
        db.commit()
        cursor.close()
        db.close()

        flash("Data karcis berhasil disimpan!", "success")
        return redirect(url_for("input_karcis"))

    return render_template("input_karcis.html")

# ====== karcis kembali =======
@app.route("/input_karcis_kembali", methods=["GET", "POST"])
def input_karcis_kembali():

    db = mysql.connector.connect(
        host="localhost",
        user="root",
        password="",
        database="db_retribusi"
    )

    cursor = db.cursor(dictionary=True, buffered=True)

    if request.method == "POST":
        tanggal = request.form.get("tanggal")
        jenis_penarikan = request.form.get("jenis_penarikan")
        nomor_awal = int(request.form.get("nomor_awal"))
        nomor_akhir = int(request.form.get("nomor_akhir"))
        petugas = request.form.get("petugas")

        # ================= VALIDASI RANGE =================
        if nomor_awal > nomor_akhir:
            flash("Nomor awal tidak boleh lebih besar dari nomor akhir!", "danger")
            return redirect(url_for("input_karcis_kembali"))

        # ================= HITUNG JUMLAH KEMBALI =================
        jumlah_kembali = nomor_akhir - nomor_awal + 1

        # ================= TOTAL KARCIS KELUAR =================
        cursor.execute("""
            SELECT IFNULL(SUM(nomor_akhir - nomor_awal + 1), 0) AS total_keluar
            FROM karcis
            WHERE tanggal = %s
              AND jenis_penarikan = %s
        """, (tanggal, jenis_penarikan))

        total_keluar = cursor.fetchone()["total_keluar"]

        # ================= TOTAL KARCIS KEMBALI SEBELUMNYA =================
        cursor.execute("""
            SELECT IFNULL(SUM(nomor_akhir - nomor_awal + 1), 0) AS total_kembali
            FROM karcis_kembali
            WHERE tanggal = %s
              AND jenis_penarikan = %s
        """, (tanggal, jenis_penarikan))

        total_kembali_sebelumnya = cursor.fetchone()["total_kembali"]

        # ================= VALIDASI FINAL =================
        if total_kembali_sebelumnya + jumlah_kembali > total_keluar:
            flash("Jumlah karcis kembali melebihi karcis keluar!", "danger")
            return redirect(url_for("input_karcis_kembali"))

        # ================= SIMPAN DATABASE =================
        cursor.execute("""
            INSERT INTO karcis_kembali 
            (tanggal, jenis_penarikan, nomor_awal, nomor_akhir, jumlah_terjual, petugas)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (
            tanggal,
            jenis_penarikan,
            nomor_awal,
            nomor_akhir,
            jumlah_kembali,
            petugas
        ))

        db.commit()
        cursor.close()
        db.close()

        flash("Data karcis kembali berhasil disimpan.", "success")
        return redirect(url_for("input_karcis_kembali"))

    return render_template("input_karcis_kembali.html")


# ========== Laporan karcis =======

@app.route("/laporan_karcis")
def laporan_karcis():
    db = mysql.connector.connect(
        host="localhost",
        user="root",
        password="",
        database="db_retribusi"
    )
    cursor = db.cursor(dictionary=True, buffered=True)

    tanggal_awal = request.args.get("tanggal_awal")
    tanggal_akhir = request.args.get("tanggal_akhir")
    jenis_karcis = request.args.get("jenis_karcis")  # Ambil input jenis karcis

    query = """
        SELECT
            k.tanggal,
            k.jenis_penarikan AS jenis_karcis,
            k.nomor_awal AS keluar_awal,
            k.nomor_akhir AS keluar_akhir,
            (k.nomor_akhir - k.nomor_awal + 1) AS total_keluar,
            kk.nomor_awal AS kembali_awal,
            kk.nomor_akhir AS kembali_akhir,
            IFNULL((kk.nomor_akhir - kk.nomor_awal + 1), 0) AS total_terjual,
            (
                (k.nomor_akhir - k.nomor_awal + 1)
                - IFNULL((kk.nomor_akhir - kk.nomor_awal + 1), 0)
            ) AS sisa
        FROM karcis k
        LEFT JOIN karcis_kembali kk
            ON k.tanggal = kk.tanggal
            AND k.jenis_penarikan = kk.jenis_penarikan
        WHERE 1=1
    """

    params = []

    # Filter tanggal
    if tanggal_awal and tanggal_akhir:
        query += " AND k.tanggal BETWEEN %s AND %s"
        params.extend([tanggal_awal, tanggal_akhir])

    # Filter jenis karcis sesuai input
    if jenis_karcis:
        query += " AND k.jenis_penarikan = %s"
        params.append(jenis_karcis)

    query += " ORDER BY k.tanggal ASC"

    cursor.execute(query, params)
    laporan = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template("laporan_karcis.html", laporan=laporan)




# ===========  PDF =============
@app.route("/export_dashboard_pdf")
def export_dashboard_pdf():
    tanggal_awal = request.args.get('tanggal_awal')
    tanggal_akhir = request.args.get('tanggal_akhir')

    cursor = db.cursor(dictionary=True)

    # ================= RETRIBUSI =================
    query_retribusi = """
        SELECT tanggal, dewasa, anak, kategori_rombongan, total
        FROM penarikan_retribusi
    """
    params = []

    if tanggal_awal and tanggal_akhir:
        query_retribusi += " WHERE tanggal BETWEEN %s AND %s"
        params.extend([tanggal_awal, tanggal_akhir])

    query_retribusi += " ORDER BY tanggal ASC"
    cursor.execute(query_retribusi, tuple(params))
    detail_retribusi = cursor.fetchall()

    if detail_retribusi:
        tanggal_awal_penarikan = min(row["tanggal"] for row in detail_retribusi)
        tanggal_akhir_penarikan = max(row["tanggal"] for row in detail_retribusi)
        tanggal_penarikan = (
            f"{tanggal_awal_penarikan.strftime('%d-%m-%Y')} "
            f"s/d {tanggal_akhir_penarikan.strftime('%d-%m-%Y')}"
        )
    else:
        tanggal_penarikan = "-"

    total_retribusi = sum(row["total"] for row in detail_retribusi)

    # ================= PARKIR =================
    query_parkir = """
        SELECT tanggal, motor, mobil, bus, truck, total
        FROM parkir
    """
    params = []

    if tanggal_awal and tanggal_akhir:
        query_parkir += " WHERE tanggal BETWEEN %s AND %s"
        params.extend([tanggal_awal, tanggal_akhir])

    query_parkir += " ORDER BY tanggal ASC"
    cursor.execute(query_parkir, tuple(params))
    detail_parkir = cursor.fetchall()

    total_parkir = sum(row["total"] for row in detail_parkir)

    grand_total = total_retribusi + total_parkir
    cursor.close()

    # ================= PDF =================
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=2*cm,
        leftMargin=2*cm,
        topMargin=2*cm,
        bottomMargin=2*cm
    )

    styles = getSampleStyleSheet()
    elements = []

    # ================= JUDUL =================
    elements.append(Paragraph("<b>DINAS PARIWISATA</b>", styles['Title']))
    elements.append(Spacer(1, 8))
    elements.append(Paragraph(
        "LAPORAN RETRIBUSI WISATA DAN PARKIR",
        styles['Heading2']
    ))
    elements.append(Spacer(1, 10))
    elements.append(Paragraph(
        f"Tanggal Penarikan : {tanggal_penarikan}",
        styles['Normal']
    ))
    elements.append(Spacer(1, 20))

    # ================= TABEL RETRIBUSI =================
    elements.append(Paragraph("<b>DETAIL RETRIBUSI WISATA</b>", styles['Heading3']))
    elements.append(Spacer(1, 8))

    table_retribusi = [
        ["No", "Hari", "Tanggal", "Dewasa", "Anak", "Jumlah Rombongan", "Total (Rp)"]
    ]

    for i, row in enumerate(detail_retribusi, start=1):
        hari = HARI_ID[row["tanggal"].weekday()]
        table_retribusi.append([
            i,
            hari,
            row["tanggal"].strftime("%d-%m-%Y"),
            row["dewasa"],
            row["anak"],
            row["kategori_rombongan"] or "-",
            f"{row['total']:,}"
        ])

    t1 = Table(
        table_retribusi,
        repeatRows=1,
        colWidths=[1*cm, 2.5*cm, 3*cm, 2*cm, 2*cm, 3.5*cm, 3*cm]
    )
    t1.setStyle(TableStyle([
        ("GRID", (0,0), (-1,-1), 1, colors.black),
        ("BACKGROUND", (0,0), (-1,0), colors.lightgrey),
        ("ALIGN", (3,1), (-2,-1), "CENTER"),
        ("ALIGN", (-1,1), (-1,-1), "RIGHT"),
    ]))

    elements.append(t1)
    elements.append(Spacer(1, 15))
    elements.append(Paragraph(
        f"<b>Total Retribusi: Rp {total_retribusi:,}</b>",
        styles['Normal']
    ))
    elements.append(Spacer(1, 25))

    # ================= TABEL PARKIR =================
    elements.append(Paragraph("<b>DETAIL PARKIR</b>", styles['Heading3']))
    elements.append(Spacer(1, 8))

    table_parkir = [
        ["No", "Hari", "Tanggal", "Motor", "Mobil", "Bus", "Truk", "Total (Rp)"]
    ]

    for i, row in enumerate(detail_parkir, start=1):
        hari = HARI_ID[row["tanggal"].weekday()]
        table_parkir.append([
            i,
            hari,
            row["tanggal"].strftime("%d-%m-%Y"),
            row["motor"],
            row["mobil"],
            row["bus"],
            row["truck"],
            f"{row['total']:,}"
        ])

    t2 = Table(
        table_parkir,
        repeatRows=1,
        colWidths=[1*cm, 2.5*cm, 3*cm, 2*cm, 2*cm, 2*cm, 2*cm, 3*cm]
    )
    t2.setStyle(TableStyle([
        ("GRID", (0,0), (-1,-1), 1, colors.black),
        ("BACKGROUND", (0,0), (-1,0), colors.lightgrey),
        ("ALIGN", (3,1), (-2,-1), "CENTER"),
        ("ALIGN", (-1,1), (-1,-1), "RIGHT"),
    ]))

    elements.append(t2)
    elements.append(Spacer(1, 15))
    elements.append(Paragraph(
        f"<b>Total Parkir: Rp {total_parkir:,}</b>",
        styles['Normal']
    ))
    elements.append(Spacer(1, 20))

    # ================= GRAND TOTAL =================
    elements.append(Paragraph(
        f"<b>Grand Total: Rp {grand_total:,}</b>",
        styles['Heading2']
    ))

    doc.build(elements)
    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name="Laporan_Retribusi_Wisata_dan_Parkir.pdf",
        mimetype="application/pdf"
    )



# ========= export pdf tabel laporan karcis ==============
@app.route("/export_karcis_pdf")
def export_karcis_pdf():
   
    # ================= DATABASE =================
    db = mysql.connector.connect(
        host="localhost",
        user="root",
        password="",
        database="db_retribusi"
    )
    cursor = db.cursor(dictionary=True)

    query = """
        SELECT
            k.tanggal,
            DAYNAME(k.tanggal) AS hari,
            k.jenis_penarikan AS jenis_karcis,
            k.nomor_awal AS keluar_awal,
            k.nomor_akhir AS keluar_akhir,
            (k.nomor_akhir - k.nomor_awal + 1) AS total_keluar,
            kk.nomor_awal AS kembali_awal,
            kk.nomor_akhir AS kembali_akhir,
            IFNULL((kk.nomor_akhir - kk.nomor_awal + 1), 0) AS total_kembali,
            ((k.nomor_akhir - k.nomor_awal + 1)
              - IFNULL((kk.nomor_akhir - kk.nomor_awal + 1), 0)) AS sisa
        FROM karcis k
        LEFT JOIN karcis_kembali kk
            ON k.tanggal = kk.tanggal
            AND k.jenis_penarikan = kk.jenis_penarikan
        ORDER BY k.tanggal ASC
    """
    cursor.execute(query)
    laporan = cursor.fetchall()
    cursor.close()
    db.close()

    # ================= PERIODE LAPORAN =================
    if laporan:
        tanggal_awal = min(row["tanggal"] for row in laporan)
        tanggal_akhir = max(row["tanggal"] for row in laporan)
        periode_laporan = (
            f"{tanggal_awal.strftime('%d %B %Y')} "
            f"s/d {tanggal_akhir.strftime('%d %B %Y')}"
        )
    else:
        periode_laporan = "-"

    # ================= PDF =================
    buffer = io.BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),   # 🔥 LANDSCAPE AGAR TIDAK TERPOTONG
        rightMargin=1.5*cm,
        leftMargin=1.5*cm,
        topMargin=1.5*cm,
        bottomMargin=1.5*cm
    )

    styles = getSampleStyleSheet()
    elements = []

    # ================= JUDUL =================
    elements.append(Paragraph("<b>DINAS PARIWISATA</b>", styles["Title"]))
    elements.append(Spacer(1, 6))
    elements.append(Paragraph("LAPORAN KARCIS KELUAR & KEMBALI", styles["Heading2"]))
    elements.append(Spacer(1, 4))
    elements.append(Paragraph(
        f"<b>Periode Laporan :</b> {periode_laporan}",
        styles["Normal"]
    ))
    elements.append(Spacer(1, 14))

    # ================= TABEL =================
    table_data = [[
        "No", "Hari", "Tanggal", "Jenis",
        "Karcis Keluar", "Karcis Kembali",
        "Jumlah Keluar", "Jumlah Kembali", "Sisa"
    ]]

    for i, row in enumerate(laporan, start=1):
        keluar_range = f"{row['keluar_awal']} - {row['keluar_akhir']}"
        kembali_range = (
            f"{row['kembali_awal']} - {row['kembali_akhir']}"
            if row["kembali_awal"] else "-"
        )

        table_data.append([
            i,
            row["hari"],
            row["tanggal"].strftime("%d-%m-%Y"),
            row["jenis_karcis"],
            keluar_range,
            kembali_range,
            row["total_keluar"],
            row["total_kembali"],
            row["sisa"]
        ])

    # 🔥 LEBAR KOLOM DIPERKECIL
    col_widths = [
        1*cm,   # No
        2.5*cm, # Hari
        3*cm,   # Tanggal
        3*cm,   # Jenis
        4.5*cm, # Keluar
        4.5*cm, # Kembali
        3*cm,   # Jml Keluar
        3*cm,   # Jml Kembali
        2.5*cm  # Sisa
    ]

    table = Table(table_data, colWidths=col_widths, repeatRows=1)

    table.setStyle(TableStyle([
        ("GRID", (0,0), (-1,-1), 0.5, colors.black),
        ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#2c3e50")),
        ("TEXTCOLOR", (0,0), (-1,0), colors.white),
        ("ALIGN", (0,0), (-1,0), "CENTER"),
        ("ALIGN", (0,1), (-1,-1), "CENTER"),
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
        ("FONTSIZE", (0,0), (-1,-1), 9),
        ("BOTTOMPADDING", (0,0), (-1,-1), 4),
        ("TOPPADDING", (0,0), (-1,-1), 4),
    ]))

    # Zebra stripe
    for i in range(1, len(table_data)):
        if i % 2 == 1:
            table.setStyle([
                ("BACKGROUND", (0,i), (-1,i), colors.whitesmoke)
            ])

    elements.append(table)

    # ================= BUILD =================
    doc.build(elements)
    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name="Laporan_Karcis_Keluar_dan_Kembali.pdf",
        mimetype="application/pdf"
    )


if __name__ == "__main__":
    app.run(debug=True)