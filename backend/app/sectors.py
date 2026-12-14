"""Sector rules: source tags first, then name/description keywords. (P3.2 extends and measures these.)"""
import re

SECTORS = ("llm", "image", "video", "audio", "code", "agents", "robotics", "datasets", "research", "tools", "other")

HF_PIPELINE = {
    "text-generation": "llm", "text2text-generation": "llm", "image-text-to-text": "llm", "conversational": "llm",
    "any-to-any": "llm", "visual-question-answering": "llm", "summarization": "llm", "translation": "llm",
    "text-to-image": "image", "image-to-image": "image", "unconditional-image-generation": "image",
    "image-segmentation": "image", "object-detection": "image", "depth-estimation": "image",
    "image-classification": "image", "mask-generation": "image", "image-to-3d": "image", "text-to-3d": "image",
    "text-to-video": "video", "image-to-video": "video", "video-to-video": "video", "video-text-to-text": "video",
    "video-classification": "video",
    "automatic-speech-recognition": "audio", "text-to-speech": "audio", "text-to-audio": "audio",
    "audio-to-audio": "audio", "audio-classification": "audio", "voice-activity-detection": "audio",
    "robotics": "robotics", "reinforcement-learning": "robotics",
}

KEYWORDS = [  # checked in order; first hit wins
    ("code", r"\b(coder|codegen|code[- ]?(model|llm|assistant|review|agent)|copilot|programming|swe-?bench)\b"),
    ("agents", r"\b(agents?|agentic|mcp|tool[- ]?use|browser[- ]?use|computer[- ]?use|autonomous)\b"),
    ("robotics", r"\b(robot\w*|humanoid|manipulation|embodied|lerobot|vla)\b"),
    ("video", r"\b(video|text-to-video|i2v|t2v|animation|veo|sora)\b"),
    ("audio", r"\b(audio|speech|tts|asr|voice|music|whisper|sound)\b"),
    ("image", r"\b(image|diffusion|text-to-image|stable[- ]diffusion|flux|comfyui|sdxl|lora|photo)\b"),
    ("llm", r"\b(llm|language model|chat|instruct|gguf|transformer|reasoning|rag|tokens?)\b"),
]


def from_hf(pipeline_tag, name=""):
    s = HF_PIPELINE.get(pipeline_tag or "")
    if s == "llm" and re.search(KEYWORDS[0][1], name.lower()):
        return "code"
    return s or from_text(name)


def from_text(*parts):
    text = " ".join(p for p in parts if p).lower().replace("_", " ")
    for sector, rx in KEYWORDS:
        if re.search(rx, text):
            return sector
    return "other"
