from collections.abc import Callable

import gradio as gr


def create_gradio_app(
    answer_function: Callable[[str], str],
) -> gr.Blocks:
    with gr.Blocks(title="RAG Vietnamese QA") as demo:
        gr.Markdown(
            """
            # RAG - Hỏi đáp tài liệu tiếng Việt

            Hệ thống sử dụng mô hình ngôn ngữ kết hợp với
            dữ liệu được truy xuất từ các file PDF.
            """
        )

        with gr.Row():
            with gr.Column(scale=1):
                question_input = gr.Textbox(
                    label="Câu hỏi",
                    placeholder=(
                        "Ví dụ: Vì sao không nên chỉ sử dụng "
                        "accuracy để đánh giá mô hình?"
                    ),
                    lines=5,
                )

                submit_button = gr.Button(
                    "Gửi câu hỏi",
                    variant="primary",
                )

                clear_button = gr.Button("Xóa")

            with gr.Column(scale=2):
                answer_output = gr.Textbox(
                    label="Câu trả lời",
                    lines=12,
                    interactive=False,
                )

        submit_button.click(
            fn=answer_function,
            inputs=question_input,
            outputs=answer_output,
        )

        question_input.submit(
            fn=answer_function,
            inputs=question_input,
            outputs=answer_output,
        )

        clear_button.click(
            fn=lambda: ("", ""),
            inputs=[],
            outputs=[question_input, answer_output],
        )

    return demo
