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
    ("robotics", r"\b(robot\w*|humanoid|manipulation|embodied|lerobot|vla|unitree|isaac|ros ?2|whole-body|parkour|quadruped|reachy|self-driving|autonomous driving|fsd)\b"),
    ("agents", r"(\bskills?\b|multi-?agent|智能体|\bagentes\b|automation testing|browser automation)"),
    ("code", r"\b(coder|codegen|code[- ]?(model|llm|assistant|review|agent|edits?|patching)|copilot|programming|swe-?bench|"
             r"claude code|cursor|codex|rewrite your app|refactor\w*|ide)\b"),
    ("video", r"(\b(video|text-to-video|i2v|t2v|animation|veo|sora|kling|seedance|dit|dubb?\w*)\b|视频)"),
    ("audio", r"\b(audio|speech|tts|asr|voice|music|whisper|sound|songs?)\b"),
    ("image", r"\b(image|images|diffusion|text-to-image|stable[- ]diffusion|flux|comfyui|sdxl|lora|photo\w*|svg|yolo|"
              r"object detection|computer vision|detect\w* .{0,20}objects)\b"),
    ("tools", r"\b(sdk|inference engine|downloader|toolkit)\b"),
    ("agents", r"\b(agents?|agentic|mcp|tool[- ]?use|browser[- ]?use|computer[- ]?use|autonomous)\b"),
    ("llm", r"\b(llms?|language models?|chat|instruct|gguf|transformer|reasoning|rag|tokens?)\b"),
]

# Hosted models: what the model *produces* decides the sector ("accepts images" does not make it an image model).
MODEL_RULES = [
    ("code", r"(code-patching|code edits|apply model|codestral|coder\b|coding model|codex|built specifically for coding|"
             r"language model for coding|specializ\w* in (low-latency )?cod)"),
    ("image", r"(image[- ]generation|generat\w* (and editing )?images?|text-to-image|image editing|nano banana)"),
    ("video", r"(video[- ]generation|generat\w* videos?|text-to-video|image-to-video)"),
    ("audio", r"(audio model|speech|music|songs|text-to-speech|\btts\b|voices?)"),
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


RESEARCH = r"\b(official (code|repo\w*|implementation)|code release|paper|arxiv|curated papers|world models?|benchmarked)\b"
OTHER = r"\b(internships?|cookbook|learn(ing)? english|spam detection|scikit-learn|exploratory)\b"


def classify(kind, name, description="", tags=()):
    """Sector for any ticker. Order matters: specific media/robotics words beat generic 'agent' words,
    and a hosted 'model' with no other hint is a language model."""
    text = " ".join([name.replace("/", " ").replace("-", " "), description or "", " ".join(tags)])
    low = text.lower()
    if kind == "dataset":
        return "datasets"
    if kind == "paper":
        return "research"
    if re.search(OTHER, low):
        return "other"
    if kind == "repo" and re.search(RESEARCH, low):
        robo = re.search(KEYWORDS[0][1], low)      # a robotics benchmark or paper is still robotics
        return "robotics" if robo else "research"
    if kind == "model":
        for sector, rx in MODEL_RULES:
            if re.search(rx, low):
                return sector
        return "llm"
    s = from_text(text)
    if s == "other":
        return "tools" if kind in ("repo", "space") else "other"
    return s
