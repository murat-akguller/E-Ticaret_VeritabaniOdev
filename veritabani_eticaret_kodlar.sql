-- 1. KATEGORI TABLOSU
CREATE TABLE KATEGORI (
    KategoriID INT PRIMARY KEY IDENTITY(1,1),
    KategoriAdi NVARCHAR(100) NOT NULL UNIQUE
);
GO

-- 2. KULLANICI TABLOSU
CREATE TABLE KULLANICI (
    KullaniciID INT PRIMARY KEY IDENTITY(1,1),
    Ad NVARCHAR(50) NOT NULL,
    Soyad NVARCHAR(50) NOT NULL,
    Eposta NVARCHAR(100) NOT NULL UNIQUE,
    Sifre NVARCHAR(255) NOT NULL,
    Rol NVARCHAR(20) NOT NULL CHECK (Rol IN ('Admin', 'Müşteri'))
);
GO

-- 3. URUN TABLOSU
CREATE TABLE URUN (
    UrunID INT PRIMARY KEY IDENTITY(1,1),
    UrunAdi NVARCHAR(150) NOT NULL,
    Fiyat DECIMAL(18,2) NOT NULL CHECK (Fiyat > 0),
    StokMiktari INT NOT NULL DEFAULT 0 CHECK (StokMiktari >= 0),
    KategoriID INT,
    CONSTRAINT FK_Urun_Kategori FOREIGN KEY (KategoriID) REFERENCES KATEGORI(KategoriID)
);
GO

-- 4. SEPET TABLOSU (Kalıcı Sepet Mimarisi)
CREATE TABLE SEPET (
    SepetID INT PRIMARY KEY IDENTITY(1,1),
    KullaniciID INT NOT NULL,
    UrunID INT NOT NULL,
    Adet INT NOT NULL DEFAULT 1 CHECK (Adet > 0),
    CONSTRAINT FK_Sepet_Kullanici FOREIGN KEY (KullaniciID) REFERENCES KULLANICI(KullaniciID) ON DELETE CASCADE,
    CONSTRAINT FK_Sepet_Urun FOREIGN KEY (UrunID) REFERENCES URUN(UrunID)
);
GO

-- 5. SIPARIS TABLOSU
CREATE TABLE SIPARIS (
    SiparisID INT PRIMARY KEY IDENTITY(1,1),
    KullaniciID INT NOT NULL,
    Tarih DATETIME DEFAULT GETDATE(),
    ToplamTutar DECIMAL(18,2) DEFAULT 0,
    CONSTRAINT FK_Siparis_Kullanici FOREIGN KEY (KullaniciID) REFERENCES KULLANICI(KullaniciID)
);
GO

-- 6. SIPARIS_DETAY TABLOSU
CREATE TABLE SIPARIS_DETAY (
    DetayID INT PRIMARY KEY IDENTITY(1,1),
    SiparisID INT NOT NULL,
    UrunID INT NOT NULL,
    Adet INT NOT NULL CHECK (Adet > 0),
    BirimFiyat DECIMAL(18,2) NOT NULL,
    CONSTRAINT FK_Detay_Siparis FOREIGN KEY (SiparisID) REFERENCES SIPARIS(SiparisID) ON DELETE CASCADE,
    CONSTRAINT FK_Detay_Urun FOREIGN KEY (UrunID) REFERENCES URUN(UrunID)
);
GO


-- TRIGGER'lar STOK DÜŞÜRME

-- Sipariş onaylandığında stoğu düşürür
CREATE TRIGGER TRG_Stok_Insert
ON SIPARIS_DETAY
AFTER INSERT
AS
BEGIN
    UPDATE U
    SET U.StokMiktari = U.StokMiktari - I.Adet
    FROM URUN U
    INNER JOIN inserted I ON U.UrunID = I.UrunID;
END;
GO

-- STORED PROCEDURE'lar
-- Sipariş toplam tutarı hesaplama
CREATE PROCEDURE SP_SiparisToplamGuncelle
    @SiparisID INT
AS
BEGIN
    UPDATE SIPARIS
    SET ToplamTutar = (
        SELECT ISNULL(SUM(Adet * BirimFiyat), 0)
        FROM SIPARIS_DETAY
        WHERE SiparisID = @SiparisID
    )
    WHERE SiparisID = @SiparisID;
END;
GO

-- Güvenli kullanıcı girişi sağlar
CREATE PROCEDURE SP_Login
    @Eposta NVARCHAR(100),
    @Sifre NVARCHAR(255)
AS
BEGIN
    SELECT KullaniciID, Ad, Soyad, Rol
    FROM KULLANICI
    WHERE Eposta = @Eposta AND Sifre = @Sifre;
END;
GO




-- Kategorileri Eklenme
INSERT INTO KATEGORI (KategoriAdi) VALUES 
('Elektronik'), ('Bilgisayar'), ('Aksesuar'), ('Akıllı Telefonlar'), ('Oyun & Konsol');
GO

-- Kullanıcı Ekleme Örnek
INSERT INTO KULLANICI (Ad, Soyad, Eposta, Sifre, Rol) VALUES 
('Ahmet', 'Yılmaz', 'ahmet@mail.com', '123456', 'Admin'),
('Zeynep', 'Kaya', 'zeynep@mail.com', '123456', 'Admin'),
('Mehmet', 'Demir', 'mehmet@mail.com', '123456', 'Müşteri'),
('Ayşe', 'Yıldız', 'ayse@mail.com', '123456', 'Müşteri'),
('Burak', 'Can', 'burak@mail.com', '123456', 'Müşteri');
GO

-- Örnek Ürün Ekleme
INSERT INTO URUN (UrunAdi, Fiyat, StokMiktari, KategoriID) VALUES 
('Bluetooth Kulaklık', 850, 100, 1),
('Akıllı Saat', 2500, 40, 1),
('Kablosuz Hoparlör', 1200, 30, 1),
('Oyun Laptopu', 35000, 15, 2),
('27 inç Monitör', 4500, 25, 2),
('Mekanik Klavye', 1500, 50, 2),
('Laptop Çantası', 600, 80, 3),
('Type-C Şarj Kablosu', 100, 300, 3),
('X Marka Pro', 45000, 20, 4),
('Y Marka Lite', 15000, 45, 4),
('Oyun Konsolu Pro', 22000, 30, 5),
('VR Gözlük', 12000, 15, 5);
GO



-- Roller 
CREATE ROLE AdminRole;
CREATE ROLE CustomerRole;
GO

-- Admin
GRANT SELECT, INSERT, UPDATE, DELETE ON URUN TO AdminRole;
GRANT SELECT, INSERT, UPDATE, DELETE ON SIPARIS TO AdminRole;
GRANT SELECT, INSERT, UPDATE, DELETE ON SIPARIS_DETAY TO AdminRole;
GRANT SELECT, INSERT, UPDATE, DELETE ON SEPET TO AdminRole;
GRANT SELECT, INSERT, UPDATE, DELETE ON KULLANICI TO AdminRole;
GRANT SELECT, INSERT, UPDATE, DELETE ON KATEGORI TO AdminRole;

-- Müşteri yetkileri Sadece ürün görebilir kendi sepetini yönetebilir
GRANT SELECT ON URUN TO CustomerRole;
GRANT SELECT ON KATEGORI TO CustomerRole;
GRANT INSERT, SELECT, UPDATE, DELETE ON SEPET TO CustomerRole;
GRANT INSERT, SELECT ON SIPARIS TO CustomerRole;
GRANT INSERT, SELECT ON SIPARIS_DETAY TO CustomerRole;
GO