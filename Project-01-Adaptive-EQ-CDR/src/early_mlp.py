import numpy as np
import matplotlib.pyplot as plt

# =====================================================================
# 🧠 1. 輕量級 MLP 類神經網路手刻架構 (用於硬體級硬體預測)
# =====================================================================
class LightMLP:
    def __init__(self, input_size=4, hidden_size=8, output_size=1):
        # 隨機初始化權重與偏置
        self.W1 = np.random.randn(input_size, hidden_size) * np.sqrt(2./input_size)
        self.b1 = np.zeros((1, hidden_size))
        self.W2 = np.random.randn(hidden_size, output_size) * np.sqrt(2./hidden_size)
        self.b2 = np.zeros((1, output_size))
        
    def relu(self, x): return np.maximum(0, x)
    def relu_deriv(self, x): return (x > 0).astype(float)
    
    def forward(self, X):
        self.Z1 = np.dot(X, self.W1) + self.b1
        self.A1 = self.relu(self.Z1)
        self.Z2 = np.dot(self.A1, self.W2) + self.b2
        return self.Z2  # 預測的 PPM 數值

    def train(self, X, Y, epochs=1000, lr=0.01):
        loss_history = []
        for epoch in range(epochs):
            # 前向傳播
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
            
            # 權重更新
            self.W2 -= lr * dW2; self.b2 -= lr * db2
            self.W1 -= lr * dW1; self.b1 -= lr * db1
        return loss_history

# =====================================================================
# 📊 2. 自動化資料生成器：模擬不同 PPM 環境下的「瞎眼時域特徵」
# =====================================================================
def generate_serdes_training_data(num_samples=200):
    X_data, Y_data = [], []
    sps = 10; N_features = 2000  # 收集前 2000 點做特徵提取
    
    h = np.array([1.0, 0.7, 0.4, 0.2, 0.1])
    h /= np.sum(np.abs(h))
    
    print("🚀 正在模擬真實 SerDes 通道，自動生成機器學習訓練資料集...")
    
    for _ in range(num_samples):
        # 隨機生成不同的環境難度：真實 PPM 在 -100 到 +100 之間隨機震盪
        random_ppm = np.random.uniform(-100, 100)
        
        tx_symbols = np.array([-3, -1, 1, 3])[np.random.randint(0, 4, N_features + 100)]
        rx_signal_discrete = np.convolve(np.repeat(tx_symbols, sps), h, mode='same')
        rx_signal_discrete += 0.02 * np.random.randn(len(rx_signal_discrete))
        time_axis = np.arange(len(rx_signal_discrete))
        
        # 嚴格執行你的戰術：開機相位死鎖在 5.0 收集特徵
        y_features = []
        for i in range(1, N_features):
            ppm_drift = i * (random_ppm / 1e6) * sps
            exact_data_t = i * sps + (5.0 + ppm_drift)
            # 線性插值
            val = np.interp(exact_data_t, time_axis[int(exact_data_t)-20:int(exact_data_t)+20], 
                            rx_signal_discrete[int(exact_data_t)-20:int(exact_data_t)+20])
            y_features.append(val)
            
        y_features = np.array(y_features)
        
        # 🧠 【特徵提取手術】：從瞎眼波形中榨取 4 個物理指紋
        feat_std = np.std(y_features)
        feat_zero_cross = np.mean(np.diff(np.sign(y_features)) != 0)
        feat_slope = np.mean(np.abs(np.diff(y_features)))
        feat_autocorr = np.corrcoef(y_features[:-1], y_features[1:])[0, 1]
        
        X_data.append([feat_std, feat_zero_cross, feat_slope, feat_autocorr])
        Y_data.append([random_ppm])
        
    return np.array(X_data), np.array(Y_data)

# =====================================================================
# 🎬 3. 主程式：啟動訓練與預報防禦驗證
# =====================================================================
X, Y = generate_serdes_training_data(num_samples=250)

# 特徵標準化 (Z-score Normalization) 確保類神經網路順利收斂
X_mean, X_std = np.mean(X, axis=0), np.std(X, axis=0)
X_norm = (X - X_mean) / X_std
Y_mean, Y_std = np.mean(Y), np.std(Y)
Y_norm = (Y - Y_mean) / Y_std

# 初始化網路並進行訓練
mlp = LightMLP(input_size=4, hidden_size=12, output_size=1)
print("🏋️‍♂️ 資料生成完畢！神經網路正在進行 Backpropagation 訓練...")
losses = mlp.train(X_norm, Y_norm, epochs=2500, lr=0.05)

# --- 📊 繪圖：展示機器學習的學習曲線與預測奇蹟 ---
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 4.5))
fig.suptitle("MACHINE LEARNING BASED SERDES PREDICTION ENGINE", fontsize=14, fontweight='bold')

# 左圖：學習曲線 (看 Loss 是不是完美落底)
ax1.plot(losses, 'teal', lw=2)
ax1.set_title("MLP Brain Training Loss Curve")
ax1.set_xlabel("Epochs"); ax1.set_ylabel("Mean Squared Error (MSE)"); ax1.grid(True)

# 右圖：拿全新未見過的特徵來測試預測精準度
test_X, test_Y = generate_serdes_training_data(num_samples=30)
test_X_norm = (test_X - X_mean) / X_std
predicted_Y_norm = mlp.forward(test_X_norm)
predicted_Y = predicted_Y_norm * Y_std + Y_mean

ax2.scatter(test_Y, predicted_Y, color='crimson', edgecolors='k', s=50, label='Predicted vs True')
ax2.plot([np.min(test_Y), np.max(test_Y)], [np.min(test_Y), np.max(test_Y)], 'k--', label='Perfect Prediction Line')
ax2.set_title("PPM Speed Forecast Accuracy")
ax2.set_xlabel("True Physical PPM"); ax2.set_ylabel("ML Predicted PPM")
ax2.grid(True); ax2.legend()
plt.tight_layout(); plt.show()