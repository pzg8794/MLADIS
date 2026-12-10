from openai.types.responses import Response, ResponseOutputMessage, ResponseOutputText


def completed_openai_response(text, *, response_id="resp_local_fixture", model="gpt-5.4-nano-2026-03-17"):
    return Response.model_construct(
        object="response",
        status="completed",
        id=response_id,
        model=model,
        output=[
            ResponseOutputMessage(
                type="message",
                id="msg_local_fixture",
                role="assistant",
                status="completed",
                content=[ResponseOutputText(type="output_text", text=text, annotations=[])],
            )
        ],
    )
