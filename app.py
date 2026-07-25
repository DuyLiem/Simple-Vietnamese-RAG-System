import os

from src.pipeline import RAGPipeline
from src.ui.gradio_app import create_gradio_app


def main() -> None:
    pipeline = RAGPipeline()
    pipeline.initialize()

    demo = create_gradio_app(pipeline.answer_question)
    demo.launch(
        server_name=os.getenv("GRADIO_SERVER_NAME", "0.0.0.0"),
        server_port=int(os.getenv("GRADIO_SERVER_PORT", "7860")),
    )


if __name__ == "__main__":
    main()
