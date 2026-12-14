import numpy as np
import csv
import os

from pathlib import Path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODEL_DIR = PROJECT_ROOT / "models"
DATA_DIR = PROJECT_ROOT / "datasets"

def build_ironclad_serdes_database(num_samples=1500):
    """
    工業級 SerDes 瞎眼頻率特徵資料庫生成器 (純內建庫 + 6大黃金指紋 + 通道隨機化)
    """
    sps = 10
    N_features = 2000  # 每筆環境數據觀察開機前 2000 拍
    output_filename = DATA_DIR / "serdes_ml_database.csv"
    
    print("=====================================================================")
    print("🚀 正在啟動工業級 [智慧型 SerDes 頻率粗調特徵資料庫] 生成協議...")
    print(f"📊 預計模擬相異 Link 環境總數: {num_samples} 組 (涵蓋隨機通道衰減、動態雜訊)")
    print("=====================================================================\n")
    
    # 確保每次生成隨機種子一致，方便你的論文數據重現
    np.random.seed(777)
    
    with open(output_filename, mode='w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        
        # 6 大黃金特徵指紋 + Target 答案
        writer.writerow([
            'Feat_Std',          # 1. 電壓標準差
            'Feat_ZeroCross',     # 2. 瞎眼過零跳變率
            'Feat_MeanSlope',     # 3. 一階平均斜率
            'Feat_MaxSlope',      # 4. 隨機最大斜率衝擊
            'Feat_Autocorr',      # 5. 一階信號自相關性
            'Feat_PeakToPeak',    # 6. 電壓峰峰值
            'Target_PPM'          # 🎯 標籤答案：真實物理 PPM
        ])
        
        for s in range(num_samples):
            # 1. 隨機生成真實環境的物理 PPM (-100.0 ~ +100.0)
            random_ppm = np.random.uniform(-100, 100)
            
            # 2. 🔥 【通道隨機化】：模擬真實晶片面對不同長度、衰減的電路板走線
            # 讓後幾拍的 ISI 衰減量隨機上下浮動，強迫模型學習真正的波形指紋，而非死背固定數值
            h_base = np.array([1.0, np.random.uniform(0.6, 0.8), np.random.uniform(0.3, 0.5), np.random.uniform(0.1, 0.3), 0.1])
            h = h_base / np.sum(np.abs(h_base))
            
            # 3. 隨機生成隨機熱雜訊振幅 (SNR 動態變化)
            noise_std = np.random.uniform(0.01, 0.03)
            
            # 4. 產生隨機 PAM4 傳送符號並通過動態通道
            tx_symbols = np.array([-3, -1, 1, 3])[np.random.randint(0, 4, N_features + 100)]
            rx_signal_discrete = np.convolve(np.repeat(tx_symbols, sps), h, mode='same')
            rx_signal_discrete += noise_std * np.random.randn(len(rx_signal_discrete))
            time_axis_discrete = np.arange(len(rx_signal_discrete))
            
            # 5. 執行鐵律戰術：時脈相位絕對死鎖在 5.0，靜態收集這 2000 拍內被 PPM 差溫水煮青蛙的波形
            y_features = []
            for i in range(1, N_features):
                ppm_drift = i * (random_ppm / 1e6) * sps
                exact_data_t = i * sps + (5.0 + ppm_drift)
                
                # 🛡️ 硬體邊界安全防撞牆
                t_start = max(0, int(exact_data_t) - 50)
                t_end = min(len(rx_signal_discrete), int(exact_data_t) + 50)
                
                val = np.interp(exact_data_t, time_axis_discrete[t_start:t_end], rx_signal_discrete[t_start:t_end])
                y_features.append(val)
                
            y_features = np.array(y_features)
            
            # 🧠 【6 大黃金時域特徵微創手術】
            feat_std = np.std(y_features)                                           # 1. 總能量方差
            feat_zero_cross = np.mean(np.diff(np.sign(y_features)) != 0)            # 2. 擠壓或拉伸的跨零點率
            feat_slope = np.mean(np.abs(np.diff(y_features)))                       # 3. 平均一階粗糙度
            feat_max_slope = np.max(np.abs(np.diff(y_features)))                    # 4. 最大過渡斜率
            feat_autocorr = np.corrcoef(y_features[:-1], y_features[1:])[0, 1]     # 5. 鄰拍衰減相關性
            feat_p2p = np.max(y_features) - np.min(y_features)                      # 6. 包絡線峰峰值
            
            # 寫入實體 CSV
            writer.writerow([feat_std, feat_zero_cross, feat_slope, feat_max_slope, feat_autocorr, feat_p2p, random_ppm])
            
            # 進度條提示
            if (s + 1) % 150 == 0:
                print(f"🔄 已成功攻克並寫入 {s + 1} / {num_samples} 組複雜環境特徵...")

    print("\n=====================================================================")
    print(f"✨ [大勝利] 工業級鋼鐵特徵資料庫建置成功！")
    print(f"💾 實體檔案已穩穩寫入: '{os.path.abspath(output_filename)}'")
    print("=====================================================================")

# 執行最強生成器
build_ironclad_serdes_database(num_samples=1500)