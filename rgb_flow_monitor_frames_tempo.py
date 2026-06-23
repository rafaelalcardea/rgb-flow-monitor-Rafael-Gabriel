"""
RGB Flow Monitor - Frames e Tempo

Processa vídeos de análise em fluxo com detecção por smartphone.
Permite selecionar uma ROI circular e escolher o intervalo por tempo (s)
ou por número dos frames. Exporta TODOS os valores RGB frame a frame.

Requisitos:
    pip install opencv-python numpy pandas matplotlib pillow openpyxl

Execução:
    python rgb_flow_monitor_frames_tempo.py
"""

import os
import cv2
import numpy as np
import pandas as pd
import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


class RGBFlowMonitor:
    def __init__(self, root):
        self.root = root
        self.root.title("RGB Flow Monitor - Frames e Tempo")
        self.root.geometry("1250x820")

        self.video_path = None
        self.cap = None
        self.total_frames = 0
        self.fps = 30.0
        self.duration_s = 0.0
        self.current_frame_index = 0
        self.current_frame_bgr = None

        self.roi_center = None
        self.roi_radius = tk.IntVar(value=35)
        self.mode = tk.StringVar(value="tempo")
        self.results_df = None
        self.display_scale = 1.0

        self.build_interface()

    def build_interface(self):
        left = tk.Frame(self.root)
        left.pack(side=tk.LEFT, fill=tk.Y, padx=8, pady=8)

        right = tk.Frame(self.root)
        right.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=8, pady=8)

        tk.Button(left, text="Abrir vídeo", command=self.open_video, width=34).pack(pady=4)

        self.info_label = tk.Label(left, text="Nenhum vídeo carregado", justify=tk.LEFT)
        self.info_label.pack(pady=4)

        mode_box = tk.LabelFrame(left, text="Selecionar intervalo por")
        mode_box.pack(fill=tk.X, pady=8)
        tk.Radiobutton(mode_box, text="Tempo do vídeo, em segundos", variable=self.mode, value="tempo").pack(anchor="w")
        tk.Radiobutton(mode_box, text="Número dos frames", variable=self.mode, value="frames").pack(anchor="w")

        time_box = tk.LabelFrame(left, text="Intervalo por tempo")
        time_box.pack(fill=tk.X, pady=8)
        tk.Label(time_box, text="Tempo inicial (s)").pack(anchor="w")
        self.start_time_entry = tk.Entry(time_box, width=30)
        self.start_time_entry.insert(0, "0.0")
        self.start_time_entry.pack(pady=2)
        tk.Label(time_box, text="Tempo final (s)").pack(anchor="w")
        self.end_time_entry = tk.Entry(time_box, width=30)
        self.end_time_entry.insert(0, "0.0")
        self.end_time_entry.pack(pady=2)

        frame_box = tk.LabelFrame(left, text="Intervalo por frames")
        frame_box.pack(fill=tk.X, pady=8)
        tk.Label(frame_box, text="Frame inicial").pack(anchor="w")
        self.start_frame_entry = tk.Entry(frame_box, width=30)
        self.start_frame_entry.insert(0, "0")
        self.start_frame_entry.pack(pady=2)
        tk.Label(frame_box, text="Frame final").pack(anchor="w")
        self.end_frame_entry = tk.Entry(frame_box, width=30)
        self.end_frame_entry.insert(0, "0")
        self.end_frame_entry.pack(pady=2)

        roi_box = tk.LabelFrame(left, text="Região de interesse - ROI")
        roi_box.pack(fill=tk.X, pady=8)
        tk.Label(roi_box, text="Raio da ROI circular (pixels)").pack(anchor="w")
        self.radius_entry = tk.Entry(roi_box, width=30, textvariable=self.roi_radius)
        self.radius_entry.pack(pady=2)
        tk.Button(roi_box, text="Usar ROI padrão: x=365, y=380, r=35", command=self.use_default_roi, width=34).pack(pady=4)
        self.roi_label = tk.Label(roi_box, text="ROI: não selecionada", justify=tk.LEFT)
        self.roi_label.pack(pady=4)

        nav_box = tk.LabelFrame(left, text="Navegação")
        nav_box.pack(fill=tk.X, pady=8)
        self.frame_slider = tk.Scale(nav_box, from_=0, to=0, orient=tk.HORIZONTAL, length=280, command=self.on_slider_change)
        self.frame_slider.pack(pady=2)
        tk.Button(nav_box, text="Frame atual como inicial", command=self.set_current_as_start, width=34).pack(pady=3)
        tk.Button(nav_box, text="Frame atual como final", command=self.set_current_as_end, width=34).pack(pady=3)

        tk.Button(left, text="Processar intervalo", command=self.process_interval, width=34).pack(pady=(14, 4))
        tk.Button(left, text="Exportar CSV", command=self.export_csv, width=34).pack(pady=4)
        tk.Button(left, text="Exportar Excel", command=self.export_excel, width=34).pack(pady=4)

        help_text = (
            "Resumo:\n"
            "Exporta todos os frames do intervalo selecionado.\n"
            "A seleção pode ser feita por tempo ou por número dos frames.\n"
            "Não há busca de pico, máximo ou replicata."
        )
        tk.Label(left, text=help_text, justify=tk.LEFT, wraplength=285).pack(pady=10)

        self.image_label = tk.Label(right, bg="black")
        self.image_label.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        self.image_label.bind("<Button-1>", self.on_image_click)

        self.figure = Figure(figsize=(8.8, 3.2), dpi=100)
        self.ax = self.figure.add_subplot(111)
        self.ax.set_xlabel("Tempo (s)")
        self.ax.set_ylabel("Intensidade média")
        self.ax.set_title("RGB em função do tempo")
        self.canvas = FigureCanvasTkAgg(self.figure, master=right)
        self.canvas.get_tk_widget().pack(side=tk.BOTTOM, fill=tk.X)

    def open_video(self):
        path = filedialog.askopenfilename(
            title="Selecionar vídeo",
            filetypes=[("Vídeos", "*.mp4 *.avi *.mov *.mkv"), ("Todos os arquivos", "*.*")]
        )
        if not path:
            return
        cap = cv2.VideoCapture(path)
        if not cap.isOpened():
            messagebox.showerror("Erro", "Não foi possível abrir o vídeo.")
            return
        self.video_path = path
        self.cap = cap
        self.total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps_read = cap.get(cv2.CAP_PROP_FPS)
        self.fps = fps_read if fps_read and fps_read > 0 else 30.0
        self.duration_s = self.total_frames / self.fps if self.fps > 0 else 0.0

        self.start_time_entry.delete(0, tk.END)
        self.start_time_entry.insert(0, "0.0")
        self.end_time_entry.delete(0, tk.END)
        self.end_time_entry.insert(0, f"{self.duration_s:.3f}")
        self.start_frame_entry.delete(0, tk.END)
        self.start_frame_entry.insert(0, "0")
        self.end_frame_entry.delete(0, tk.END)
        self.end_frame_entry.insert(0, str(max(0, self.total_frames - 1)))
        self.frame_slider.config(from_=0, to=max(0, self.total_frames - 1))

        self.info_label.config(text=(
            f"Arquivo: {os.path.basename(path)}\n"
            f"Frames: {self.total_frames}\n"
            f"FPS: {self.fps:.3f}\n"
            f"Duração: {self.duration_s:.3f} s"
        ))
        self.show_frame(0)

    def show_frame(self, frame_index):
        if self.cap is None:
            return
        frame_index = int(frame_index)
        frame_index = max(0, min(frame_index, self.total_frames - 1))
        self.cap.set(cv2.CAP_PROP_POS_FRAMES, frame_index)
        ok, frame = self.cap.read()
        if not ok:
            return
        self.current_frame_index = frame_index
        self.current_frame_bgr = frame.copy()
        self.frame_slider.set(frame_index)
        self.display_frame()

    def display_frame(self):
        if self.current_frame_bgr is None:
            return
        frame = self.current_frame_bgr.copy()
        if self.roi_center is not None:
            x, y = self.roi_center
            r = int(self.roi_radius.get())
            cv2.circle(frame, (x, y), r, (0, 255, 255), 2)
            cv2.circle(frame, (x, y), 2, (0, 255, 255), -1)
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        max_w, max_h = 910, 570
        h, w = frame_rgb.shape[:2]
        self.display_scale = min(max_w / w, max_h / h, 1.0)
        resized = cv2.resize(frame_rgb, (int(w * self.display_scale), int(h * self.display_scale)))
        img = Image.fromarray(resized)
        self.tk_img = ImageTk.PhotoImage(img)
        self.image_label.config(image=self.tk_img)

    def on_slider_change(self, value):
        if self.cap is None:
            return
        value = int(float(value))
        if value != self.current_frame_index:
            self.show_frame(value)

    def on_image_click(self, event):
        if self.current_frame_bgr is None:
            return
        x = int(event.x / self.display_scale)
        y = int(event.y / self.display_scale)
        h, w = self.current_frame_bgr.shape[:2]
        x = max(0, min(x, w - 1))
        y = max(0, min(y, h - 1))
        self.roi_center = (x, y)
        self.update_roi_label()
        self.display_frame()

    def use_default_roi(self):
        self.roi_center = (365, 380)
        self.roi_radius.set(35)
        self.update_roi_label()
        self.display_frame()

    def update_roi_label(self):
        if self.roi_center is None:
            self.roi_label.config(text="ROI: não selecionada")
            return
        x, y = self.roi_center
        r = int(self.roi_radius.get())
        area = np.pi * r * r
        self.roi_label.config(text=(
            f"Centro: x={x}, y={y}\n"
            f"Raio: {r} pixels\n"
            f"Área aproximada: {area:.2f} pixels²"
        ))

    def set_current_as_start(self):
        self.start_frame_entry.delete(0, tk.END)
        self.start_frame_entry.insert(0, str(self.current_frame_index))
        self.start_time_entry.delete(0, tk.END)
        self.start_time_entry.insert(0, f"{self.current_frame_index / self.fps:.3f}")

    def set_current_as_end(self):
        self.end_frame_entry.delete(0, tk.END)
        self.end_frame_entry.insert(0, str(self.current_frame_index))
        self.end_time_entry.delete(0, tk.END)
        self.end_time_entry.insert(0, f"{self.current_frame_index / self.fps:.3f}")

    def get_interval(self):
        if self.cap is None:
            messagebox.showwarning("Aviso", "Abra um vídeo antes de processar.")
            return None
        if self.roi_center is None:
            messagebox.showwarning("Aviso", "Selecione uma ROI clicando na imagem ou usando a ROI padrão.")
            return None
        try:
            radius = int(self.roi_radius.get())
            if self.mode.get() == "tempo":
                t0 = float(self.start_time_entry.get().replace(",", "."))
                t1 = float(self.end_time_entry.get().replace(",", "."))
                start = int(round(t0 * self.fps))
                end = int(round(t1 * self.fps))
            else:
                start = int(self.start_frame_entry.get())
                end = int(self.end_frame_entry.get())
        except ValueError:
            messagebox.showerror("Erro", "Verifique os valores do intervalo e do raio.")
            return None
        if radius <= 0:
            messagebox.showerror("Erro", "O raio da ROI deve ser maior que zero.")
            return None
        start = max(0, start)
        end = min(self.total_frames - 1, end)
        if start > end:
            messagebox.showerror("Erro", "O início do intervalo deve ser menor ou igual ao final.")
            return None
        return start, end, radius

    def process_interval(self):
        interval = self.get_interval()
        if interval is None:
            return
        start, end, radius = interval
        cx, cy = self.roi_center
        rows = []
        self.cap.set(cv2.CAP_PROP_POS_FRAMES, start)
        for frame_index in range(start, end + 1):
            ok, frame_bgr = self.cap.read()
            if not ok:
                break
            h, w = frame_bgr.shape[:2]
            if cx < 0 or cx >= w or cy < 0 or cy >= h:
                messagebox.showerror("Erro", "O centro da ROI está fora da imagem.")
                return
            yy, xx = np.ogrid[:h, :w]
            mask = (xx - cx) ** 2 + (yy - cy) ** 2 <= radius ** 2
            n_pixels = int(mask.sum())
            if n_pixels == 0:
                messagebox.showerror("Erro", "A ROI não contém pixels válidos.")
                return
            frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
            r_vals = frame_rgb[:, :, 0][mask].astype(float)
            g_vals = frame_rgb[:, :, 1][mask].astype(float)
            b_vals = frame_rgb[:, :, 2][mask].astype(float)
            r_mean = float(np.mean(r_vals))
            g_mean = float(np.mean(g_vals))
            b_mean = float(np.mean(b_vals))
            gray_mean = float(np.mean((r_vals + g_vals + b_vals) / 3.0))
            rows.append({
                "video": os.path.basename(self.video_path),
                "frame": frame_index,
                "time_s": frame_index / self.fps,
                "roi_center_x_px": cx,
                "roi_center_y_px": cy,
                "roi_radius_px": radius,
                "roi_n_pixels": n_pixels,
                "R_mean": r_mean,
                "G_mean": g_mean,
                "B_mean": b_mean,
                "gray_mean": gray_mean
            })
        self.results_df = pd.DataFrame(rows)
        if self.results_df.empty:
            messagebox.showwarning("Aviso", "Nenhum frame foi processado.")
            return
        self.plot_results()
        messagebox.showinfo("Concluído", f"{len(self.results_df)} frames processados.")

    def plot_results(self):
        self.ax.clear()
        self.ax.plot(self.results_df["time_s"], self.results_df["R_mean"], label="R_mean")
        self.ax.plot(self.results_df["time_s"], self.results_df["G_mean"], label="G_mean")
        self.ax.plot(self.results_df["time_s"], self.results_df["B_mean"], label="B_mean")
        self.ax.set_xlabel("Tempo (s)")
        self.ax.set_ylabel("Intensidade média")
        self.ax.set_title("RGB em função do tempo")
        self.ax.legend()
        self.figure.tight_layout()
        self.canvas.draw()

    def export_csv(self):
        if self.results_df is None or self.results_df.empty:
            messagebox.showwarning("Aviso", "Não há resultados para exportar.")
            return
        path = filedialog.asksaveasfilename(title="Salvar CSV", defaultextension=".csv", filetypes=[("CSV", "*.csv")])
        if not path:
            return
        self.results_df.to_csv(path, index=False, sep=";", decimal=",")
        messagebox.showinfo("Arquivo salvo", f"CSV salvo em:\n{path}")

    def export_excel(self):
        if self.results_df is None or self.results_df.empty:
            messagebox.showwarning("Aviso", "Não há resultados para exportar.")
            return
        path = filedialog.asksaveasfilename(title="Salvar Excel", defaultextension=".xlsx", filetypes=[("Excel", "*.xlsx")])
        if not path:
            return
        self.results_df.to_excel(path, index=False)
        messagebox.showinfo("Arquivo salvo", f"Excel salvo em:\n{path}")


def main():
    root = tk.Tk()
    RGBFlowMonitor(root)
    root.mainloop()


if __name__ == "__main__":
    main()
