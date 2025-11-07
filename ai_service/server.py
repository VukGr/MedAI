from flask import Flask, request, jsonify
import tensorflow as tf
import numpy as np
from PIL import Image
import io

app = Flask(__name__)

TUMOR_DETECTOR_PATH = "models/binary_tumor_detector.keras"
TUMOR_CLASSIFIER_PATH = "models/main_tumor_classifier.keras"

tumor_detector_model = tf.keras.models.load_model(TUMOR_DETECTOR_PATH)
tumor_classifier_model = tf.keras.models.load_model(TUMOR_CLASSIFIER_PATH)

CLASS_NAMES = ["glioma", "meningioma", "no_tumor", "pituitary"]
BINARY_THRESHOLD = 0.3

def preprocess_image(file, target_size=(300, 300)):
    image = Image.open(file).convert("RGB")
    image = image.resize(target_size)
    array = np.expand_dims(image, axis=0)
    return array

@app.route("/scan", methods=["POST"])
def predict_scan():
    if "file" not in request.files:
        return jsonify({"error": "No file provided"}), 400

    file = request.files["file"]
    try:
        input_data = preprocess_image(file)
        initial_pred = tumor_detector_model.predict(input_data)[0]
        is_tumor = initial_pred < BINARY_THRESHOLD
        if is_tumor:
            preds = tumor_classifier_model.predict(input_data)[0]
            results = {class_name: float(conf) * 100 for class_name, conf in zip(CLASS_NAMES, preds)}
            results['no_tumor_stage1'] = float(initial_pred) * 100 
            results['did_stage2'] = True
        else:
            results = {class_name: 0 for class_name in CLASS_NAMES}
            results['no_tumor_stage1'] = float(initial_pred) * 100 
            results['did_stage2'] = False
            
        return jsonify(results)
    except Exception as e:
        print(f"[ERROR] Prediction failed: {e}")
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=True)
