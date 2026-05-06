import pyodbc
import pandas as pd

def get_connection():
    # BAĞLANTI BİLGİLERİ
    server = 'SQL6029.site4now.net'
    database = 'db_ac8e70_bil2004murat'
    username = 'db_ac8e70_bil2004murat_admin'
    password = '1234murat*'
    
    # Hocam driver'a dikkat etmek gerek bazen çalışmada sorun çıkarabiliyor.
    conn_str = f"DRIVER={{SQL Server}};SERVER={server};DATABASE={database};UID={username};PWD={password}"
    return pyodbc.connect(conn_str)


def get_urunler():
    conn = get_connection()
    # JOIN kullanılarak kategori adları çekiliyo
    query = """
        SELECT U.UrunID, U.UrunAdi, U.Fiyat, U.StokMiktari, K.KategoriAdi 
        FROM URUN U
        JOIN KATEGORI K ON U.KategoriID = K.KategoriID
    """
    df = pd.read_sql(query, conn)
    conn.close()
    return df

def login_yap(eposta, sifre):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("EXEC SP_Login @Eposta=?, @Sifre=?", (eposta, sifre))
    kullanici = cursor.fetchone()
    conn.close()
    return kullanici

def urun_ekle(urun_adi, fiyat, stok, kategori_id):
    # ürün ekleme kısmı (CREATE) CRUD İŞLEMİ
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO URUN (UrunAdi, Fiyat, StokMiktari, KategoriID) VALUES (?, ?, ?, ?)", 
                           (urun_adi, fiyat, stok, kategori_id))
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(e)
            return False
    return False



def sepete_ekle_db(kullanici_id, urun_id):
    conn = get_connection()
    cursor = conn.cursor()
    # Ürünün aynısından sepette varsa sepetteki adetini arttırmak için yoksa sepete yeni ürün olarak ekliyor.
    cursor.execute("SELECT SepetID FROM SEPET WHERE KullaniciID=? AND UrunID=?", (kullanici_id, urun_id))
    var_mi = cursor.fetchone()
    if var_mi:
        cursor.execute("UPDATE SEPET SET Adet = Adet + 1 WHERE SepetID=?", (var_mi[0],))
    else:
        cursor.execute("INSERT INTO SEPET (KullaniciID, UrunID, Adet) VALUES (?, ?, 1)", (kullanici_id, urun_id))
    conn.commit()
    conn.close()

def sepeti_getir(kullanici_id):
    conn = get_connection()
    # Sepet ve Ürün tablolarını JOIN ile birlşetirip kullanıyoruz
    query = """
        SELECT S.SepetID, U.UrunID, U.UrunAdi, U.Fiyat, S.Adet, (U.Fiyat * S.Adet) as ToplamFiyat
        FROM SEPET S
        JOIN URUN U ON S.UrunID = U.UrunID
        WHERE S.KullaniciID = ?
    """
    df = pd.read_sql(query, conn, params=(kullanici_id,))
    conn.close()
    return df


def siparis_olustur_veritabanindan(kullanici_id):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        
        # Kullanıcının sepetini çekiyoruz
        cursor.execute("SELECT UrunID, Adet FROM SEPET WHERE KullaniciID=?", (kullanici_id,))
        sepet_icerigi = cursor.fetchall()
        
        if not sepet_icerigi: return False

        # Sipraiş oluşturma
        cursor.execute("INSERT INTO SIPARIS (KullaniciID, ToplamTutar) OUTPUT INSERTED.SiparisID VALUES (?, 0)", (kullanici_id,))
        siparis_id = cursor.fetchone()[0]
        
        # Trigger stok düşürme
        for item in sepet_icerigi:
            urun_id = item[0]
            adet = item[1]
            
            # Ürünün güncel fiyatını al
            cursor.execute("SELECT Fiyat FROM URUN WHERE UrunID=?", (urun_id,))
            fiyat = cursor.fetchone()[0]
            
            cursor.execute("""
                INSERT INTO SIPARIS_DETAY (SiparisID, UrunID, Adet, BirimFiyat)
                VALUES (?, ?, ?, ?)
            """, (siparis_id, urun_id, adet, fiyat))
            
        # 4. Prosedürü kullanılır sepeti temizler. 
        cursor.execute("EXEC SP_SiparisToplamGuncelle @SiparisID=?", (siparis_id,))
        cursor.execute("DELETE FROM SEPET WHERE KullaniciID=?", (kullanici_id,))
        
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(e)
        if conn: conn.rollback()
        return False



def tum_kullanicilari_getir():
    conn = get_connection()
    query = "SELECT KullaniciID, Ad, Soyad, Eposta, Rol FROM KULLANICI"
    df = pd.read_sql(query, conn)
    conn.close()
    return df

def kullanici_sil(kullanici_id):
    conn = get_connection()
    cursor = conn.cursor()
    # Not: İlişkili siparişleri etkilememesi için dikkatli olunmalı. 
    # Arkadaşının yazdığı ON DELETE CASCADE kuralı burada seni korur.
    cursor.execute("DELETE FROM KULLANICI WHERE KullaniciID = ?", (kullanici_id,))
    conn.commit()
    conn.close()

def sifre_guncelle(kullanici_id, yeni_sifre):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE KULLANICI SET Sifre = ? WHERE KullaniciID = ?", (yeni_sifre, kullanici_id))
    conn.commit()
    conn.close()

def kullanici_ekle(ad, soyad, eposta, sifre, rol):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO KULLANICI (Ad, Soyad, Eposta, Sifre, Rol) VALUES (?, ?, ?, ?, ?)", 
                   (ad, soyad, eposta, sifre, rol))
    conn.commit()
    conn.close()


def urun_guncelle(urun_id, yeni_ad, yeni_fiyat, yeni_stok, yeni_kategori):
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor()
            sorgu = """
                UPDATE URUN 
                SET UrunAdi = ?, Fiyat = ?, StokMiktari = ?, KategoriID = ? 
                WHERE UrunID = ?
            """
            cursor.execute(sorgu, (yeni_ad, yeni_fiyat, yeni_stok, yeni_kategori, urun_id))
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"Güncelleme Hatası: {e}")
            return False
    return False

def urun_sil(urun_id):
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor()
            # Eğer sepetlerde olan bir ürünü siliyorsak hata veriyor o yüzden önce sepetlerden ürünü siliyoruz.
            cursor.execute("DELETE FROM SEPET WHERE UrunID = ?", (urun_id,))
            
            # Sonra ürünü tamamen siliyoruz
            cursor.execute("DELETE FROM URUN WHERE UrunID = ?", (urun_id,))
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"Silme Hatası: {e}")
            return False
    return False