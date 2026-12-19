"""Rebuild the bundled linear classifier from procedural fixtures only."""

from pathlib import Path

import cv2
import numpy as np
import onnx
from onnx import TensorProto, helper, numpy_helper
from PIL import Image, ImageDraw, ImageFont

from photosweep.features import executable, measure, recognize


def sample(label, n):
    rng = np.random.default_rng(n * 3 + label)
    name = "IMG.png"
    font = ImageFont.load_default(size=int(rng.integers(18, 27)))
    if label == 0:
        w, h = (480, 850) if n % 2 else (720, 480)
        image = Image.new("RGB", (w, h), "white")
        draw = ImageDraw.Draw(image)
        if n % 4:
            for _ in range(35):
                x, y = rng.integers([w, h])
                draw.ellipse((x-80, y-80, x+120, y+140), fill=tuple(map(int, rng.integers(256, size=3))))
        if n % 3 == 0:
            draw.text((30, 60), "Summer at the lake", font=font, fill="black")
        array = np.asarray(image).astype(float)
        if n % 4 != 0:
            array += rng.normal(0, 9, array.shape)
        return np.clip(array, 0, 255).astype(np.uint8), name

    if label == 1:
        if n % 3:
            name = "Screenshot_0123.png"
        w, h = [(480, 980), (540, 960), (960, 540), (640, 480)][n % 4]
        dark = n % 5 == 0
        image = Image.new("RGB", (w, h), "#171a24" if dark else "#f3f6fa")
        draw = ImageDraw.Draw(image)
        draw.rectangle((0, 0, w, 65), fill="#3168ab")
        draw.text((24, 20), "09:41    Settings" if n % 3 else "File   View   Help", font=font, fill="white")
        for i, line in enumerate(["Search", "Network", "Bluetooth", "Display",
                                  "Notifications", "Privacy", "Battery", "Account"]):
            y = 95 + 85 * i
            draw.ellipse((24, y, 54, y+30), fill="#269889")
            draw.text((79, y), line, font=font, fill="white" if dark else "#202231")
            draw.line((75, y+55, w, y+55), fill="#ababab")
    else:
        if n % 3 == 0:
            name = "receipt.png"
        w, h = [(640, 880), (460, 920), (800, 600)][n % 3]
        image = Image.new("RGB", (w, h), (247, 246, 241))
        draw = ImageDraw.Draw(image)
        lines = (["Invoice 1054", "Date 18 January", "Quantity    Price    Total",
                  "Paper supplies  4     24.00", "Tax amount    2.40", "Payment due   26.40"]
                 if n % 2 else ["Chapter one", "On the first day of the new year",
                                 "the sun rose above the mountains.", "A long path leads to the river."])
        for i in range(int(rng.integers(5, 19))):
            draw.text((32, 45 + i * 42), lines[i % len(lines)], font=font, fill="#252525")
    array = np.asarray(image)
    if n % 4 == 1:
        array = cv2.GaussianBlur(array, (3, 3), 0.8)
    return array, name


def train():
    binary = executable()
    if not binary:
        raise RuntimeError("Install Tesseract with English data first.")
    features, labels = [], []
    for n in range(40):
        for label in range(3):
            image, name = sample(label, n)
            text = recognize(binary, cv2.cvtColor(image, cv2.COLOR_RGB2GRAY), lambda: None)
            values, _ = measure(image, name, text)
            features.append(values)
            labels.append(label)
    x = np.asarray(features, dtype=float)
    y = np.eye(3)[labels]
    train_x, train_y = x[:96], y[:96]
    w = np.zeros((x.shape[1], 3))
    b = np.zeros(3)
    for _ in range(2400):
        scores = np.exp(train_x @ w + b)
        error = scores / scores.sum(axis=1, keepdims=True) - train_y
        w -= 0.4 * (train_x.T @ error / len(train_x) + 0.002 * w)
        b -= 0.4 * error.mean(axis=0)
    print("Held-out synthetic predictions correct:", sum((x[96:] @ w + b).argmax(1) == labels[96:]), "/ 24")
    graph = helper.make_graph([
        helper.make_node("Gemm", ["features", "weights", "bias"], ["scores"]),
        helper.make_node("Softmax", ["scores"], ["classes"], axis=1)
    ], "photosweep-layout",
        [helper.make_tensor_value_info("features", TensorProto.FLOAT, [1, x.shape[1]])],
        [helper.make_tensor_value_info("classes", TensorProto.FLOAT, [1, 3])],
        [numpy_helper.from_array(w.astype("float32"), "weights"),
         numpy_helper.from_array(b.astype("float32"), "bias")])
    model = helper.make_model(graph, ir_version=8, opset_imports=[helper.make_opsetid("", 17)])
    onnx.checker.check_model(model)
    onnx.save(model, Path(__file__).resolve().parents[1] / "src/photosweep/layout.onnx")


if __name__ == "__main__":
    train()
