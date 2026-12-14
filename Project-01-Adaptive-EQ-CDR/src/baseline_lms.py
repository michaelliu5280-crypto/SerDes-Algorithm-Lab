import numpy as np
import matplotlib.pyplot as plt

# ==========================================
# 1. 參數設定與訊號產生 (TX)
# ==========================================
N = 4000
bits = np.random.randint(0, 2, N)
symbols = bits.reshape(-1, 2)

def pam4_map(b):
    if b[0]==0 and b[1]==0: return -3
    elif b[0]==0 and b[1]==1: return -1
    elif b[0]==1 and b[1]==1: return 1
    else: return 3

tx_symbols = np.array([pam4_map(b) for b in symbols])
sps = 10  # Samples per symbol
tx_signal = np.repeat(tx_symbols, sps)

# ==========================================
# 2. 通道與雜訊 (Channel & Noise)
# ==========================================
h = np.array([1, 0.4, 0.2])  # 模擬通道 ISI
rx_channel = np.convolve(tx_signal, h, mode='same')

SNR_dB = 25
signal_power = np.mean(rx_channel**2)
noise_power = signal_power / (10**(SNR_dB/10))
noise = np.sqrt(noise_power) * np.random.randn(len(rx_channel))
rx = rx_channel + noise

# ==========================================
# 3. 適應性等化器 (LMS Equalizer)
# ==========================================
# 我們在接收端對每個 Symbol 的中心點進行採樣等化
# 由於 sps=10，我們每隔 10 個點取一個樣本
rx_sampled = rx[sps//2::sps] 
ideal_target = tx_symbols  # 訓練用的理想標籤

num_taps = 5
w = np.zeros(num_taps)
w[num_taps//2] = 1.0  # 初始權重，中間設為 1
mu = 0.01             # 學習率 (Step size)
equalized_symbols = np.zeros(len(rx_sampled))

# LMS 演算法核心迴圈
for i in range(num_taps, len(rx_sampled)):
    x = rx_sampled[i:i-num_taps:-1]  # 取得當前緩衝區的訊號
    y = np.dot(w, x)                 # 濾波輸出
    equalized_symbols[i] = y
    
    # 判決 (Slicer): 找出最接近的 PAM4 理想準位 (-3, -1, 1, 3)
    target_levels = np.array([-3, -1, 1, 3])
    ideal = target_levels[np.argmin(np.abs(target_levels - y))]
    
    error = ideal - y                # 計算誤差
    w = w + mu * error * x           # 更新權重

# 將等化後的符號還原成波形以便畫眼圖
rx_equalized_signal = np.repeat(equalized_symbols, sps)

# ==========================================
# 4. 繪圖函式
# ==========================================
def plot_eyes(sig_before, sig_after, sps):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
    
    num_traces = 300
    for i in range(num_traces):
        start = i * sps
        end = start + 2*sps
        if end < len(sig_before):
            ax1.plot(sig_before[start:end], color='blue', alpha=0.05)
            ax2.plot(sig_after[start:end], color='red', alpha=0.05)
    
    ax1.set_title("Before Equalization (ISI present)")
    ax1.set_ylim([-7, 7])
    ax2.set_title("After LMS Equalization (Eyes Opened)")
    ax2.set_ylim([-7, 7])
    plt.show()

print(f"收斂後的等化器係數 (Weights): {w}")
plot_eyes(rx, rx_equalized_signal, sps)