import numpy as np
import csv
import os

from pathlib import Path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODEL_DIR = PROJECT_ROOT / "models"
DATA_DIR = PROJECT_ROOT / "datasets"
import matplotlib.pyplot as plt

# =====================================================================
# 🧠 1. 32核 鋼鐵神經網絡架構 (6 Input -> 32 Hidden -> 1 Output)
# =====================================================================
class IroncladSerDesBrain:
    def __init__(self, input_size=6, hidden_size=32, output_size=1):
        # 實施 He (Kaiming) 初始化，確保深度矩陣在開機時不會梯度爆炸
        np.random.seed(888)
        self.W1 = np.random.randn(input_size, hidden_size) * np.sqrt(2. / input_size)
        self.b1 = np.zeros((1, hidden_size))
        self.W2 = np.random.randn(hidden_size, output_size) * np.sqrt(2. / hidden_size)
        self.b2 = np.zeros((1, output_size))
        
    def relu(self, x): return np.maximum(0, x)
    def relu_deriv(self, x): return (x > 0).astype(float)
    
    def forward(self, X):
        self.Z1 = np.dot(X, self.W1) + self.b1
        self.A1 = self.relu(self.Z1)
        self.Z2 = np.dot(self.A1, self.W2) + self.b2
        return self.Z2

    def train(self, X, Y, epochs=4000, initial_lr=0.05):
        loss_history = []
        lr = initial_lr
        
        print("🏋️‍♂️ 鋼鐵神經網路正在進行高強度反向傳播 (Backpropagation) 訓練...")
        print(f"📐 輸入特徵維度: {X.shape[1]} | 訓練樣本總數: {X.shape[0]} 筆")
        
        for epoch in range(epochs):
            # 🔄 學習率動態衰減 (Learning Rate Decay)：每 800 步讓步長減半，追求極限精準度
            if (epoch + 1) % 800 == 0:
                lr *= 0.5
                print(f"📉 觸發動態齒輪變速：學習率衰減至 {lr:.5f}")
                
            # 前向傳播 (Forward Pass)
            predictions = self.forward(X)
            loss = np.mean((predictions - Y) ** 2)
            loss_history.append(loss)
            
            # 反向傳播 (Backpropagation)
            dLoss_dPred = 2 * (predictions - Y) / X.shape[0]
            dW2 = np.dot(self.A1.T, dLoss_dPred)
            db2 = np.sum(dLoss_dPred, axis=0, keepdims=True)
            
            dA1 = np.dot(dLoss_dPred, self.W2.T)
            dZ1 = dA1 * self.relu_deriv(self.Z1)
            dW1 = np.dot(X.T, dZ1)
            db1 = np.sum(dZ1, axis=0, keepdims=True)
            
            # 權重升級
            self.W2 -= lr * dW2; self.b2 -= lr * db2
            self.W1 -= lr * dW1; self.b1 -= lr * db1
            
            if (epoch + 1) % 500 == 0 or epoch == 0:
                print(f"🔄 Step {epoch + 1:4d}/{epochs} | 當前預測均方誤差 (Loss): {loss:.6f}")
                
        return loss_history

# =====================================================================
# 📂 2. 純靠內建庫讀取 6 維黃金特徵資料庫
# =====================================================================
def load_ironclad_database(filename="serdes_ml_database.csv"):
    X_list = []
    Y_list = []
    
    if not os.path.exists(filename):
        raise FileNotFoundError(f"❌ 找不到 '{filename}'！請確認前一步的 build_ironclad_dataset.py 有成功執行！")
        
    with open(filename, mode='r', encoding='utf-8') as f:
        reader = csv.reader(f)
        header = next(reader)  # 跳過表頭
        
        for row in reader:
            if not row: continue
            # 讀取 6 個黃金指紋特徵
            feats = [float(x) for x in row[:6]]
            # 讀取答案 Target PPM
            target = float(row[6])
            
            X_list.append(feats)
            Y_list.append([target])
            
    return np.array(X_list), np.array(Y_list)

# 執行載入
X_raw, Y_raw = load_ironclad_database(DATA_DIR / "serdes_ml_database.csv")
print(f"\n✅ 實體資料庫載入完畢！成功解鎖 {X_raw.shape[0]} 筆多維抗噪環境數據。")

# 🧠 【防禦必備：Z-score 標準化矩陣計算】
X_mean, X_std = np.mean(X_raw, axis=0), np.std(X_raw, axis=0)
X_norm = (X_raw - X_mean) / X_std

Y_mean, Y_std = np.mean(Y_raw), np.std(Y_raw)
Y_norm = (Y_raw - Y_mean) / Y_std

# =====================================================================
# ⚡ 3. 實施大腦極限逼近訓練
# =====================================================================
ironclad_brain = IroncladSerDesBrain(input_size=6, hidden_size=32, output_size=1)
losses = ironclad_brain.train(X_norm, Y_norm, epochs=4000, initial_lr=0.06)

# =====================================================================
# 💾 4. 封裝並儲存 32核 大腦記憶體 (.npy 檔案)
# =====================================================================
np.save(MODEL_DIR / "ironclad_brain_W1.npy", ironclad_brain.W1)
np.save(MODEL_DIR / "ironclad_brain_b1.npy", ironclad_brain.b1)
np.save(MODEL_DIR / "ironclad_brain_W2.npy", ironclad_brain.W2)
np.save(MODEL_DIR / "ironclad_brain_b2.npy", ironclad_brain.b2)

# 儲存 6 維標準化公式母數
np.savez(MODEL_DIR / "normalization_params.npz", X_mean=X_mean, X_std=X_std, Y_mean=Y_mean, Y_std=Y_std)

print("\n💾 💾 ✨ [鋼鐵防禦大腦存檔完成]：32核權重矩陣與標準化記憶已永久固定！")

# =====================================================================
# 📊 5. 繪製並驗證學習落底曲線
# =====================================================================
plt.figure(figsize=(9, 4.5))
plt.plot(losses, color='crimson', lw=2.5, label='MLP Training Loss')
plt.title("32-Core Ironclad MLP Optimization Curve (Dynamic LR)", fontsize=12, fontweight='bold')
plt.xlabel("Training Epochs")
plt.ylabel("Mean Squared Error (Loss)")
plt.grid(True)
plt.legend()
plt.tight_layout()
plt.show()