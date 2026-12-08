
import numpy as np

from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report


# 1. Generate sample network data
def generate_training_data():

    np.random.seed(42)

    # Healthy network conditions
    healthy = np.column_stack([
        np.random.uniform(5, 40, 500),       # Latency
        np.random.uniform(0, 2, 500),       # Packet loss
        np.random.uniform(60, 100, 500),    # Bandwidth
        np.random.randint(0, 2, 500)       # Missed heartbeats
    ])

    # Degraded network conditions
    degraded = np.column_stack([
        np.random.uniform(40, 150, 500),
        np.random.uniform(2, 15, 500),
        np.random.uniform(20, 70, 500),
        np.random.randint(1, 4, 500)
    ])

    # Failed network conditions
    failed = np.column_stack([
        np.random.uniform(150, 500, 500),
        np.random.uniform(15, 60, 500),
        np.random.uniform(0, 25, 500),
        np.random.randint(3, 9, 500)
    ])

    # Combine all training samples
    X = np.vstack([healthy, degraded, failed])

    # Assign labels
    y = np.array(
        ["Healthy"] * 500 +
        ["Degraded"] * 500 +
        ["Failed"] * 500
    )

    return X, y


# 2. Train the Random Forest model
def train_fault_detector():

    X, y = generate_training_data()

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.2,
        random_state=42,
        stratify=y
    )

    model = RandomForestClassifier(
        n_estimators=100,
        random_state=42
    )

    model.fit(X_train, y_train)

    # Evaluate the model
    predictions = model.predict(X_test)

    accuracy = accuracy_score(y_test, predictions)

    print("\nRANDOM FOREST FAULT DETECTOR")
    print("----------------------------")
    print("Training samples:", len(X_train))
    print("Testing samples:", len(X_test))
    print("Model accuracy:", round(accuracy * 100, 2), "%")

    print("\nClassification Report:")
    print(classification_report(y_test, predictions))

    return model


# 3. Predict the condition of a network node
def detect_node_status(model, latency, packet_loss,
                       bandwidth, missed_heartbeats):

    features = [[
        latency,
        packet_loss,
        bandwidth,
        missed_heartbeats
    ]]

    prediction = model.predict(features)

    return prediction[0]


# 4. Test the model
if __name__ == "__main__":

    model = train_fault_detector()

    result = detect_node_status(
        model,
        latency=220,
        packet_loss=25,
        bandwidth=10,
        missed_heartbeats=5
    )

    print("\nTest Node Prediction:", result)
