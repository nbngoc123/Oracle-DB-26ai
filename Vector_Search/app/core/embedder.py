import array
import numpy as np
import onnxruntime as ort
import onnxruntime_extensions as ortx
from app.core.config import settings

_session: ort.InferenceSession | None = None


def get_session() -> ort.InferenceSession:
    global _session
    if _session is None:
        raise RuntimeError("ONNX session has not been initialized.")
    return _session


def create_session() -> None:
    global _session
    sess_opt = ort.SessionOptions()
    sess_opt.register_custom_ops_library(ortx.get_library_path())
    _session = ort.InferenceSession(
        settings.ONNX_MODEL_PATH,
        sess_opt,
        providers=["CPUExecutionProvider"],
    )
    print(f"[ONNX] Model loaded: {settings.ONNX_MODEL_PATH}")
    print(f"[ONNX] Inputs : {[i.name for i in _session.get_inputs()]}")
    print(f"[ONNX] Outputs: {[o.name for o in _session.get_outputs()]}")


def encode(text: str, prefix: str = "passage") -> array.array:
    """
    Sinh embedding vector từ văn bản.
    prefix: 'passage' dùng cho văn bản tài liệu, 'query' dùng cho câu hỏi tìm kiếm.
    """
    session = get_session()
    ort_inputs = {"input": np.array([f"{prefix}: {text}"], dtype=object)}
    ort_outputs = session.run(["embedding"], ort_inputs)
    embedding: np.ndarray = ort_outputs[0][0]
    return array.array("f", embedding.tolist())
