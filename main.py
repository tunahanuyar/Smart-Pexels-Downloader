import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext, filedialog
import requests
import os
import json
import threading
import time
import sys

# --- ÖNEMLİ: DOĞRU DOSYA YOLUNU BULMA ---
def get_app_path():
    """
    Bu fonksiyon, program ister .py olarak çalışsın, 
    ister .exe'ye çevrilsin, her zaman çalıştığı klasörün
    tam yolunu verir. Böylece history dosyası kaybolmaz.
    """
    if getattr(sys, 'frozen', False):
        # Eğer EXE ise
        return os.path.dirname(sys.executable)
    else:
        # Eğer Script ise
        return os.path.dirname(os.path.abspath(__file__))

# Dosya yollarını sabitleyelim
APP_PATH = get_app_path()
SETTINGS_FILE = os.path.join(APP_PATH, "pexels_settings.json")
HISTORY_FILE = os.path.join(APP_PATH, "pexels_history_db.json") # İsim değişti

class PexelsFinalApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Pexels İndirici (v5 - Absolute Path Fix)")
        self.root.geometry("750x720")
        self.root.resizable(False, False)
        
        self.style = ttk.Style()
        self.style.theme_use('clam')
        
        # Değişkenler
        self.api_key_var = tk.StringVar()
        self.search_query_var = tk.StringVar()
        self.target_count_var = tk.IntVar(value=10)
        self.save_dir_var = tk.StringVar(value=os.path.join(APP_PATH, "İndirilenler"))
        self.status_var = tk.StringVar(value="Hazır")
        
        # İstatistikler
        self.stats_new = tk.IntVar(value=0)
        self.stats_skipped = tk.IntVar(value=0)
        self.total_history_count = tk.IntVar(value=0)
        
        self.is_downloading = False
        
        self.setup_ui()
        
        # Verileri Yükle
        self.downloaded_ids = set()
        self.load_history()
        self.load_settings()

    def setup_ui(self):
        # --- Ayarlar Paneli ---
        settings_frame = ttk.LabelFrame(self.root, text=" 1. Ayarlar ", padding="15")
        settings_frame.pack(fill="x", padx=15, pady=10)

        ttk.Label(settings_frame, text="API Key:").grid(row=0, column=0, sticky="w", pady=5)
        ttk.Entry(settings_frame, textvariable=self.api_key_var, width=50).grid(row=0, column=1, columnspan=2, sticky="w", padx=5)
        
        ttk.Label(settings_frame, text="Kayıt Yeri:").grid(row=1, column=0, sticky="w", pady=5)
        ttk.Entry(settings_frame, textvariable=self.save_dir_var, width=38, state="readonly").grid(row=1, column=1, sticky="w", padx=5)
        ttk.Button(settings_frame, text="Seç", command=self.choose_directory, width=8).grid(row=1, column=2, padx=2)

        ttk.Button(settings_frame, text="Sıfırla", command=self.reset_history, width=10).grid(row=0, column=3, rowspan=2, padx=10)

        # --- Arama Paneli ---
        search_frame = ttk.LabelFrame(self.root, text=" 2. İndirme ", padding="15")
        search_frame.pack(fill="x", padx=15, pady=5)

        ttk.Label(search_frame, text="Kelime (ENG):").grid(row=0, column=0)
        ttk.Entry(search_frame, textvariable=self.search_query_var, width=25, font=("Arial", 10, "bold")).grid(row=0, column=1, padx=10)

        ttk.Label(search_frame, text="Miktar:").grid(row=0, column=2)
        ttk.Spinbox(search_frame, from_=1, to=5000, textvariable=self.target_count_var, width=8).grid(row=0, column=3, padx=5)

        # --- İstatistik Paneli ---
        stats_frame = ttk.Frame(self.root, relief="groove", borderwidth=1)
        stats_frame.pack(fill="x", padx=15, pady=5)
        
        # Grid ile düzenli istatistik
        ttk.Label(stats_frame, text="Toplam Hafıza:", font=("Arial", 9)).grid(row=0, column=0, padx=10, pady=5)
        ttk.Label(stats_frame, textvariable=self.total_history_count, font=("Arial", 11, "bold"), foreground="blue").grid(row=0, column=1, padx=5)
        
        ttk.Label(stats_frame, text="|   Yeni İndirilen:", font=("Arial", 9)).grid(row=0, column=2, padx=10)
        ttk.Label(stats_frame, textvariable=self.stats_new, font=("Arial", 11, "bold"), foreground="green").grid(row=0, column=3, padx=5)
        
        ttk.Label(stats_frame, text="|   Atlanan:", font=("Arial", 9)).grid(row=0, column=4, padx=10)
        ttk.Label(stats_frame, textvariable=self.stats_skipped, font=("Arial", 11, "bold"), foreground="red").grid(row=0, column=5, padx=5)

        # Butonlar
        btn_frame = ttk.Frame(self.root)
        btn_frame.pack(pady=10)
        self.btn_start = ttk.Button(btn_frame, text="İNDİRMEYİ BAŞLAT", command=self.start_thread, width=25)
        self.btn_start.pack(side="left", padx=10)
        self.btn_stop = ttk.Button(btn_frame, text="Durdur", command=self.stop_download, state="disabled", width=15)
        self.btn_stop.pack(side="left", padx=10)

        # Log
        self.log_area = scrolledtext.ScrolledText(self.root, height=12, state='disabled', font=("Consolas", 9))
        self.log_area.pack(fill="both", expand=True, padx=15, pady=5)

        # Progress & Status
        self.progress = ttk.Progressbar(self.root, mode="determinate")
        self.progress.pack(fill="x", padx=15, pady=(5,0))
        ttk.Label(self.root, textvariable=self.status_var, relief="sunken", anchor="w").pack(side="bottom", fill="x")

    # --- Veri Yönetimi ---
    def load_history(self):
        """Geçmişi yükler ve UI'ı günceller."""
        self.log(f"Veritabanı yolu: {HISTORY_FILE}")
        if os.path.exists(HISTORY_FILE):
            try:
                with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    # HEPSİNİ STRING YAP (ÇOK ÖNEMLİ)
                    self.downloaded_ids = set(str(x) for x in data)
                
                count = len(self.downloaded_ids)
                self.total_history_count.set(count)
                self.log(f"BAŞARILI: Veritabanından {count} adet görsel kaydı yüklendi.")
            except Exception as e:
                self.log(f"HATA: Veritabanı okunamadı: {e}")
                self.downloaded_ids = set()
        else:
            self.log("BİLGİ: Henüz bir geçmiş dosyası yok. İlk indirmede oluşturulacak.")
            self.downloaded_ids = set()

    def save_history(self):
        try:
            with open(HISTORY_FILE, "w", encoding="utf-8") as f:
                json.dump(list(self.downloaded_ids), f)
            self.total_history_count.set(len(self.downloaded_ids))
        except Exception as e:
            self.log(f"Kritik Kayıt Hatası: {e}")

    def load_settings(self):
        if os.path.exists(SETTINGS_FILE):
            try:
                with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.api_key_var.set(data.get("api_key", ""))
                    saved_dir = data.get("save_dir", "")
                    if saved_dir and os.path.exists(saved_dir):
                        self.save_dir_var.set(saved_dir)
            except: pass

    def save_settings(self):
        data = {
            "api_key": self.api_key_var.get().strip(),
            "save_dir": self.save_dir_var.get()
        }
        try:
            with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f)
        except: pass

    def reset_history(self):
        if messagebox.askyesno("Onay", "Tüm geçmiş silinecek?"):
            self.downloaded_ids.clear()
            if os.path.exists(HISTORY_FILE):
                os.remove(HISTORY_FILE)
            self.total_history_count.set(0)
            self.stats_skipped.set(0)
            self.log("Geçmiş temizlendi.")

    def choose_directory(self):
        d = filedialog.askdirectory()
        if d: self.save_dir_var.set(d)

    def log(self, msg):
        self.log_area.config(state='normal')
        self.log_area.insert(tk.END, f">> {msg}\n")
        self.log_area.see(tk.END)
        self.log_area.config(state='disabled')

    # --- İndirme İşlemi ---
    def start_thread(self):
        if not self.api_key_var.get().strip():
            messagebox.showwarning("Hata", "API Key eksik.")
            return
        
        self.save_settings()
        self.is_downloading = True
        
        self.stats_new.set(0)
        self.stats_skipped.set(0)
        
        self.btn_start.config(state="disabled")
        self.btn_stop.config(state="normal")
        self.log_area.config(state='normal')
        self.log_area.delete(1.0, tk.END)
        self.log_area.config(state='disabled')
        
        # Loga mevcut durumu yaz
        self.log(f"İşlem başlıyor. Hafızada {len(self.downloaded_ids)} görsel var.")
        
        threading.Thread(target=self.download_process, daemon=True).start()

    def stop_download(self):
        if self.is_downloading:
            self.is_downloading = False
            self.status_var.set("Durduruluyor...")
            self.log("!!! DURDURULUYOR !!!")

    def download_process(self):
        api_key = self.api_key_var.get().strip()
        query = self.search_query_var.get().strip()
        target_count = self.target_count_var.get()
        base_dir = self.save_dir_var.get()

        safe_query = "".join([c if c.isalnum() else "_" for c in query])
        download_path = os.path.join(base_dir, safe_query)
        os.makedirs(download_path, exist_ok=True)

        headers = {"Authorization": api_key}
        base_url = "https://api.pexels.com/v1/search"
        
        new_dl_count = 0
        skipped_count = 0
        page = 1
        per_page = 80 # Pexels Max
        
        self.progress["maximum"] = target_count
        self.progress["value"] = 0

        while new_dl_count < target_count and self.is_downloading:
            self.status_var.set(f"Sayfa {page} taranıyor... (Bulunan: {new_dl_count})")
            
            params = {"query": query, "per_page": per_page, "page": page}

            try:
                r = requests.get(base_url, headers=headers, params=params, timeout=10)
                if r.status_code != 200:
                    self.log(f"API Hatası: {r.status_code}")
                    break

                data = r.json()
                photos = data.get('photos', [])
                if not photos:
                    self.log("Başka sonuç yok.")
                    break

                for photo in photos:
                    if not self.is_downloading or new_dl_count >= target_count:
                        break

                    # ID'yi String yap ve kontrol et
                    pid = str(photo['id'])

                    if pid in self.downloaded_ids:
                        skipped_count += 1
                        self.stats_skipped.set(skipped_count)
                        # Konsola yazmıyoruz ki kirlilik olmasın
                        continue

                    # İndirme Başlıyor
                    try:
                        url = photo['src']['large2x']
                        ext = "jpg"
                        fname = f"{safe_query}_{pid}.{ext}"
                        fpath = os.path.join(download_path, fname)

                        if not os.path.exists(fpath): # Dosya zaten diskte varsa da indirme
                            c = requests.get(url, timeout=10).content
                            with open(fpath, 'wb') as f:
                                f.write(c)
                        
                        self.downloaded_ids.add(pid)
                        new_dl_count += 1
                        
                        self.stats_new.set(new_dl_count)
                        self.total_history_count.set(len(self.downloaded_ids))
                        self.progress["value"] = new_dl_count
                        
                        self.log(f"İndirildi: {fname}")

                        # Sık sık kaydet
                        if new_dl_count % 3 == 0:
                            self.save_history()

                    except Exception as e:
                        self.log(f"Hata ({pid}): {e}")

                page += 1
                time.sleep(0.5)

            except Exception as e:
                self.log(f"Bağlantı hatası: {e}")
                break

        self.save_history()
        self.is_downloading = False
        self.btn_start.config(state="normal")
        self.btn_stop.config(state="disabled")
        self.status_var.set("Bitti.")
        
        if self.stats_new.get() > 0 or self.stats_skipped.get() > 0:
            messagebox.showinfo("Rapor", f"Tamamlandı.\n\nYeni İndirilen: {new_dl_count}\nAtlanan (Eski): {skipped_count}")

if __name__ == "__main__":
    root = tk.Tk()
    app = PexelsFinalApp(root)
    root.mainloop()