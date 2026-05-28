import pandas as pd
import numpy as np
import tensorflow as tf
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense, Embedding, SimpleRNN, Bidirectional, Dropout
from sklearn.model_selection import train_test_split
import matplotlib.pyplot as plt
import os
import json

# 1. Load Data
df = pd.read_csv("data_user500.csv")

# 2. Preprocess
# Predict the next product_id based on a sequence of product_ids
user_sequences = df.groupby('user_id')['product_id'].apply(list).tolist()

# Get unique product IDs and map them to tokens
unique_pids = sorted(df['product_id'].unique())
num_products = len(unique_pids) + 1 # +1 for padding
id_to_token = {pid: i+1 for i, pid in enumerate(unique_pids)}
token_to_id = {i: pid for pid, i in id_to_token.items()}

# Save token mapping for later use in integration
with open('product_tokens.json', 'w') as f:
    json.dump({str(k): int(v) for k, v in id_to_token.items()}, f)

# Prepare sequences
window_size = 5
X = []
y = []

for seq in user_sequences:
    if len(seq) <= window_size:
        continue
    token_seq = [id_to_token[pid] for pid in seq]
    for i in range(len(token_seq) - window_size):
        X.append(token_seq[i:i+window_size])
        y.append(token_seq[i+window_size])

X = np.array(X)
y = tf.keras.utils.to_categorical(y, num_classes=num_products)

# Split data
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# 3. Model Building Function
def build_model(model_type='LSTM'):
    model = Sequential()
    model.add(Embedding(input_dim=num_products, output_dim=64, input_shape=(window_size,)))
    
    if model_type == 'RNN':
        model.add(SimpleRNN(128))
    elif model_type == 'LSTM':
        model.add(LSTM(128))
    elif model_type == 'biLSTM':
        model.add(Bidirectional(LSTM(128)))
    
    model.add(Dropout(0.2))
    model.add(Dense(num_products, activation='softmax'))
    model.compile(optimizer='adam', loss='categorical_crossentropy', metrics=['accuracy'])
    return model

# 4. Training
histories = {}
models = {}

for m_type in ['RNN', 'LSTM', 'biLSTM']:
    print(f"Training {m_type} model...")
    model = build_model(m_type)
    history = model.fit(X_train, y_train, epochs=30, batch_size=32, validation_split=0.1, verbose=0)
    histories[m_type] = history
    models[m_type] = model

# 5. Evaluation and Selection
best_acc = 0
model_best_name = ""

print("\n--- Model Evaluation ---")
for m_type in ['RNN', 'LSTM', 'biLSTM']:
    loss, acc = models[m_type].evaluate(X_test, y_test, verbose=0)
    print(f"{m_type} Accuracy: {acc:.4f}")
    if acc > best_acc:
        best_acc = acc
        model_best_name = m_type

print(f"\nResult: {model_best_name} is the best model with {best_acc:.4f} accuracy.")

# 6. Plotting
plt.figure(figsize=(14, 6))

# Plot Accuracy
plt.subplot(1, 2, 1)
for m_type in histories:
    plt.plot(histories[m_type].history['accuracy'], label=f'{m_type} Train')
    plt.plot(histories[m_type].history['val_accuracy'], linestyle='--', label=f'{m_type} Val')
plt.title('Training & Validation Accuracy')
plt.xlabel('Epochs')
plt.ylabel('Accuracy')
plt.legend()
plt.grid(True)

# Plot Loss
plt.subplot(1, 2, 2)
for m_type in histories:
    plt.plot(histories[m_type].history['loss'], label=f'{m_type} Train')
    plt.plot(histories[m_type].history['val_loss'], linestyle='--', label=f'{m_type} Val')
plt.title('Training & Validation Loss')
plt.xlabel('Epochs')
plt.ylabel('Loss')
plt.legend()
plt.grid(True)

plt.tight_layout()
plt.savefig('evaluation_plots.png')
print("Visualization plots saved to 'evaluation_plots.png'")

# 7. Save the best model in .keras format
models[model_best_name].save("model_best.keras")
print(f"Best model saved as 'model_best.keras'")

# Extra: Detailed analysis for the report
with open('model_selection_report.txt', 'w', encoding='utf-8') as f:
    f.write("BÁO CÁO ĐÁNH GIÁ MÔ HÌNH\n")
    f.write("========================\n\n")
    f.write(f"Dựa trên kết quả thử nghiệm với 500 người dùng và 8 hành vi,\n")
    f.write(f"chúng tôi đã huấn luyện 3 kiến trúc mạng nơ-ron: RNN, LSTM và biLSTM.\n\n")
    for m_type in ['RNN', 'LSTM', 'biLSTM']:
        loss, acc = models[m_type].evaluate(X_test, y_test, verbose=0)
        f.write(f"- {m_type}: Accuracy = {acc:.4f}, Loss = {loss:.4f}\n")
    f.write(f"\nKẾT LUẬN: Chọn {model_best_name} làm mô hình chính vì có độ chính xác cao nhất.\n")
    f.write(f"Mô hình này có khả năng nắm bắt các phụ thuộc chuỗi (sequence dependencies)\n")
    f.write(f"tốt hơn trong việc dự đoán sản phẩm tiếp theo mà người dùng quan tâm.")
