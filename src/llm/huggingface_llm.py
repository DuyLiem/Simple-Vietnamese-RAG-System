import torch
from langchain_huggingface import HuggingFacePipeline
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    pipeline,
)

from src.config import settings


def get_device_map():
    if torch.cuda.is_available():
        return "auto"

    return None


def create_huggingface_llm() -> HuggingFacePipeline:
    tokenizer = AutoTokenizer.from_pretrained(
        settings.llm_model,
        token=settings.huggingface_token,
    )

    model_kwargs = {
        "torch_dtype": (
            torch.float16
            if torch.cuda.is_available()
            else torch.float32
        ),
        "low_cpu_mem_usage": True,
        "token": settings.huggingface_token,
    }

    device_map = get_device_map()

    if device_map is not None:
        model_kwargs["device_map"] = device_map

    model = AutoModelForCausalLM.from_pretrained(
        settings.llm_model,
        **model_kwargs,
    )

    text_generation_pipeline = pipeline(
        task="text-generation",
        model=model,
        tokenizer=tokenizer,
        temperature=settings.temperature,
        max_new_tokens=settings.max_new_tokens,
        do_sample=settings.temperature > 0,
        top_p=0.75,
        return_full_text=False,
        pad_token_id=tokenizer.eos_token_id,
    )

    return HuggingFacePipeline(
        pipeline=text_generation_pipeline
    )