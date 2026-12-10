"""Project Booking's inquiry-first policy into FairAgent guidance."""

import re
from unicodedata import combining, normalize


class AgentInquiryGuidance:
    NO_PAYMENT = (
        "Submitting an initial inquiry does not charge or authorize a payment, "
        "collect a deposit, or start checkout."
    )
    FOLLOW_UP = (
        "MLADIS reviews availability and sends a complete quote. Any later payment "
        "or deposit authorization is a separate step under the confirmed terms."
    )
    NO_PAYMENT_ES = (
        "Enviar una solicitud inicial no genera ningún cargo, no autoriza un pago, "
        "no cobra un depósito ni inicia el proceso de pago."
    )
    FOLLOW_UP_ES = (
        "MLADIS revisa la disponibilidad y envía una cotización completa. Cualquier pago "
        "o autorización de depósito posterior es un paso separado según las condiciones confirmadas."
    )
    _SPANISH = re.compile(
        r"\b(?:hola|cobran?|cobrara|cobro|enviar|envio|solicitud|consulta|autorizan?|"
        r"autoriza|autorizacion|pagar|pago|pagos|tarjeta|deposito|fianza|reserva|"
        r"reservar|huespedes|fechas|disponibilidad|despues|tengo|debo|cuanto|como)\b"
    )
    _PAYMENT = re.compile(
        r"\b(?:pay(?:ment|ments|ing|s)?|paid|charg(?:e[sd]?|ing)|card|checkout|deposits?|stripe|paypal|"
        r"authoriz\w*|pago[s]?|pagar|cobr\w*|cargo[s]?|tarjeta|deposito|fianza|autoriz\w*)\b"
    )
    _INQUIRY = re.compile(
        r"\b(?:inquir(?:y|ies)|submit\w*|send(?:ing)?|booking form|booking starts|once started|"
        r"booking is started|next step|reservation (?:request|form)|solicitud|consulta|"
        r"envi\w*|formulario|siguiente paso|al reservar)\b"
    )
    _LEGACY_MECHANICS = re.compile(
        r"\b(?:deposit[- ]hold|damage deposit|authorization hold|secure deposit|"
        r"stripe checkout|paypal|deposito de seguridad|retencion|fianza)\b"
    )
    _GUEST_INQUIRY = re.compile(
        r"\b(?:inquir(?:y|ies)|(?:booking|reservation) (?:form|request)|"
        r"initial request|solicitud|consulta|formulario)\b"
    )

    @staticmethod
    def _fold(value):
        return "".join(char for char in normalize("NFKD", value.casefold()) if not combining(char))

    @classmethod
    def spanish(cls, text):
        return bool(cls._SPANISH.search(cls._fold(text)))

    @classmethod
    def policy(cls, message=""):
        if cls.spanish(message):
            return f"{cls.NO_PAYMENT_ES} {cls.FOLLOW_UP_ES}"
        return f"{cls.NO_PAYMENT} {cls.FOLLOW_UP}"

    @classmethod
    def is_inquiry_payment_question(cls, message):
        text = cls._fold(message)
        return bool(cls._PAYMENT.search(text) and cls._GUEST_INQUIRY.search(text))

    @classmethod
    def should_project_faq(cls, category, question, answer):
        return (
            category in {"booking", "deposit", "payment", "pricing"} and cls.conflicts_in_context(answer)
        ) or (category == "booking" and cls._fold(question).strip("?") == "how do i book a stay")

    @classmethod
    def conflicts_in_context(cls, snippet):
        text = cls._fold(snippet)
        if not cls._PAYMENT.search(text):
            return False
        return bool(cls._LEGACY_MECHANICS.search(text) or cls._INQUIRY.search(text))

    @classmethod
    def context_lines(cls, text):
        return "\n".join(line for line in text.splitlines() if not cls.conflicts_in_context(line))
