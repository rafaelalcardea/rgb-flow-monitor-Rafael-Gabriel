RGB Flow Monitor - Frames e Tempo

Este software processa vídeos obtidos em análise em fluxo com detecção por smartphone.

Funções:
- abrir vídeo;
- selecionar uma ROI circular;
- selecionar intervalo por tempo do vídeo ou por número dos frames;
- extrair R_mean, G_mean, B_mean e gray_mean para todos os frames selecionados;
- exportar CSV ou Excel.

O software não procura picos, não seleciona máximos e não separa replicatas.
Ele exporta todos os frames contidos no intervalo selecionado.

Instalação:
pip install opencv-python numpy pandas matplotlib pillow openpyxl

Execução:
python rgb_flow_monitor_frames_tempo.py

ROI padrão:
x = 365 pixels
y = 380 pixels
r = 35 pixels
Área aproximada = pi x 35² = 3848,45 pixels²

Colunas exportadas:
video, frame, time_s, roi_center_x_px, roi_center_y_px, roi_radius_px, roi_n_pixels, R_mean, G_mean, B_mean, gray_mean
