# Часть 1: Импорты, константы и вспомогательные функции сокета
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

# Часть 2: Инициализация главного окна, переменных и блока сервера
class SpeedTestApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Тест скорости локальной сети Pro")
        self.root.geometry("440x560")
        self.root.resizable(False, False)

        self.stop_event = threading.Event()
        self.server_sock = None
        self.active_sockets = []
        self.lock = threading.Lock()
        self.total_bytes = 0
        self.speed_points = []

        local_ip = self.get_local_ip()
        tk.Label(root, text=f"Ваш локальный IP: {local_ip}", font=("Arial", 10, "bold")).pack(pady=(8, 4))

        srv_frame = tk.LabelFrame(root, text="Режим Сервера (принимающий ПК)", padx=10, pady=6)
        srv_frame.pack(fill="x", padx=15, pady=3)
        self.btn_server = tk.Button(srv_frame, text="Запустить сервер", command=self.start_server_thread, bg="#e1f5fe")
        self.btn_server.pack(fill="x")

        cli_frame = tk.LabelFrame(root, text="Режим Клиента (проверяющий ПК)", padx=10, pady=6)
        cli_frame.pack(fill="x", padx=15, pady=3)
        ip_row = tk.Frame(cli_frame)
        ip_row.pack(fill="x", pady=(0, 5))
        tk.Label(ip_row, text="IP сервера:").pack(side="left")
        self.ip_entry = tk.Entry(ip_row)

# Часть 3: Элементы управления клиента, результаты и холст графика
        self.ip_entry.insert(0, "192.168.88.")
        self.ip_entry.pack(side="left", fill="x", expand=True, padx=(5, 0))

        self.btn_client = tk.Button(cli_frame, text=f"Начать тест ({STREAMS} потока)", command=self.start_client_thread, bg="#e8f5e9")
        self.btn_client.pack(fill="x")

        self.btn_stop = tk.Button(root, text="Остановить / Сбросить", command=self.stop_all, bg="#ffebee", state="disabled")
        self.btn_stop.pack(fill="x", padx=15, pady=3)

        res_frame = tk.LabelFrame(root, text="Результаты", padx=10, pady=6)
        res_frame.pack(fill="both", expand=True, padx=15, pady=3)

        self.lbl_ping = tk.Label(res_frame, text="Пинг (задержка): —", font=("Arial", 10))
        self.lbl_ping.pack(anchor="w")
        self.lbl_upload = tk.Label(res_frame, text="Отдача (Upload): —", font=("Arial", 10, "bold"))
        self.lbl_upload.pack(anchor="w", pady=2)
        self.lbl_download = tk.Label(res_frame, text="Загрузка (Download): —", font=("Arial", 10, "bold"))
        self.lbl_download.pack(anchor="w")

        self.canvas = tk.Canvas(res_frame, height=130, bg="#fafafa", highlightthickness=1, highlightbackground="#cccccc")
        self.canvas.pack(fill="x", pady=(6, 4))

        self.btn_history = tk.Button(res_frame, text="Открыть историю замеров (CSV)", command=self.open_history)
        self.btn_history.pack(fill="x", pady=(4, 0))

        self.status_var = tk.StringVar(value="Готов к работе")
        tk.Label(root, textvariable=self.status_var, fg="gray").pack(pady=(0, 5))

# Часть 4: Отрисовка графика скорости и определение локального IP
    def draw_graph(self, color="#2196f3", label=""):
        self.canvas.delete("all")
        w, h = self.canvas.winfo_width(), 130
        if w <= 1:
            w = 380
        self.canvas.create_text(8, 8, anchor="nw", text=label, fill="#555555", font=("Arial", 8, "bold"))
        if len(self.speed_points) < 2:
            return
        max_val = max(max(self.speed_points), 10)
        self.canvas.create_text(w - 8, 8, anchor="ne", text=f"Пик: {max(self.speed_points):.1f} Мбит/с", fill="#555555", font=("Arial", 8))
        step_x = w / max(len(self.speed_points) - 1, 1)
        coords = []
        for i, val in enumerate(self.speed_points):
            x = i * step_x
            y = h - 10 - ((val / max_val) * (h - 30))
            coords.extend([x, y])
        self.canvas.create_line(*coords, fill=color, width=2, smooth=True)

    def get_local_ip(self):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.connect(("8.8.8.8", 80))
                return s.getsockname()[0]
        except Exception:
            return "Не определен"

    def set_status(self, text):
        self.root.after(0, lambda: self.status_var.set(text))

# Часть 5: Потокобезопасный сброс UI, остановка и работа с CSV-историей
    def reset_ui(self):
        def _reset():
            self.btn_client.config(state="normal")
            self.btn_server.config(state="normal")
            self.ip_entry.config(state="normal")
            self.btn_stop.config(state="disabled")
        self.root.after(0, _reset)

    def stop_all(self):
        self.stop_event.set()
        for sock in [self.server_sock] + self.active_sockets:
            if sock:
                try:
                    sock.close()
                except Exception:
                    pass
        self.active_sockets.clear()
        self.set_status("Остановлено. Можно ввести новый IP.")
        self.reset_ui()

    def save_history(self, target_ip, ping_ms, up_mbps, down_mbps):
        file_exists = os.path.isfile(HISTORY_FILE)
        with open(HISTORY_FILE, mode="a", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f, delimiter=";")
            if not file_exists:
                writer.writerow(["Дата и время", "IP сервера", "Пинг (мс)", "Отдача (Мбит/с)", "Загрузка (Мбит/с)"])
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            writer.writerow([now, target_ip, f"{ping_ms:.2f}", f"{up_mbps:.2f}", f"{down_mbps:.2f}"])

# Часть 6: Открытие CSV-файла и запуск серверного потока
    def open_history(self):
        if not os.path.exists(HISTORY_FILE):
            messagebox.showinfo("История", "История замеров пока пуста.")
            return
        if sys.platform == "win32":
            os.startfile(HISTORY_FILE)
        elif sys.platform == "darwin":
            subprocess.run(["open", HISTORY_FILE])
        else:
            subprocess.run(["xdg-open", HISTORY_FILE])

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
            self.set_status(f"Сервер ждет подключения на порту {PORT}...")
            while not self.stop_event.is_set():
                conn, addr = self.server_sock.accept()
                threading.Thread(target=self.handle_client, args=(conn, addr), daemon=True).start()

# Часть 7: Обработка клиентских потоков на сервере (Пинг, Upload, Download)
        except Exception as e:
            if not self.stop_event.is_set():
                self.set_status(f"Ошибка сервера: {e}")
        finally:
            self.reset_ui()

    def handle_client(self, conn, addr):
        try:
            configure_socket(conn)
            with conn:
                mode = recv_exact(conn, 1)
                if mode == b'P':
                    self.set_status(f"Тест с {addr[0]}...")
                    for _ in range(10):
                        if not recv_exact(conn, 1):
                            break
                        conn.sendall(b'P')
                elif mode == b'U':
                    while not self.stop_event.is_set() and conn.recv(BUFFER_SIZE):
                        pass
                    conn.sendall(b'K')
                elif mode == b'D':
                    payload = b'0' * BUFFER_SIZE
                    end_time = time.time() + DURATION
                    while not self.stop_event.is_set() and time.time() < end_time:
                        conn.sendall(payload)
            if not self.stop_event.is_set():
                self.set_status(f"Сервер готов. Последний тест: {addr[0]}")
        except Exception:
            pass

# Часть 8: Клиент — запуск потока, замер пинга и многопоточный Upload
    def start_client_thread(self):
        server_ip = self.ip_entry.get().strip()
        if not server_ip:
            messagebox.showwarning("Ошибка", "Введите IP-адрес сервера")
            return
        self.stop_event.clear()
        self.btn_client.config(state="disabled")
        self.btn_server.config(state="disabled")
        self.ip_entry.config(state="disabled")
        self.btn_stop.config(state="normal")
        threading.Thread(target=self.run_client, args=(server_ip,), daemon=True).start()

    def measure_ping(self, server_ip):
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        configure_socket(sock)
        sock.settimeout(5)
        sock.connect((server_ip, PORT))
        self.active_sockets.append(sock)
        sock.sendall(b'P')
        pings = []
        for _ in range(10):
            if self.stop_event.is_set():
                break
            t0 = time.perf_counter()
            sock.sendall(b'P')
            recv_exact(sock, 1)
            pings.append((time.perf_counter() - t0) * 1000)
        sock.close()
        return sum(pings) / len(pings) if pings else 0

# Часть 9: Вспомогательные потоки клиента для Upload и Download
    def upload_worker(self, server_ip):
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        configure_socket(sock)
        sock.settimeout(5)
        sock.connect((server_ip, PORT))
        sock.settimeout(None)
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

    def download_worker(self, server_ip):
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        configure_socket(sock)
        sock.settimeout(5)
        sock.connect((server_ip, PORT))
        sock.settimeout(None)
        self.active_sockets.append(sock)
        sock.sendall(b'D')
        while not self.stop_event.is_set():
            data = sock.recv(BUFFER_SIZE)
            if not data:
                break
            with self.lock:
                self.total_bytes += len(data)
        sock.close()

# Часть 10: Управление тестом, обновление графика в реальном времени и запуск
    def run_transfer_phase(self, server_ip, worker_fn, color, title):
        self.total_bytes = 0
        self.speed_points = []
        threads = [threading.Thread(target=worker_fn, args=(server_ip,), daemon=True) for _ in range(STREAMS)]
        t_start = time.perf_counter()
        last_t, last_b = t_start, 0
        for t in threads:
            t.start()
        while any(t.is_alive() for t in threads) and not self.stop_event.is_set():
            time.sleep(0.25)
            now = time.perf_counter()
            with self.lock:
                curr_b = self.total_bytes
            inst_mbps = ((curr_b - last_b) * 8) / ((now - last_t) * 1_000_000)
            self.speed_points.append(inst_mbps)
            last_t, last_b = now, curr_b
            self.root.after(0, lambda c=color, l=title: self.draw_graph(c, l))
        for t in threads:
            t.join()
        return (self.total_bytes * 8) / ((time.perf_counter() - t_start) * 1_000_000)

    def run_client(self, server_ip):
        try:
            self.set_status("Измерение пинга...")
            avg_ping = self.measure_ping(server_ip)
            self.root.after(0, lambda: self.lbl_ping.config(text=f"Пинг (задержка): {avg_ping:.2f} мс"))
            if self.stop_event.is_set():
                return
            self.set_status(f"Тест отдачи ({STREAMS} потока)...")
            up_mbps = self.run_transfer_phase(server_ip, self.upload_worker, "#4caf50", "Отдача (Upload)")
            self.root.after(0, lambda: self.lbl_upload.config(text=f"Отдача (Upload): {up_mbps:.2f} Мбит/с"))

# Часть 11: Завершение теста загрузки, обработка ошибок и точка входа
            if self.stop_event.is_set():
                return
            time.sleep(0.2)
            self.set_status(f"Тест загрузки ({STREAMS} потока)...")
            down_mbps = self.run_transfer_phase(server_ip, self.download_worker, "#2196f3", "Загрузка (Download)")
            self.root.after(0, lambda: self.lbl_download.config(text=f"Загрузка (Download): {down_mbps:.2f} Мбит/с"))
            if not self.stop_event.is_set():
                self.save_history(server_ip, avg_ping, up_mbps, down_mbps)
                self.set_status("Тест завершен и сохранен в историю!")
        except Exception as e:
            if not self.stop_event.is_set():
                self.set_status("Ошибка подключения")
                self.root.after(0, lambda: messagebox.showerror("Ошибка", f"Не удалось выполнить тест:\n{e}"))
        finally:
            self.active_sockets.clear()
            self.reset_ui()

if __name__ == "__main__":
    root = tk.Tk()
    app = SpeedTestApp(root)
    root.mainloop()

