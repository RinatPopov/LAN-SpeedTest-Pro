# Часть 1: Импорты, константы, установка иконки и функции сокета
import csv
from datetime import datetime
import os
import socket
import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import messagebox

PORT = 5001
BUFFER_SIZE = 65536
DURATION = 5
STREAMS = 4
HISTORY_FILE = "speedtest_history.csv"
ICON_FILE = "490.ico"

def find_icon_path(filename):
    bases = [
        getattr(sys, "_MEIPASS", ""),
        os.path.dirname(os.path.abspath(sys.argv[0])),
        os.path.dirname(os.path.abspath(__file__)),
        os.path.abspath(".")
    ]
    for base in bases:
        if base:
            full = os.path.join(base, filename)
            if os.path.isfile(full):
                return full
    return None

# Часть 1.2: Установка иконки окна и вспомогательные функции сокета
def apply_window_icon(win, icon_path):
    if not icon_path:
        return
    try:
        win.iconbitmap(default=icon_path)
    except Exception:
        try:
            img = tk.PhotoImage(file=icon_path)
            win.iconphoto(True, img)
            win._icon_ref = img
        except Exception:
            pass

def configure_socket(sock):
    sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)

def recv_exact(sock, n):
    data = bytearray()
    while len(data) < n:
        packet = sock.recv(n - len(data))
        if not packet:
            return None
        data.extend(packet)
    return data



# Часть 2: Словарь локализации интерфейса (Русский и Узбекский)
LANGS = {
    "ru": {
        "title": "Тест скорости локальной сети Pro",
        "local_ip": "Ваш локальный IP: {}",
        "srv_box": "Режим Сервера (принимающий ПК)",
        "btn_srv": "Запустить сервер",
        "cli_box": "Режим Клиента (проверяющий ПК)",
        "ip_lbl": "IP сервера:",
        "btn_cli": "Начать тест ({} потока)",
        "btn_stop": "Остановить / Сбросить",
        "res_box": "Результаты",
        "ping": "Пинг (задержка): {}",
        "up": "Отдача (Upload): {}",
        "down": "Загрузка (Download): {}",
        "peak": "Пик: {:.1f} Мбит/с",
        "btn_hist": "Открыть историю замеров (CSV)",
        "ready": "Готов к работе",
        "stopped": "Остановлено. Можно ввести новый IP.",
        "about_btn": "О программе",
    },
    "uz": {
        "title": "Mahalliy tarmoq tezligi testi Pro",
        "local_ip": "Sizning mahalliy IP: {}",
        "srv_box": "Server rejimi (qabul qiluvchi kompyuter)",
        "btn_srv": "Serverni ishga tushirish",
        "cli_box": "Mijoz rejimi (tekshiruvchi kompyuter)",
        "ip_lbl": "Server IP:",
        "btn_cli": "Testni boshlash ({} oqim)",
        "btn_stop": "To'xtatish / Qayta tiklash",

# Часть 3: Продолжение словаря локализации (Узбекский и Английский)
        "res_box": "Natijalar",
        "ping": "Ping (kechikish): {}",
        "up": "Uzatish (Upload): {}",
        "down": "Yuklash (Download): {}",
        "peak": "Maksimal: {:.1f} Mbit/s",
        "btn_hist": "O'lchovlar tarixini ochish (CSV)",
        "ready": "Ishga tayyor",
        "stopped": "To'xtatildi. Yangi IP kiritish mumkin.",
        "about_btn": "Dastur haqida",
    },
    "en": {
        "title": "LAN Speed Test Pro",
        "local_ip": "Your Local IP: {}",
        "srv_box": "Server Mode (Receiving PC)",
        "btn_srv": "Start Server",
        "cli_box": "Client Mode (Testing PC)",
        "ip_lbl": "Server IP:",
        "btn_cli": "Start Test ({} streams)",
        "btn_stop": "Stop / Reset",
        "res_box": "Results",
        "ping": "Ping (Latency): {}",
        "up": "Upload Speed: {}",
        "down": "Download Speed: {}",
        "peak": "Peak: {:.1f} Mbps",
        "btn_hist": "Open Test History (CSV)",
        "ready": "Ready",
        "stopped": "Stopped. You can enter a new IP.",
        "about_btn": "About",
    }
}

# Часть 4: Тексты статусов, ошибок и окна «О программе» (Русский и Узбекский)
MSG = {
    "ru": {
        "wait": "Сервер ждет подключения на порту {}...", "conn": "Подключение к {}...",
        "m_ping": "Измерение пинга...", "m_up": "Тест отдачи ({} потока)...",
        "m_down": "Тест загрузки ({} потока)...", "done": "Тест завершен и сохранен в историю!",
        "err_t": "Ошибка", "err_ip": "Введите корректный IP-адрес сервера",
        "err_conn": "Не удалось подключиться к серверу:\n{}",
        "about_t": "О программе", "ab_ver": "Версия: 2.0 Pro | Дата: 04.12.2026",
        "ab_dev_h": "Разработчик проекта:", "ab_name": "Попов Ринат Рашитович",
        "ab_pos": "Главный специалист по информационным технологиям\nСырдарьинский областной филиал\nОтдел службы поддержки",
        "ab_tech": "Техническая информация:\nПрограмма разработана на языке Python 3 с использованием библиотек Tkinter (Canvas), Socket (TCP/IP, TCP_NODELAY), Threading и технологий искусственного интеллекта (ИИ) для оптимизации многопоточности и логирования.\n\nНазначение:\nДиагностика и точный многопоточный замер пропускной способности и задержки в локальной сети между рабочими станциями и серверами.",
    },
    "uz": {
        "wait": "Server {}-portda ulanishni kutmoqda...", "conn": "{} ga ulanmoqda...",
        "m_ping": "Ping o'lchanmoqda...", "m_up": "Uzatish testi ({} oqim)...",
        "m_down": "Yuklash testi ({} oqim)...", "done": "Test yakunlandi va tarixga saqlandi!",
        "err_t": "Xatolik", "err_ip": "Server IP manzilini kiriting",
        "err_conn": "Serverga ulanib bo'lmadi:\n{}",
        "about_t": "Dastur haqida", "ab_ver": "Versiya: 2.0 Pro | Sana: 04.12.2026",
        "ab_dev_h": "Loyiha ishlab chiquvchisi:", "ab_name": "Popov Rinat Rashitovich",
        "ab_pos": "Axborot texnologiyalari bo'yicha bosh mutaxassis\nSirdaryo viloyati filiali\nQo'llab-quvvatlash xizmati bo'limi",
        "ab_tech": "Texnik ma'lumot:\nDastur Python 3 tilida Tkinter (Canvas), Socket (TCP/IP, TCP_NODELAY), Threading kutubxonalari hamda ko'p oqimli uzatishni optimallashtirish uchun sun'iy intellekt (AI) texnologiyalari yordamida ishlab chiqilgan.\n\nMaqsadi:\nIshchi stansiyalar va serverlar o'rtasidagi mahalliy tarmoq o'tkazuvchanligi va kechikishini aniq ko'p oqimli o'lchash.",
    },



# Часть 5: Продолжение словаря статусов и окна «О программе» (Английский)
    "en": {
        "wait": "Server waiting on port {}...", "conn": "Connecting to {}...",
        "m_ping": "Measuring ping...", "m_up": "Upload test ({} streams)...",
        "m_down": "Download test ({} streams)...", "done": "Test completed and saved to history!",
        "err_t": "Error", "err_ip": "Please enter a valid server IP",
        "err_conn": "Failed to connect to server:\n{}",
        "about_t": "About", "ab_ver": "Version: 2.0 Pro | Date: 04.12.2026",
        "ab_dev_h": "Project Developer:", "ab_name": "Popov Rinat Rashitovich",
        "ab_pos": "Chief Specialist in Information Technology\nSyrdarya Regional Branch\nSupport Service Department",
        "ab_tech": "Technical Information:\nDeveloped in Python 3 using Tkinter (Canvas), Socket (TCP/IP, TCP_NODELAY), Threading, and Artificial Intelligence (AI) technologies for multi-threading optimization and CSV logging.\n\nPurpose:\nDiagnostics and accurate multi-stream bandwidth and latency measurement in a local area network between workstations and servers.",
    }
}

# Часть 6: Инициализация окна, иконки, центрирования и панели языков
class SpeedTestApp:
    def __init__(self, root):
        self.root = root
        self.lang = "ru"
        self.icon_path = find_icon_path(ICON_FILE)
        apply_window_icon(self.root, self.icon_path)
        self.center_window(self.root, 450, 595)
        self.root.resizable(False, False)

        self.stop_event = threading.Event()
        self.server_sock = None
        self.active_sockets = []
        self.lock = threading.Lock()
        self.total_bytes = 0
        self.speed_points = []
        self.last_vals = ("—", "—", "—")
        self.last_graph = ("#2196f3", "")

        top_bar = tk.Frame(root)
        top_bar.pack(fill="x", padx=15, pady=(8, 2))
        for code, name in [("ru", "РУС"), ("uz", "O'ZB"), ("en", "ENG")]:
            tk.Button(top_bar, text=name, width=5, font=("Arial", 8, "bold"),
                      command=lambda c=code: self.set_lang(c)).pack(side="left", padx=2)
        self.btn_about = tk.Button(top_bar, font=("Arial", 8), command=self.show_about)
        self.btn_about.pack(side="right")

        self.local_ip = self.get_local_ip()
        self.lbl_ip = tk.Label(root, font=("Arial", 10, "bold"))
        self.lbl_ip.pack(pady=(4, 4))



# Часть 7: Создание блоков сервера, клиента, результатов и графика
        self.srv_frame = tk.LabelFrame(root, padx=10, pady=6)
        self.srv_frame.pack(fill="x", padx=15, pady=3)
        self.btn_server = tk.Button(self.srv_frame, command=self.start_server_thread, bg="#e1f5fe")
        self.btn_server.pack(fill="x")

        self.cli_frame = tk.LabelFrame(root, padx=10, pady=6)
        self.cli_frame.pack(fill="x", padx=15, pady=3)
        ip_row = tk.Frame(self.cli_frame)
        ip_row.pack(fill="x", pady=(0, 5))
        self.lbl_srv_ip = tk.Label(ip_row)
        self.lbl_srv_ip.pack(side="left")
        self.ip_entry = tk.Entry(ip_row)
        self.ip_entry.insert(0, "192.168.88.")
        self.ip_entry.pack(side="left", fill="x", expand=True, padx=(5, 0))

        self.btn_client = tk.Button(self.cli_frame, command=self.start_client_thread, bg="#e8f5e9")
        self.btn_client.pack(fill="x")

        self.btn_stop = tk.Button(root, command=self.stop_all, bg="#ffebee", state="disabled")
        self.btn_stop.pack(fill="x", padx=15, pady=3)

        self.res_frame = tk.LabelFrame(root, padx=10, pady=6)
        self.res_frame.pack(fill="both", expand=True, padx=15, pady=3)

# Часть 8: Виджеты результатов, функция центрирования и смена языка
        self.lbl_ping = tk.Label(self.res_frame, font=("Arial", 10))
        self.lbl_ping.pack(anchor="w")
        self.lbl_upload = tk.Label(self.res_frame, font=("Arial", 10, "bold"))
        self.lbl_upload.pack(anchor="w", pady=2)
        self.lbl_download = tk.Label(self.res_frame, font=("Arial", 10, "bold"))
        self.lbl_download.pack(anchor="w")

        self.canvas = tk.Canvas(self.res_frame, height=130, bg="#fafafa", highlightthickness=1, highlightbackground="#cccccc")
        self.canvas.pack(fill="x", pady=(6, 4))

        self.btn_history = tk.Button(self.res_frame, command=self.open_history)
        self.btn_history.pack(fill="x", pady=(4, 0))

        self.status_var = tk.StringVar()
        tk.Label(root, textvariable=self.status_var, fg="gray").pack(pady=(0, 5))
        self.set_lang("ru")

    def center_window(self, win, w, h, parent=None):
        win.update_idletasks()
        if parent:
            x = parent.winfo_x() + (parent.winfo_width() - w) // 2
            y = parent.winfo_y() + (parent.winfo_height() - h) // 2
        else:
            x = (win.winfo_screenwidth() - w) // 2
            y = (win.winfo_screenheight() - h) // 2
        win.geometry(f"{w}x{h}+{max(0, x)}+{max(0, y)}")


# Часть 9.1: Переключение языка интерфейса и обновление текстовых меток
    def set_lang(self, code):
        self.lang = code
        t = LANGS[code]
        self.root.title(t["title"])
        self.lbl_ip.config(text=t["local_ip"].format(self.local_ip))
        self.srv_frame.config(text=t["srv_box"])
        self.btn_server.config(text=t["btn_srv"])
        self.cli_frame.config(text=t["cli_box"])
        self.lbl_srv_ip.config(text=t["ip_lbl"])
        self.btn_client.config(text=t["btn_cli"].format(STREAMS))
        self.btn_stop.config(text=t["btn_stop"])
        self.res_frame.config(text=t["res_box"])
        self.btn_history.config(text=t["btn_hist"])
        self.btn_about.config(text=f"ℹ️ {t['about_btn']}")
        self.update_labels(*self.last_vals)
        self.status_var.set(t["ready"])

    def update_labels(self, p, u, d):
        self.last_vals = (p, u, d)
        t = LANGS[self.lang]
        self.lbl_ping.config(text=t["ping"].format(p))
        self.lbl_upload.config(text=t["up"].format(u))
        self.lbl_download.config(text=t["down"].format(d))


# Часть 9.2: Модальное окно «О программе» с фирменной иконкой и автором
    def show_about(self):
        m, t = MSG[self.lang], LANGS[self.lang]
        win = tk.Toplevel(self.root)
        win.title(m["about_t"])
        if os.path.exists(self.icon_path):
            try:
                win.iconbitmap(self.icon_path)
            except Exception:
                pass
        win.configure(bg="#2b2b2b")
        win.resizable(False, False)
        win.transient(self.root)
        win.grab_set()
        self.center_window(win, 460, 410, self.root)
        tk.Label(win, text=t["title"], fg="#4da6ff", bg="#2b2b2b", font=("Arial", 13, "bold")).pack(pady=(15, 2))
        tk.Label(win, text=m["ab_ver"], fg="#cccccc", bg="#2b2b2b", font=("Arial", 9, "italic")).pack(pady=(0, 12))
        box = tk.Frame(win, bg="#2b2b2b")
        box.pack(fill="both", expand=True, padx=22)
        tk.Label(box, text=m["ab_dev_h"], fg="#ffffff", bg="#2b2b2b", font=("Arial", 9, "bold"), anchor="w").pack(fill="x")
        tk.Label(box, text=m["ab_name"], fg="#4caf50", bg="#2b2b2b", font=("Arial", 10, "bold"), anchor="w").pack(fill="x", pady=(3, 2))
        tk.Label(box, text=m["ab_pos"], fg="#e0e0e0", bg="#2b2b2b", font=("Arial", 9), justify="left", anchor="w").pack(fill="x", pady=(0, 10))
        tk.Frame(box, height=1, bg="#444444").pack(fill="x", pady=6)
        tk.Label(box, text=m["ab_tech"], fg="#cccccc", bg="#2b2b2b", font=("Arial", 8), justify="left", wraplength=415, anchor="w").pack(fill="x", pady=(4, 0))
        tk.Button(win, text="OK", width=12, bg="#3c3f41", fg="#ffffff", relief="flat", command=win.destroy).pack(pady=(10, 14))




# Часть 10: Отрисовка графика скорости, получение IP и сброс интерфейса
    def draw_graph(self, color="#2196f3", label=""):
        self.last_graph = (color, label)
        self.canvas.delete("all")
        w, h = max(self.canvas.winfo_width(), 380), 130
        self.canvas.create_text(8, 8, anchor="nw", text=label, fill="#555555", font=("Arial", 8, "bold"))
        if len(self.speed_points) < 2:
            return
        max_val = max(max(self.speed_points), 10)
        peak_txt = LANGS[self.lang]["peak"].format(max(self.speed_points))
        self.canvas.create_text(w - 8, 8, anchor="ne", text=peak_txt, fill="#555555", font=("Arial", 8))
        step_x = w / max(len(self.speed_points) - 1, 1)
        coords = []
        for i, val in enumerate(self.speed_points):
            coords.extend([i * step_x, h - 10 - ((val / max_val) * (h - 30))])
        self.canvas.create_line(*coords, fill=color, width=2, smooth=True)

    def get_local_ip(self):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.connect(("8.8.8.8", 80))
                return s.getsockname()[0]
        except Exception:
            return "127.0.0.1"

    def set_status(self, text):
        self.root.after(0, lambda: self.status_var.set(text))

    def reset_ui(self):
        def _reset():
            self.btn_client.config(state="normal")
            self.btn_server.config(state="normal")
            self.ip_entry.config(state="normal")
            self.btn_stop.config(state="disabled")
        self.root.after(0, _reset)

# Часть 11: Остановка потоков, сохранение/открытие CSV и запуск сервера
    def stop_all(self):
        self.stop_event.set()
        with self.lock:
            socks = [self.server_sock] + self.active_sockets
            self.active_sockets.clear()
        for sock in socks:
            if sock:
                try:
                    sock.close()
                except Exception:
                    pass
        self.set_status(LANGS[self.lang]["stopped"])
        self.reset_ui()

    def save_history(self, target_ip, ping_ms, up_mbps, down_mbps):
        file_exists = os.path.isfile(HISTORY_FILE)
        with open(HISTORY_FILE, mode="a", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f, delimiter=";")
            if not file_exists:
                writer.writerow(["Дата и время", "IP сервера", "Пинг (мс)", "Отдача (Мбит/с)", "Загрузка (Мбит/с)"])
            writer.writerow([datetime.now().strftime("%Y-%m-%d %H:%M:%S"), target_ip, f"{ping_ms:.2f}", f"{up_mbps:.2f}", f"{down_mbps:.2f}"])

    def open_history(self):
        if not os.path.exists(HISTORY_FILE):
            messagebox.showinfo("CSV", LANGS[self.lang]["ready"])
            return
        if sys.platform == "win32":
            os.startfile(HISTORY_FILE)
        else:
            subprocess.run(["open" if sys.platform == "darwin" else "xdg-open", HISTORY_FILE])

# Часть 12: Серверная часть — прием и обработка клиентских запросов
    def start_server_thread(self):
        self.stop_event.clear()
        self.btn_server.config(state="disabled")
        self.btn_client.config(state="disabled")
        self.ip_entry.config(state="disabled")
        self.btn_stop.config(state="normal")
        threading.Thread(target=self.run_server, daemon=True).start()

    def run_server(self):
        try:
            self.server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server_sock.bind(('0.0.0.0', PORT))
            self.server_sock.listen(16)
            self.set_status(MSG[self.lang]["wait"].format(PORT))
            while not self.stop_event.is_set():
                conn, addr = self.server_sock.accept()
                threading.Thread(target=self.handle_client, args=(conn, addr), daemon=True).start()
        except Exception as e:
            if not self.stop_event.is_set():
                self.set_status(f"Error: {e}")
        finally:
            self.reset_ui()

    def handle_client(self, conn, addr):
        try:
            configure_socket(conn)
            with conn:
                mode = recv_exact(conn, 1)
                if mode == b'P':
                    for _ in range(10):
                        if not recv_exact(conn, 1): break
                        conn.sendall(b'P')
                elif mode == b'U':
                    while not self.stop_event.is_set() and conn.recv(BUFFER_SIZE): pass
                    conn.sendall(b'K')
                elif mode == b'D':
                    payload = b'0' * BUFFER_SIZE
                    end_time = time.time() + DURATION
                    while not self.stop_event.is_set() and time.time() < end_time:
                        conn.sendall(payload)
        except Exception:
            pass

# Часть 13: Клиентская часть — проверка IP, запуск и измерение пинга
    def start_client_thread(self):
        server_ip = self.ip_entry.get().strip()
        if not server_ip or server_ip.endswith("."):
            messagebox.showwarning(MSG[self.lang]["err_t"], MSG[self.lang]["err_ip"])
            return
        self.stop_event.clear()
        self.btn_client.config(state="disabled")
        self.btn_server.config(state="disabled")
        self.ip_entry.config(state="disabled")
        self.btn_stop.config(state="normal")
        self.update_labels("...", "...", "...")
        threading.Thread(target=self.run_client, args=(server_ip,), daemon=True).start()

    def measure_ping(self, server_ip):
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        configure_socket(sock)
        sock.settimeout(3)
        sock.connect((server_ip, PORT))
        with self.lock:
            self.active_sockets.append(sock)
        sock.sendall(b'P')
        pings = []
        for _ in range(10):
            if self.stop_event.is_set(): break
            t0 = time.perf_counter()
            sock.sendall(b'P')
            recv_exact(sock, 1)
            pings.append((time.perf_counter() - t0) * 1000)
        sock.close()
        return sum(pings) / len(pings) if pings else 0

# Часть 14: Многопоточные воркеры Upload и Download с обработкой сбоев
    def upload_worker(self, server_ip):
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            configure_socket(sock)
            sock.settimeout(3)
            sock.connect((server_ip, PORT))
            sock.settimeout(None)
            with self.lock:
                self.active_sockets.append(sock)
            sock.sendall(b'U')
            payload = b'0' * BUFFER_SIZE
            end_time = time.perf_counter() + DURATION
            while not self.stop_event.is_set() and time.perf_counter() < end_time:
                sock.sendall(payload)
                with self.lock:
                    self.total_bytes += BUFFER_SIZE
            sock.shutdown(socket.SHUT_WR)
            recv_exact(sock, 1)
            sock.close()
        except Exception:
            self.stop_event.set()

    def download_worker(self, server_ip):
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            configure_socket(sock)
            sock.settimeout(3)
            sock.connect((server_ip, PORT))
            sock.settimeout(None)
            with self.lock:
                self.active_sockets.append(sock)
            sock.sendall(b'D')
            while not self.stop_event.is_set():
                data = sock.recv(BUFFER_SIZE)
                if not data: break
                with self.lock:
                    self.total_bytes += len(data)
            sock.close()
        except Exception:
            self.stop_event.set()

# Часть 15: Управление фазами теста, обработка ошибок и точка входа
    def run_transfer_phase(self, server_ip, worker_fn, color, title):
        self.total_bytes = 0
        self.speed_points = []
        threads = [threading.Thread(target=worker_fn, args=(server_ip,), daemon=True) for _ in range(STREAMS)]
        t_start = time.perf_counter()
        last_t, last_b = t_start, 0
        for t in threads: t.start()
        while any(t.is_alive() for t in threads) and not self.stop_event.is_set():
            time.sleep(0.25)
            now = time.perf_counter()
            with self.lock: curr_b = self.total_bytes
            self.speed_points.append(((curr_b - last_b) * 8) / ((now - last_t) * 1_000_000))
            last_t, last_b = now, curr_b
            self.root.after(0, lambda c=color, l=title: self.draw_graph(c, l))
        for t in threads: t.join()
        return (self.total_bytes * 8) / ((time.perf_counter() - t_start) * 1_000_000)

    def run_client(self, server_ip):
        m = MSG[self.lang]
        try:
            self.set_status(m["conn"].format(server_ip))
            avg_ping = self.measure_ping(server_ip)
            self.root.after(0, lambda: self.update_labels(f"{avg_ping:.2f} мс", "...", "..."))
            if self.stop_event.is_set(): return
            self.set_status(m["m_up"].format(STREAMS))
            up_mbps = self.run_transfer_phase(server_ip, self.upload_worker, "#4caf50", "Upload")
            self.root.after(0, lambda: self.update_labels(f"{avg_ping:.2f} мс", f"{up_mbps:.2f} Мбит/с", "..."))
            if self.stop_event.is_set(): return
            time.sleep(0.2)
            self.set_status(m["m_down"].format(STREAMS))
            down_mbps = self.run_transfer_phase(server_ip, self.download_worker, "#2196f3", "Download")
            self.root.after(0, lambda: self.update_labels(f"{avg_ping:.2f} мс", f"{up_mbps:.2f} Мбит/с", f"{down_mbps:.2f} Мбит/с"))
            if not self.stop_event.is_set():
                self.save_history(server_ip, avg_ping, up_mbps, down_mbps)
                self.set_status(m["done"])
        except Exception as e:
            if not self.stop_event.is_set():
                self.set_status(m["err_t"])
                self.root.after(0, lambda: messagebox.showerror(m["err_t"], m["err_conn"].format(e)))
        finally:
            with self.lock: self.active_sockets.clear()
            self.reset_ui()

if __name__ == "__main__":
    root = tk.Tk()
    app = SpeedTestApp(root)
    root.mainloop()

