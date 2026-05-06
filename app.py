import streamlit as st
import database as db

# Sayfa yapılandırması
st.set_page_config(page_title="E-Ticaret Platformu", page_icon="🛒", layout="wide")

# Oturum Ayarları
if 'aktif_kullanici' not in st.session_state:
    st.session_state['aktif_kullanici'] = None

menu_secenekleri = ["🛒 Ürün Kataloğu"]

if st.session_state['aktif_kullanici']:
    menu_secenekleri.append("🛍️ Sepetim")
    # Kullanıcı Admin ise ekstra yönetim sayfalarını görmesi lazım
    if st.session_state['aktif_kullanici'][3] == 'Admin':
        menu_secenekleri.append("⚙️ Ürün Yönetimi")
        menu_secenekleri.append("👥 Kullanıcı Yönetimi")
else:
    menu_secenekleri.append("🔑 Giriş Yap")

st.sidebar.title("Navigasyon")
menu_secim = st.sidebar.radio("Sayfa Seçin:", menu_secenekleri)

# Çıkış Yap Butonu
if st.session_state['aktif_kullanici']:
    st.sidebar.markdown("---")
    st.sidebar.success(f"👤 {st.session_state['aktif_kullanici'][1]} {st.session_state['aktif_kullanici'][2]} ({st.session_state['aktif_kullanici'][3]})")
    if st.sidebar.button("Çıkış Yap", type="primary"):
        st.session_state['aktif_kullanici'] = None
        st.rerun()

# ÜRÜN KATALOĞU 
if menu_secim == "🛒 Ürün Kataloğu":
    st.title("🛒 Ürün Kataloğu")
    
    # Arama ve Filtreleme 
    c1, c2 = st.columns([2, 1])
    with c1:
        arama_kelimesi = st.text_input("🔍 Ürün Ara...", placeholder="Örn: Kulaklık, Mouse...")
    with c2:
        kategoriler = ["Tümü", "Elektronik", "Bilgisayar", "Aksesuar", "Akıllı Telefonlar", "Oyun & Konsol", "Kategorisiz"]
        secilen_kat = st.selectbox("📂 Kategori Filtrele", kategoriler)

    # Veritabanından ürünleri çekime
    urunler_df = db.get_urunler()
    
    if not urunler_df.empty:
        # Filtreleme
        if secilen_kat != "Tümü":
            urunler_df = urunler_df[urunler_df['KategoriAdi'] == secilen_kat]
        if arama_kelimesi:
            urunler_df = urunler_df[urunler_df['UrunAdi'].str.contains(arama_kelimesi, case=False, na=False)]

        st.markdown("---")
        
        if urunler_df.empty:
            st.warning("Aradığınız kriterlere uygun ürün bulunamadı.")
        else:
            for _, row in urunler_df.iterrows():
                with st.container():
                    col_text, col_action = st.columns([3, 1])
                    with col_text:
                        # Admin ise Ürün ID göster
                        admin_eki = f" *(ID: {row['UrunID']})*" if st.session_state['aktif_kullanici'] and st.session_state['aktif_kullanici'][3] == 'Admin' else ""
                        st.subheader(f"{row['UrunAdi']} {admin_eki}")
                        st.write(f"🏷️ **Kategori:** {row['KategoriAdi']} | 💰 **Fiyat:** {row['Fiyat']} ₺ | 📦 **Stok:** {row['StokMiktari']} adet")
                    
                    with col_action:
                        # Stok kontrolü yaparak butonu göster
                        if row['StokMiktari'] > 0:
                            if st.button("Sepete Ekle", key=f"btn_{row['UrunID']}"):
                                if st.session_state['aktif_kullanici']:
                                    db.sepete_ekle_db(st.session_state['aktif_kullanici'][0], row['UrunID'])
                                    st.success("Ürün sepetinize kalıcı olarak eklendi!")
                                else:
                                    st.warning("Sepete ürün eklemek için lütfen giriş yapın.")
                        else:
                            st.error("Tükendi")
                st.markdown("---")
    else:
        st.info("Veritabanında henüz ürün bulunmuyor veya bağlantı kurulamadı.")


# GİRİŞ YAP

elif menu_secim == "🔑 Giriş Yap":
    st.title("🔑 Kullanıcı Girişi")
    st.info("Test Hesapları:\n- Admin: ahmet@mail.com | Şifre: 123456\n- Müşteri: mehmet@mail.com | Şifre: 123456")
    
    with st.form("login_form"):
        eposta = st.text_input("E-posta Adresiniz")
        sifre = st.text_input("Şifreniz", type="password")
        submit = st.form_submit_button("Giriş Yap")
        
        if submit:
            kullanici = db.login_yap(eposta, sifre)
            if kullanici:
                st.session_state['aktif_kullanici'] = kullanici
                st.success(f"Hoş geldin, {kullanici[1]}! Yönlendiriliyorsunuz...")
                st.rerun()
            else:
                st.error("E-posta veya şifre hatalı!")

#SAYFA: SEPETİM MÜŞTERİ VE ADMİN
elif menu_secim == "🛍️ Sepetim":
    st.title("🛍️ Alışveriş Sepetiniz")
    kullanici_id = st.session_state['aktif_kullanici'][0]
    
    sepet_df = db.sepeti_getir(kullanici_id)
    
    if sepet_df.empty:
        st.info("Sepetiniz şu an boş. Ürün kataloğundan ürün ekleyebilirsiniz.")
    else:
        st.write("### Sepet Özeti")
        toplam_tutar = 0
        for _, row in sepet_df.iterrows():
            st.write(f"- **{row['UrunAdi']}** | {row['Adet']} Adet | Toplam: {row['ToplamFiyat']} ₺")
            toplam_tutar += row['ToplamFiyat']
            
        st.markdown("---")
        st.subheader(f"Genel Toplam: {toplam_tutar} ₺")
        
        if st.button("💳 Siparişi Tamamla (Satın Al)", type="primary"):
            islem = db.siparis_olustur_veritabanindan(kullanici_id)
            if islem:
                st.success("Tebrikler! Sipariş başarıyla oluşturuldu. Stoklar güncellendi ve fatura kesildi.")
                st.rerun()
            else:
                st.error("Sipariş oluşturulurken bir hata meydana geldi.")


# KULLANICI YÖNETİMİ ADMİN İÇİN
elif menu_secim == "👥 Kullanıcı Yönetimi":
    st.title("👥 Sistem Kullanıcıları")
    
    tab_liste, tab_ekle = st.tabs(["Kullanıcı Listesi & İşlemler", "Yeni Kullanıcı Kaydet"])
    
    with tab_liste:
        k_df = db.tum_kullanicilari_getir()
        st.dataframe(k_df, use_container_width=True)
        
        st.markdown("### 🛠️ İşlem Yap")
        secilen_id = st.number_input("İşlem Yapılacak Kullanıcı ID", step=1, min_value=1)
        
        col1, col2 = st.columns(2)
        with col1:
            yeni_pass = st.text_input("Yeni Şifre Belirle", type="password")
            if st.button("Şifreyi Güncelle"):
                db.sifre_guncelle(secilen_id, yeni_pass)
                st.success(f"ID {secilen_id} kullanıcısının şifresi başarıyla güncellendi.")
        with col2:
            st.write("🔴 **Dikkat:** Bu işlem geri alınamaz!")
            if st.button("Kullanıcıyı Kalıcı Olarak Sil"):
                if secilen_id == st.session_state['aktif_kullanici'][0]:
                    st.error("Kendi hesabınızı silemezsiniz!")
                else:
                    db.kullanici_sil(secilen_id)
                    st.warning("Kullanıcı başarıyla silindi.")
                    st.rerun()

    with tab_ekle:
        with st.form("kullanici_ekle_formu"):
            ad = st.text_input("Ad")
            soyad = st.text_input("Soyad")
            mail = st.text_input("E-posta")
            sifre = st.text_input("Şifre", type="password")
            rol = st.selectbox("Rol Seçiniz", ["Müşteri", "Admin"])
            
            if st.form_submit_button("Sisteme Kaydet"):
                db.kullanici_ekle(ad, soyad, mail, sifre, rol)
                st.success(f"{ad} {soyad} sisteme '{rol}' olarak başarıyla eklendi.")
                st.rerun()


# ÜRÜN YÖNETİMİ ADMİN
elif menu_secim == "⚙️ Ürün Yönetimi":
    st.title("⚙️ Ürün ve Stok Yönetimi")
    
    tab_ekle, tab_duzenle = st.tabs(["🆕 Yeni Ürün Ekle (CREATE)", "✏️ Ürün Düzenle & Sil"])
    kategori_map = {1:"Elektronik", 2:"Bilgisayar", 3:"Aksesuar", 4:"Akıllı Telefonlar", 5:"Oyun & Konsol"}

    with tab_ekle:
        st.subheader("Sisteme Yeni Ürün Kaydet")
        with st.form("urun_ekle_formu"):
            ad = st.text_input("Ürün Adı")
            fiyat = st.number_input("Fiyat (₺)", min_value=1.0)
            stok = st.number_input("Stok Miktarı", min_value=0, step=1)
            kat = st.selectbox("Kategori", options=[1,2,3,4,5], format_func=lambda x: kategori_map[x])
            
            if st.form_submit_button("Ürünü Kaydet"):
                if db.urun_ekle(ad, fiyat, stok, kat):
                    st.success(f"'{ad}' başarıyla veritabanına eklendi!")
                    st.rerun()
                else:
                    st.error("Ürün eklenirken bir hata oluştu.")

    with tab_duzenle:
        st.subheader("Mevcut Ürünleri Yönet")
        urunler_df = db.get_urunler()
        st.dataframe(urunler_df, use_container_width=True)
        
        st.markdown("---")
        edit_id = st.number_input("İşlem Yapılacak Ürün ID", step=1, min_value=1)
        
        col_up, col_del = st.columns([2, 1])
        
        with col_up:
            st.write("🔧 **Özellikleri Güncelle (UPDATE)**")
            yeni_ad = st.text_input("Yeni Ürün Adı")
            yeni_fiyat = st.number_input("Yeni Fiyat (₺)", min_value=1.0)
            yeni_stok = st.number_input("Yeni Stok", min_value=0, step=1)
            yeni_kat = st.selectbox("Yeni Kategori", options=[1,2,3,4,5], format_func=lambda x: kategori_map[x], key="kat_update")
            
            if st.button("Değişiklikleri Kaydet"):
                if db.urun_guncelle(edit_id, yeni_ad, yeni_fiyat, yeni_stok, yeni_kat):
                    st.success(f"ID {edit_id} numaralı ürün güncellendi!")
                    st.rerun()
                else:
                    st.error("Güncelleme başarısız oldu.")

        with col_del:
            st.write("**ÜRÜN SİL (DELETE)**")
            st.info("Bu ürünü silmek, bağlı olduğu sepet kayıtlarını da silecektir.")
            if st.button("Ürünü Kalıcı Olarak Sil", type="primary"):
                if db.urun_sil(edit_id):
                    st.warning(f"ID {edit_id} numaralı ürün sistemden silindi.")
                    st.rerun()
                else:
                    st.error("Silme işlemi başarısız.")